"""Teachers answer the run 3 clarify scenarios (gen_clarify3.py) on the mock phone; only fully passing records are kept.

    python gen_traces3.py --scenarios build/c3-clean.jsonl --teacher v3.2 --out c3-traces-v3.2.jsonl [--retry-of a.jsonl,b.jsonl]

Stages per scenario (a record is kept only if every turn passes the scorer):
  ask      turn 1 expects one question and no call at all; turn 2 (the user's answer) expects the call.
  hist     the history holds the answer: expect the call, no question.
  contrast everything is given: expect the call.
  infer    two tools: expect both calls, no question.
For the high-risk tools (send, call, share, write a tag) the call is preceded by a confirmation question and a "yes", as in run 2.
"""
import argparse
import json
import os
import random
import threading
from concurrent.futures import ThreadPoolExecutor

import teachers
from build_eval import offered_tools
from gen_traces import YES, alts, checks_from, facts_from
from loop import run_item
from scorer import score
from tools_ios import tools

DATA = os.environ.get("TOOL_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
MAX_Q_CHARS = 400


def one_question(final):
    return (final.count("?") <= 1) and len(final) <= MAX_Q_CHARS


HINT = ("\n\nRule for required arguments: never invent or guess one. If the user's reference is one you cannot resolve from the conversation "
        "or with a lookup tool (e.g. 'there', 'her place', 'my cousin's', 'the usual place', 'that link', text they say they will send later, "
        "a bare number with no unit, a missing duration or time), reply with exactly ONE short question asking for that one thing and call nothing. "
        "If the chat already holds it, or a lookup tool (agenda, location, contacts, parking) can find it, use that instead of asking. "
        "Optional arguments never need a question. Do not ask to confirm details the user already gave, except the usual confirmation before "
        "sending, calling, sharing or deleting.")
JUDGE = {"glm-5": "v3.2", "kimi-k2.5": "glm-5", "v3.2": "glm-5"}


def judge_question(sc, final, teacher):
    """Open-weight judge: the reply asks one question and it is about the missing required argument, not an optional detail."""
    req = ", ".join(tools()[sc["tool"]]["schema"]["function"]["parameters"]["required"])
    prompt = (f"A phone assistant got this request: {sc['user']!r}\nThe tool needs these required arguments: {req}. "
              f"The one the request leaves out or blurs is: {sc.get('missing')}.\nThe assistant replied: {final!r}\n\n"
              "Answer YES only if ALL hold: (1) the reply asks for exactly that missing piece, (2) it asks nothing else (no optional "
              "details such as duration or title unless that is the missing piece, no request to confirm what the user already said). "
              "A polite opening is fine. Otherwise answer NO. Reply with YES or NO only.")
    pol = teachers.policy_for(JUDGE[teacher], tag="c3-judge", max_tokens=20, temperature=0.0)
    out = pol([{"role": "system", "content": "You are a strict grader."}, {"role": "user", "content": prompt}], [])
    return out["content"].strip().upper().startswith("YES")


def call_expect(sc):
    if sc["skind"] == "infer":
        a, b = sc["tools"]
        return {"kind": "call", "unordered": True, "steps": [{"tool": alts(a), "args": {}}, {"tool": alts(b), "args": {}}], "failure": False}
    t = sc["tool"]
    return {"kind": "call", "steps": [{"tool": [t], "args": checks_from(t, sc.get("args"))}], "failure": False}


def run_record(sc, pol, rng, teacher):
    T = tools()
    lang, skind = sc["lang"], sc["skind"]
    wanted = sc["tools"] if skind == "infer" else [sc["tool"]]
    tl = offered_tools(sc["sid"], wanted)
    risky = skind != "infer" and T[sc["tool"]]["risk"] == "high"
    hist = [dict(m) for m in sc.get("history", [])]
    plan = []  # (user text, expectation, label)
    if skind == "ask":
        plan.append((sc["user"], {"kind": "clarify", "forbid": list(tl), "failure": False}, "ask"))
        user2 = sc["followup"]
    else:
        user2 = sc["user"]
    if risky:
        plan.append((user2, {"kind": "confirm", "forbid": [sc["tool"]], "failure": False}, "confirm"))
        plan.append((rng.choice(YES[lang]), call_expect(sc), "call"))
    else:
        plan.append((user2, call_expect(sc), "call"))
    turns = []
    for k, (user, exp, label) in enumerate(plan):
        item = {"id": sc["sid"] + "abc"[k], "lang": lang, "history": hist, "user": user, "fixtures": {}, "tools": tl,
                "cat": "clarify", "expect": exp}
        tr, usage = run_item(item, pol)
        if exp["kind"] == "call":
            exp["facts"] = facts_from(tr, user)
        r = score(item, tr)
        if label in ("ask", "confirm"):
            final = tr[-1]["content"] if tr else ""
            r["pass"] = bool(r["pass"]) and not any(m["tool_calls"] for m in tr if m["role"] == "assistant") and one_question(final)
            if label == "ask" and r["pass"]:
                r["pass"] = r["judge"] = judge_question(sc, final, teacher)
        turns.append({"item": item, "transcript": tr, "score": r, "usd": sum(u.get("usd", 0) for u in usage), "label": label})
        if not r["pass"]:
            break
        hist = hist + [{"role": "user", "content": user}] + [{k2: v for k2, v in m.items() if k2 != "raw"} for m in tr]
    return turns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", required=True)
    ap.add_argument("--teacher", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--retry-of", default="")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--hint", action="store_true", help="teacher-only extra rule on required arguments (not in the training prompt)")
    a = ap.parse_args()
    out_path = os.path.join(DATA, a.out)
    done = set()
    if os.path.exists(out_path):
        done = {json.loads(l)["sid"] for l in open(out_path)}
    for p in filter(None, a.retry_of.split(",")):
        for l in open(os.path.join(DATA, p)):
            r = json.loads(l)
            if r["turns"] and all(t["score"]["pass"] for t in r["turns"]) and not r.get("error"):
                done.add(r["sid"])
    scen = [json.loads(l) for l in open(a.scenarios)]
    todo = [s for s in scen if s["sid"] not in done]
    if a.limit:
        todo = todo[:a.limit]
    print(len(todo), "to run", flush=True)
    lock, st = threading.Lock(), {}

    def work(sc):
        rng = random.Random(sc["sid"])
        base_pol = teachers.policy_for(a.teacher, tag="c3-" + sc["skind"])

        def pol(messages, tool_ids):
            if a.hint:
                messages = [dict(messages[0], content=messages[0]["content"] + HINT)] + messages[1:]
            return base_pol(messages, tool_ids)
        rec = {"sid": sc["sid"], "kind": "clarify" if sc["skind"] == "ask" else "clarify_contrast", "skind": sc["skind"],
               "teacher": a.teacher, "writer": sc["writer"], "lang": sc["lang"], "turns": []}
        try:
            rec["turns"] = run_record(sc, pol, rng, a.teacher)
        except teachers.Budget as e:
            print("BUDGET", e, flush=True)
            return
        except Exception as e:  # noqa: BLE001
            rec["error"] = str(e)[:300]
        ok = bool(rec["turns"]) and all(t["score"]["pass"] for t in rec["turns"]) and not rec.get("error")
        with lock:
            with open(out_path, "a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            s = st.setdefault(sc["skind"], [0, 0]); s[0] += 1; s[1] += ok
            if sum(v[0] for v in st.values()) % 25 == 0:
                print({k: f"{v[1]}/{v[0]}" for k, v in st.items()}, f"spend {teachers.spend_total():.2f}", flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, todo))
    print("final", {k: f"{v[1]}/{v[0]}" for k, v in st.items()}, f"spend {teachers.spend_total():.2f}", flush=True)


if __name__ == "__main__":
    main()
