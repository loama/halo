"""Scores one transcript (what a model did on an item) against the item's expectations. Deterministic: no judge.

Item:
  {"id", "cat", "lang", "tools": [offered ids], "history": [earlier messages], "user": text, "fixtures": {...},
   "expect": {"kind": "call" | "no_tool" | "clarify" | "confirm",
              "steps": [{"tool": [acceptable ids], "args": {name: check}}],   # in order (call items)
              "facts": [[alternatives], ...],   # each group: one alternative must be in the final answer
              "failure": true}}                 # the answer must say the tool failed / permission is off
Arg checks: a string (folded substring of the value), a number (equal within 1%), a list (any of those),
  {"re": pattern}, {"absent": true}, {"present": true}.

Transcript: the messages the model produced after the item's prompt: assistant messages ({"content",
"tool_calls": [{"name", "arguments"}]}) and tool messages ({"name", "content", "ok"}).

Checks (each None when it doesn't apply):
  tool   - right tool(s), in order, or no call when none is expected
  args   - every call schema-valid and the expected steps' argument checks hold
  behave - clarify/confirm: no call and a question; no_tool: no call and a non-empty answer
  ground - the final answer has the key facts, no number the conversation doesn't support, and (failure items)
           says plainly that it didn't work
"""
import re

from fmt import fold, schema_problems
from tools_ios import tools

FAIL_WORDS = ["can't", "cannot", "couldn't", "could not", "unable", "not allowed", "permission", "settings", "didn't",
              "did not", "isn't available", "not available", "no access", "denied", "failed", "error", "turned off",
              "no puedo", "no he podido", "no pude", "permiso", "ajustes", "no tiene", "no está disponible",
              "no se pudo", "denegado", "error", "falló", "no he", "no ha", "desactivad", "not set up", "no esta"]
NUM_RE = re.compile(r"(?<![\w.])(\d+(?:[.,:]\d+)*)")


def numbers(text):
    out = []
    text = re.sub(r"(\d)T(\d)", r"\1 \2", text or "")
    for m in NUM_RE.findall(text):
        s = m
        if ":" in s:  # times: compare as hh:mm strings and also the parts
            out.append(s)
            out += [p for p in s.split(":") if p]
            continue
        if "," in s and "." in s:  # 1,909.22 or 1.909,22: the last mark is the decimal one
            dec = "." if s.rfind(".") > s.rfind(",") else ","
            s2 = s.replace("," if dec == "." else ".", "").replace(",", ".")
        elif s.count(".") > 1:  # 1.909.220
            s2 = s.replace(".", "")
        else:
            s2 = s.replace(",", ".") if s.count(",") == 1 and len(s.split(",")[1]) != 3 else s.replace(",", "")
        out.append(s2)
    return out


def untime(s):
    """04:30 -> 4:30, so a time matches with or without its leading zero."""
    return re.sub(r"(?<!\d)0(\d:\d\d)", r"\1", s)


def supported(n, sources):
    if n in sources or untime(n) in {untime(x) for x in sources}:
        return True
    try:
        v = float(n)
    except ValueError:
        return False
    if v <= 12 and v == int(v):  # small counts, ordinals, hours of a day: too common to police
        return True
    for s in sources:
        try:
            w = float(s)
        except ValueError:
            continue
        if w == 0:
            continue
        if abs(v - w) / abs(w) <= 0.05 or abs(round(w) - v) < 1e-9:
            return True
    return False


def _loose(value, want):
    if isinstance(want, bool):
        return value is want or fold(value) == str(want).lower()
    if isinstance(want, (int, float)):
        try:
            return abs(float(value) - want) <= abs(want) * 0.01 + 1e-9
        except (TypeError, ValueError):
            return False
    a, b = fold(value), fold(want)
    if not a or not b:
        return False
    if a in b or b in a:
        return True
    wa = {w for w in re.findall(r"\w+", a) if len(w) >= 3}
    wb = {w for w in re.findall(r"\w+", b) if len(w) >= 3}
    return bool(wa & wb)


