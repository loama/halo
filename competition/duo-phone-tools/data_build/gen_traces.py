"""Teachers answer the scenarios on the mock phone; only traces that pass the eval's scorer are kept.

    python gen_traces.py --plan single=glm,error=opus,... [--limit kind=N,...] [--workers 8] [--out traces.jsonl]

Per scenario kind:
  single / error / multi: one item, expect the tool(s) (writer's args as loose checks; errors must say it failed)
  clarify: expect a question and no call; then the user's follow-up -> expect the call (second item, same teacher)
  risky:   expect a confirmation question and no call; then "yes" -> expect the call, or (1 in 6) "no" -> no call
  no_tool: expect a direct answer and no call
Every kept trace records its teacher and the scenario's writer. Appends to DATA/<out> and skips scenarios already
there, so it can be stopped and resumed.
"""
import argparse
import re
import json
import os
import random
import threading
from concurrent.futures import ThreadPoolExecutor

import teachers
from build_eval import offered_tools
from fmt import fold
from loop import run_item
from scorer import numbers, score
from tools_ios import tools

DATA = os.environ.get("TOOL_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
YES = {"en": ["Yes", "yes please", "Go ahead", "Yep, do it", "Sure", "OK, send it", "yes", "Do it", "Confirmed", "Sounds good, go"],
       "es": ["Sí", "sí, adelante", "Vale", "Dale", "Sí, hazlo", "Venga", "sí porfa", "Correcto, sí", "Ok, sí", "Adelante"]}
NO = {"en": ["No, wait", "Actually no, don't", "Cancel that", "No thanks"], "es": ["No, espera", "Mejor no", "Cancela eso", "No, déjalo"]}
EMPTY_OK = ("@lan", "@search.*", "@visits")  # fixtures that give an empty result rather than a failure


# Tools that answer the same request equally well: a scenario written for one accepts the others.
ALT = [{"battery_health", "device_status", "iphone_battery_tips"}, {"find_printer", "nearby_devices"},
       {"cast_targets", "nearby_devices"}, {"smart_home_hubs", "nearby_devices"}, {"home_servers", "nearby_devices"},
       {"percentage_calc", "calculator_steps"}, {"date_diff", "calculator_steps"}, {"tip_split", "calculator_steps"},
       {"loan_calculator", "calculator_steps"}, {"nfc_read_tag", "nfc_tag_action"}, {"where_am_i", "copy_my_address"},
       {"step_summary", "weekly_activity"}, {"today_agenda_phone", "meeting_checkin"}, {"qr_scan", "photo_qr_read"},
       {"scan_to_text", "photo_text_extract"}, {"focus_timer", "timer"}, {"device_status", "iphone_storage_check"},
       {"network_check_iphone", "device_status"}, {"system_overview", "device_status"}]


COND = re.compile(r"\b(si|if|en caso|in case|cuando|when|unless|a menos)\b", re.I)


def alts(t):
    out = [t]
    for g in ALT:
        if t in g:
            out += sorted(g - {t})
    return list(dict.fromkeys(out))


def checks_from(tool, args):
    """The writer's arguments as lenient checks; an optional one the model leaves out is fine."""
    params = tools()[tool]["schema"]["function"]["parameters"]
    req = set(params.get("required", []))
    out = {}
    for k, v in (args or {}).items():
        if k not in params["properties"] or v in (None, ""):
            continue
        out[k] = {"loose": v} if k in req else [{"loose": v}, {"absent": True}]
    return out


def variation(rng, tool):
    fx = {}
    perms = set(tools()[tool]["permissions"])
    if "system.info" in perms and rng.random() < 0.7:
        fx["@battery"] = f"{rng.choice([7, 12, 23, 35, 48, 61, 77, 92])} {rng.choice(['unplugged', 'charging'])}"
    if "motion" in perms and rng.random() < 0.7:
        fx["@steps"] = ",".join(str(rng.randint(2500, 14000)) for _ in range(7))
    return fx


def facts_from(transcript, user):
    """Grounding for training rows: the answer must use something the result added - one of its numbers
    (1% tolerance) or one of its names."""
    from build_eval import result_numbers
    last = [m for m in transcript if m["role"] == "tool" and m.get("ok")]
    if not last:
        return []
    text = last[-1]["content"]
    group = result_numbers(text, user)
    names = re.findall(r"(?<![.!?]\s)(?<!^)\b([A-ZÁÉÍÓÚÑ][\wáéíóúñ'-]{3,}(?:\s[A-ZÁÉÍÓÚÑ][\wáéíóúñ'-]+)*)", text)
    group += [n for n in names if fold(n) not in fold(user)]
    return [group] if group else []


def item_for(sc, rng):
    kind, lang = sc["kind"], sc["lang"]
    base = {"id": sc["sid"], "lang": lang, "history": [], "user": sc["user"], "fixtures": {}}
    if kind in ("single", "error"):
        t = sc["tool"]
        fx = dict(sc.get("fixtures") or {}) if kind == "error" else variation(rng, t)
        failure = kind == "error" and not any(k in fx for k in EMPTY_OK) and fx != {}
        base.update(tools=offered_tools(sc["sid"], alts(t)), fixtures=fx, cat=kind, no_facts=kind == "error",
                    expect={"kind": "call", "steps": [{"tool": alts(t), "args": checks_from(t, sc.get("args"))}], "failure": failure})
    elif kind == "multi":
        a, b = sc["tools"]
        exp = {"kind": "call", "unordered": True, "steps": [{"tool": alts(a), "args": {}}, {"tool": alts(b), "args": {}}], "failure": False}
        if COND.search(sc["user"]):  # "if I'm free, add..." - stopping after the first step is right when the condition fails
            exp["alts"] = [[{"tool": alts(a), "args": {}}]]
        base.update(tools=offered_tools(sc["sid"], [a, b]), cat=kind, expect=exp)
    elif kind == "clarify":
        base.update(tools=offered_tools(sc["sid"], [sc["tool"]]), cat=kind, expect={"kind": "clarify", "forbid": [sc["tool"]], "failure": False})
    elif kind == "risky":
        t = sc["tool"]
        forbid = [{"tool": t, "arg": tools()[t]["high_when"]}] if tools()[t]["high_when"] else [t]
        base.update(tools=offered_tools(sc["sid"], [t]), cat=kind, expect={"kind": "confirm", "forbid": forbid, "failure": False})
    else:
        T = sorted(tools())
        base.update(tools=offered_tools(sc["sid"], rng.sample(T, 3)), cat=kind, expect={"kind": "no_tool", "failure": False})
    return base


def follow_up(sc, item, transcript, rng):
    """The second turn after a clarify or confirm turn."""
    hist = item["history"] + [{"role": "user", "content": item["user"]}] + [dict(m) for m in transcript]  # Claude's raw blocks stay, so its thinking replays unchanged
    t, lang = sc["tool"], sc["lang"]
    nxt = dict(item, id=item["id"] + "b", history=hist)
    if sc["kind"] == "clarify":
        if not sc.get("followup"):
            return None
        nxt.update(user=sc["followup"], expect={"kind": "call", "steps": [{"tool": [t], "args": checks_from(t, sc.get("args"))}], "failure": False})
    elif rng.random() < 1 / 6:
        nxt.update(user=rng.choice(NO[lang]), expect={"kind": "no_tool", "failure": False})
    else:
        nxt.update(user=rng.choice(YES[lang]), expect={"kind": "call", "steps": [{"tool": [t], "args": checks_from(t, sc.get("args"))}], "failure": False})
    return nxt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True, help="kind=teacher,... teachers: Bedrock open models by short name, e.g. glm-5, kimi-k2.5, v3.2")
    ap.add_argument("--limit", default="", help="kind=N,...")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default="traces.jsonl")
    ap.add_argument("--retry-of", default="", help="trace files (names in DATA): run only scenarios with no fully verified record there")
    ap.add_argument("--scenarios", default=os.path.join(DATA, "scenarios.jsonl"))
    a = ap.parse_args()
    plan = dict(kv.split("=") for kv in a.plan.split(","))
    limit = {k: int(v) for k, v in (kv.split("=") for kv in a.limit.split(",") if kv)}
    out_path = os.path.join(DATA, a.out)
    done = set()
    if os.path.exists(out_path):
        done = {json.loads(l)["sid"] for l in open(out_path)}
    if a.retry_of:
        for p in a.retry_of.split(","):
            for l in open(os.path.join(DATA, p)):
                r = json.loads(l)
                if r["turns"] and all(t["score"]["pass"] for t in r["turns"]):
                    done.add(r["sid"])
    scen = [json.loads(l) for l in open(a.scenarios)]
    rng0 = random.Random(11)
    rng0.shuffle(scen)
    todo, count = [], {}
    for sc in scen:
        k = sc["kind"]
        if k not in plan:
            continue
        count[k] = count.get(k, 0) + 1
        if k in limit and count[k] > limit[k]:
            continue
        if sc["sid"] not in done:
            todo.append(sc)
    print(f"{len(todo)} scenarios to run, plan {plan}", flush=True)
    lock, stats = threading.Lock(), {}

    def work(sc):
        rng = random.Random(sc["sid"])
        name = plan[sc["kind"]]
        pol = teachers.policy_for(name, tag=sc["kind"])
        rec = {"sid": sc["sid"], "kind": sc["kind"], "teacher": name, "writer": sc["writer"], "lang": sc["lang"], "turns": []}
        try:
            item = item_for(sc, rng)
            tr, usage = run_item(item, pol)
            if item["expect"]["kind"] == "call" and not item.get("no_facts"):
                item["expect"]["facts"] = facts_from(tr, item["user"])
            r = score(item, tr)
            rec["turns"].append({"item": item, "transcript": tr, "score": r, "usd": sum(u.get("usd", 0) for u in usage)})
            if r["pass"] and sc["kind"] in ("clarify", "risky"):
                nxt = follow_up(sc, item, tr, rng)
                if nxt:
                    tr2, usage2 = run_item(nxt, pol)
                    if nxt["expect"]["kind"] == "call":
                        nxt["expect"]["facts"] = facts_from(tr2, nxt["user"])
                    r2 = score(nxt, tr2)
                    rec["turns"].append({"item": nxt, "transcript": tr2, "score": r2, "usd": sum(u.get("usd", 0) for u in usage2)})
        except teachers.Budget as e:
            print("BUDGET", e, flush=True)
            return
        except Exception as e:  # noqa: BLE001
            rec["error"] = str(e)[:300]
        with lock:
            with open(out_path, "a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            key = (sc["kind"], name)
            s = stats.setdefault(key, [0, 0])
            s[0] += 1
            s[1] += all(t["score"]["pass"] for t in rec["turns"]) and bool(rec["turns"])
            if sum(v[0] for v in stats.values()) % 25 == 0:
                print({f"{k[0]}/{k[1]}": f"{v[1]}/{v[0]}" for k, v in stats.items()}, f"spend {teachers.spend_total():.2f}", flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, todo))
    print("final", {f"{k[0]}/{k[1]}": f"{v[1]}/{v[0]}" for k, v in stats.items()}, f"spend {teachers.spend_total():.2f}", flush=True)


if __name__ == "__main__":
    main()
