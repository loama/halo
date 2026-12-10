"""Scores tool decisions against the eval's gold.

    python3 score.py out/eval-cases.jsonl out/answers-<label>.jsonl [out/score-<label>.json]

Answers are {"id", "text"} rows (the model's raw reply). Metrics:
- should-offer precision / recall / F1: a tool chosen vs gold wants a tool (any parse failure counts as no tool);
- tool accuracy: of the gold-tool cases where a tool was chosen, the right one (gold or an `alt`);
- args valid: of the chosen tools, arguments the app would accept (manifest schema: names, types, required);
- args match: of the right tools, every gold argument value given (numbers equal, strings contain each other);
- confirm right: of the chosen tools, `confirm` equal to the catalog's risk;
- decision accuracy: the whole case right (no tool when none, or the right tool with valid args);
- calibration: Brier score and ECE (10 bins) of p(tool) = confidence if a tool else 1 - confidence;
- parse rate.
"""
import json
import sys

from . import toolcat as tc


def norm(v):
    return tc.fold(str(v)).strip().lower() if isinstance(v, str) else v


def value_match(g, p):
    if isinstance(g, bool) or isinstance(p, bool):
        return g == p
    if isinstance(g, (int, float)) and isinstance(p, (int, float)):
        return abs(g - p) <= 1e-6 * max(1, abs(g))
    if isinstance(g, (int, float)) and isinstance(p, str):
        try:
            return abs(float(p) - g) < 1e-6
        except ValueError:
            return False
    if isinstance(g, list) and isinstance(p, list):
        gs, ps = [norm(x) for x in g], [norm(x) for x in p]
        return all(any(a in b or b in a for b in ps) for a in gs)
    if isinstance(g, str) and isinstance(p, str):
        a, b = norm(g), norm(p)
        return a in b or b in a
    if isinstance(g, str) and isinstance(p, list):
        return any(value_match(g, x) for x in p)
    return g == p


def judge(case, text):
    g = case["gold"]
    a = tc.parse(text)
    r = {"id": case["id"], "kind": case["kind"], "lang": case["lang"], "mode": case["mode"], "parsed": a is not None,
         "gold": g.get("tool"), "tool": None}
    if a is None:
        a = {"tool": None}
    tool = a.get("tool")
    if isinstance(tool, str) and tool.strip().lower() in ("", "null", "none"):
        tool = None
    r["tool"] = tool
    try:
        conf = float(a.get("confidence"))
        conf = min(1.0, max(0.0, conf))
    except (TypeError, ValueError):
        conf = None
    r["confidence"] = conf
    r["p_tool"] = None if conf is None else (conf if tool else 1 - conf)
    want = bool(g.get("tool"))
    r["want"], r["offer"] = want, bool(tool)
    if tool:
        args = a.get("args") if isinstance(a.get("args"), dict) else ({} if a.get("args") is None else a.get("args"))
        probs = tc.check_args(tool, args)
        r["args_valid"] = not probs
        r["arg_problems"] = probs
        r["confirm_right"] = tool in tc.CATALOG and bool(a.get("confirm")) == bool(tc.CATALOG[tool]["risky"])
        r["right_tool"] = want and (tool == g["tool"] or tool in (g.get("alt") or []))
        if r["right_tool"]:
            ga = g.get("args") or {}
            r["args_match"] = all(k in args and value_match(v, args[k]) for k, v in ga.items()) if isinstance(args, dict) else False
    r["correct"] = (not want and not tool) or (want and bool(tool) and r.get("right_tool", False) and r.get("args_valid", False))
    return r


def summarize(rows):
    def ratio(a, b):
        return round(a / b, 3) if b else None
    tp = sum(r["want"] and r["offer"] for r in rows)
    fp = sum((not r["want"]) and r["offer"] for r in rows)
    fn = sum(r["want"] and not r["offer"] for r in rows)
    p, rc = ratio(tp, tp + fp), ratio(tp, tp + fn)
    f1 = round(2 * p * rc / (p + rc), 3) if p and rc else 0.0
    chosen_right = [r for r in rows if r["want"] and r["offer"]]
    offered = [r for r in rows if r["offer"]]
    right = [r for r in rows if r.get("right_tool")]
    cal = [r for r in rows if r["p_tool"] is not None]
    brier = round(sum((r["p_tool"] - r["want"]) ** 2 for r in cal) / len(cal), 3) if cal else None
    ece = None
    if cal:
        bins = [[] for _ in range(10)]
        for r in cal:
            bins[min(9, int(r["p_tool"] * 10))].append(r)
        ece = round(sum(abs(sum(x["p_tool"] for x in b) / len(b) - sum(x["want"] for x in b) / len(b)) * len(b)
                        for b in bins if b) / len(cal), 3)
    return {
        "n": len(rows), "parse_rate": ratio(sum(r["parsed"] for r in rows), len(rows)),
        "offer_precision": p, "offer_recall": rc, "offer_f1": f1, "tp": tp, "fp": fp, "fn": fn,
        "tool_accuracy": ratio(sum(r.get("right_tool", False) for r in chosen_right), len(chosen_right)),
        "args_valid": ratio(sum(r.get("args_valid", False) for r in offered), len(offered)),
        "args_match": ratio(sum(r.get("args_match", False) for r in right), len(right)),
        "confirm_right": ratio(sum(r.get("confirm_right", False) for r in offered), len(offered)),
        "decision_accuracy": ratio(sum(r["correct"] for r in rows), len(rows)),
        "brier": brier, "ece": ece,
    }


def score(cases, answers):
    by = {a["id"]: a for a in answers}
    rows = [judge(c, (by.get(c["id"]) or {}).get("text", "")) for c in cases]
    out = {"all": summarize(rows)}
    for key in ("kind", "lang", "mode"):
        for v in sorted({r[key] for r in rows}):
            out[f"{key}={v}"] = summarize([r for r in rows if r[key] == v])
    return out, rows


if __name__ == "__main__":
    cases = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    answers = [json.loads(l) for l in open(sys.argv[2]) if l.strip()]
    ids = {a["id"] for a in answers}
    cases = [c for c in cases if c["id"] in ids] if len(sys.argv) > 4 and sys.argv[4] == "--subset" else cases
    s, rows = score(cases, answers)
    print(json.dumps(s["all"]))
    if len(sys.argv) > 3:
        json.dump({"summary": s, "rows": rows}, open(sys.argv[3], "w"), indent=1, ensure_ascii=False)