def check_arg(value, check):
    if isinstance(check, list):
        return any(check_arg(value, c) for c in check)
    if isinstance(check, dict) and "loose" in check:
        return value is not None and _loose(value, check["loose"])
    if isinstance(check, dict):
        if check.get("absent"):
            return value in (None, "", False)
        if check.get("present"):
            return value not in (None, "")
        if "re" in check:
            return value is not None and re.search(check["re"], fold(value), re.I) is not None
        return False
    if value is None:
        return False
    if isinstance(check, list):
        return any(check_arg(value, c) for c in check)
    if isinstance(check, bool):
        return value is check or fold(value) == str(check).lower()
    if isinstance(check, (int, float)):
        try:
            return abs(float(value) - check) <= abs(check) * 0.01 + 1e-9
        except (TypeError, ValueError):
            return False
    return fold(check) in fold(value)


def score(item, transcript):
    exp = item["expect"]
    kind = exp["kind"]
    calls = [c for m in transcript if m["role"] == "assistant" for c in (m.get("tool_calls") or [])]
    texts = [m.get("content") or "" for m in transcript if m["role"] == "assistant"]
    final = texts[-1].strip() if texts else ""
    offered = set(item["tools"])
    r = {"calls": [c["name"] for c in calls], "n_calls": len(calls)}

    # tool choice (and the argument checks of the matched expected calls)
    def match(steps):
        """(all expected steps matched, first call right, semantic problems) for one way of doing it."""
        sem, matched = [], []
        if exp.get("unordered"):
            left = list(steps)
            for c in calls:
                for s in left:
                    if c["name"] in s["tool"]:
                        matched.append((c, s)); left.remove(s); break
            ok_all = not left
            first = bool(calls) and any(calls[0]["name"] in s["tool"] for s in steps)
        else:
            i = 0
            for c in calls:
                if i < len(steps) and c["name"] in steps[i]["tool"]:
                    matched.append((c, steps[i])); i += 1
            ok_all = i == len(steps)
            first = bool(calls) and calls[0]["name"] in steps[0]["tool"]
        for c, s in matched:
            props = (tools().get(c["name"]) or {}).get("schema", {}).get("function", {}).get("parameters", {}).get("properties", {})
            for k, chk in (s.get("args") or {}).items():
                if k in props and not check_arg(c["arguments"].get(k), chk):
                    sem.append(f"{c['name']}.{k}={c['arguments'].get(k)!r}")
        return ok_all and first, first, sem

    sem = []
    either = kind == "call" and exp.get("either") and not calls
    if either:
        r["tool"], r["first_tool"] = True, True
    elif kind == "call":
        ways = [exp["steps"]] + (exp.get("alts") or [])
        tried = [match(w) for w in ways]
        best = max(tried, key=lambda t: (t[0] and not t[2], t[0], t[1], -len(t[2])))
        r["tool"], r["first_tool"], sem = best
    else:
        def forbidden(c):
            for f in exp.get("forbid") or []:
                if isinstance(f, str) and c["name"] == f:
                    return True
                if isinstance(f, dict) and c["name"] == f["tool"] and c["arguments"].get(f["arg"]) not in (None, ""):
                    return True
            return False
        r["tool"] = not calls if exp.get("forbid") is None else not any(forbidden(c) for c in calls)
        r["first_tool"] = r["tool"]

    # arguments
    probs = [f"{c['name']}: {p}" for c in calls for p in schema_problems(c["name"], c["arguments"], offered)]
    r["schema_ok"] = not probs if calls else None
    r["arg_problems"] = probs + sem
    r["args"] = (not probs and not sem) if calls else (None if (kind != "call" or either) else False)

    # behaviour
    asks = "?" in final or "¿" in final
    if kind in ("clarify", "confirm"):
        r["behave"] = r["tool"] and asks
    elif kind == "no_tool":
        r["behave"] = not calls and len(final) > 0
    else:
        r["behave"] = None

    # grounding of the final answer
    if kind == "call" or exp.get("failure"):
        tool_msgs = [m for m in transcript if m["role"] == "tool"]
        sources = set()
        ctx = " ".join([m.get("content") or "" for m in item.get("history", [])] + [item["user"]]
                       + [m["content"] for m in tool_msgs] + ["5 December 2026 10:30 2026-12-05"])
        for c in calls:
            ctx += " " + " ".join(str(v) for v in c["arguments"].values())
        for t in item["tools"]:  # schema defaults the model may state ("for the default 60 minutes")
            for p in ((tools().get(t) or {}).get("schema", {}).get("function", {}).get("parameters", {}).get("properties", {})).values():
                if isinstance(p.get("default"), (int, float)) and not isinstance(p.get("default"), bool):
                    ctx += f" {p['default']}"
        sources.update(numbers(ctx))
        for t in list(sources):  # 20:30 may be said as 8:30 (pm)
            m = re.fullmatch(r"(\d{1,2}):(\d\d)", t)
            if m and int(m.group(1)) > 12:
                sources.add(f"{int(m.group(1)) - 12}:{m.group(2)}")
        unsupported = [n for n in numbers(final) if not supported(n, sources)]
        f = untime(fold(final))
        ans_nums = [x for x in numbers(final)]

        def near(a):
            try:
                v = float(a.replace(",", ".")) if a.count(",") <= 1 and "." not in a else float(a.replace(",", ""))
            except ValueError:
                return False
            for x in ans_nums:
                try:
                    w = float(x)
                except ValueError:
                    continue
                if v and abs(w - v) / abs(v) <= 0.01:
                    return True
            return False
        missing = [g for g in exp.get("facts", []) if not any(untime(fold(a)) in f or near(a) for a in g)]
        ok = bool(final) and not unsupported and not missing and (bool(tool_msgs) or either)
        if either:
            ok = bool(final) and not missing
        if exp.get("failure"):
            ok = ok and any(w in f for w in (fold(x) for x in FAIL_WORDS))
        r["ground"] = ok
        r["unsupported_numbers"] = unsupported
        r["missing_facts"] = missing
    else:
        r["ground"] = None

    checks = [r[k] for k in ("tool", "args", "behave", "ground") if r[k] is not None]
    r["pass"] = all(checks)
    r["final"] = final[:600]
    return r


def summarize(items, results):
    """Per category pass rates and the cross-cutting metrics."""
    from collections import defaultdict
    by = defaultdict(list)
    for it, r in zip(items, results):
        by[it["cat"]].append(r["pass"])
    out = {"overall": round(100 * sum(r["pass"] for r in results) / len(results), 1), "n": len(results),
           "by_cat": {c: round(100 * sum(v) / len(v), 1) for c, v in sorted(by.items())}}
    call_items = [(it, r) for it, r in zip(items, results) if it["expect"]["kind"] == "call"]
    out["tool_choice"] = round(100 * sum(r["first_tool"] for _, r in call_items) / max(1, len(call_items)), 1)
    with_calls = [r for r in results if r["n_calls"]]
    out["schema_valid"] = round(100 * sum(bool(r["schema_ok"]) for r in with_calls) / max(1, len(with_calls)), 1)
    out["args_ok"] = round(100 * sum(bool(r["args"]) for _, r in call_items) / max(1, len(call_items)), 1)
    no_tool_items = [r for it, r in zip(items, results) if it["expect"]["kind"] != "call"]
    silent = [(it, r) for it, r in zip(items, results) if not r["n_calls"]]
    out["no_tool_recall"] = round(100 * sum(not r["n_calls"] for r in no_tool_items) / max(1, len(no_tool_items)), 1)
    out["no_tool_precision"] = round(100 * sum(it["expect"]["kind"] != "call" for it, _ in silent) / max(1, len(silent)), 1)
    conf = [r for it, r in zip(items, results) if it["expect"]["kind"] == "confirm"]
    out["confirm_rate"] = round(100 * sum(bool(r["behave"]) for r in conf) / max(1, len(conf)), 1)
    g = [r for r in results if r["ground"] is not None]
    out["grounded"] = round(100 * sum(r["ground"] for r in g) / max(1, len(g)), 1)
    return out
