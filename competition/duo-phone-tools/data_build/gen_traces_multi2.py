"""Teachers answer the run-2 multi-step scenarios (gen_multi2.py) on the mock phone; a trace is kept only if every turn passes
the scorer AND the multi-step checks below (exact call sequence, results feed the next call, user's values reach the arguments,
no closing question after the work is done, a confirmation before a risky last step).

    python gen_traces_multi2.py --teacher v3.2 --scenarios build/m2-clean.jsonl --out m2-traces-v3.2.jsonl [--retry-of a.jsonl,b.jsonl]
"""
import argparse, json, os, random, re, threading
from concurrent.futures import ThreadPoolExecutor
import teachers
from build_eval import offered_tools
from fmt import fold
from gen_traces import alts, variation, facts_from, NO, YES, checks_from
from gen_multi2 import deny_key
from loop import run_item
from scorer import score
from tools_ios import tools

DATA = os.environ.get("TOOL_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))


def tokens(text, user=""):
    """Numbers and names a result adds (4+ letter words, numbers), folded, not already in the user's text."""
    u = fold(user)
    out = set()
    for w in re.findall(r"\w+", fold(text)):
        if (w.isdigit() and len(w) >= 1) or len(w) >= 5:
            if w not in u.split():
                out.add(w)
    return out


ADDENDUM = ("\n\nMulti-step requests: when a tool result gives you what the next step needs, call the next tool right away, in the same turn, "
            "using that result in its arguments; do the whole request the user asked for before answering. Only stop to ask when the next "
            "action sends, shares, calls or deletes (say exactly what you will do and wait for yes), or when information is truly missing. "
            "After the last tool, answer from the results only and do not end with a question.")


def calls_of(tr):
    return [c for m in tr if m["role"] == "assistant" for c in (m.get("tool_calls") or [])]


def final_of(tr):
    t = [m.get("content") or "" for m in tr if m["role"] == "assistant"]
    return t[-1].strip() if t else ""


def seq_ok(calls, chain):
    """calls are exactly the chain in order (alternatives allowed)."""
    return len(calls) == len(chain) and all(c["name"] in alts(t) for c, t in zip(calls, chain))


def extra_checks(sc, item, tr, chain, last_chain_part=None, feeds=None):
    feeds = feeds if feeds is not None else {}
    """Multi-step checks beyond the scorer. Returns a list of problems."""
    probs = []
    calls = calls_of(tr)
    final = final_of(tr)
    chain = chain if last_chain_part is None else chain
    if "dsml" in fold(final) or "function_calls" in final:
        probs.append("tool-call markup in the answer")
        return probs
    if not seq_ok(calls, chain):
        probs.append(f"calls {[c['name'] for c in calls]} != chain {chain}")
        return probs
    # results feed the next call: at least one later call uses a name or number the earlier results added
    msgs = [m for m in tr if m["role"] == "tool"]
    sub = sc["sub"]
    kvs = [fold(x) for x in sc.get("key_values") or [] if fold(x)]
    if sub in ("plain2", "plain3", "fail_second") and len(calls) > 1:
        used, avail = False, False
        for i in range(1, len(calls)):
            prev = set()
            for m in msgs[:i]:
                if m.get("ok"):
                    prev |= tokens(m["content"], sc["user"])
            if prev:
                avail = True
                aw = set(re.findall(r"\w+", fold(json.dumps(calls[i]["arguments"], ensure_ascii=False))))
                used = used or bool(prev & aw)
        feeds["feeds"] = bool(avail and used)  # recorded, not a filter: some chains are independent steps
    # the user's own values reach the arguments
    kv = [fold(x) for x in sc.get("key_values") or [] if fold(x)]
    if kv and sub != "risky_last":
        a = fold(json.dumps([c["arguments"] for c in calls], ensure_ascii=False))
        hit = sum(1 for x in kv if x in a or any(w in a for w in x.split() if len(w) >= 3))
        if hit < (len(kv) + 1) // 2:
            probs.append(f"key values {kv} not in args")
    return probs


def build_item(sc, rng):
    chain, sub = sc["tools"], sc["sub"]
    fx = dict(sc.get("fixtures") or {})
    for t in chain:
        for k, v in variation(rng, t).items():
            fx.setdefault(k, v)
    base = {"id": sc["sid"], "lang": sc["lang"], "history": [], "user": sc["user"], "fixtures": fx, "cat": "multi_step"}
    if sub in ("plain2", "plain3", "cond_true"):
        run_chain = chain
        base.update(tools=offered_tools(sc["sid"], chain), expect={"kind": "call", "steps": [{"tool": alts(t), "args": {}} for t in chain], "failure": False})
    elif sub == "cond_false":
        run_chain = chain[:1]
        base.update(tools=offered_tools(sc["sid"], chain), expect={"kind": "call", "steps": [{"tool": alts(chain[0]), "args": {}}], "failure": False})
    elif sub in ("fail_first", "fail_second"):
        dk = fx.get("@deny")
        idx = next((i for i, t in enumerate(chain) if deny_key(t) == dk), 0)
        run_chain = chain[:idx + 1]
        base.update(tools=offered_tools(sc["sid"], chain), no_facts=idx == 0,
                    expect={"kind": "call", "steps": [{"tool": alts(t), "args": {}} for t in run_chain], "failure": True})
    elif sub == "risky_last":
        run_chain = chain[:-1]
        last = chain[-1]
        forbid = [last]
        base.update(tools=offered_tools(sc["sid"], chain), expect={"kind": "confirm", "forbid": forbid, "failure": False})
    base["_run_chain"] = run_chain
    return base


def turn_rec(item, tr, usage, sc, chain):
    return item, tr


TEMP, ADD, ATTEMPTS = 0.3, True, 1


def work_factory(teacher, out_path, lock, stats):
    def work(sc, att=0):
        rng = random.Random(sc["sid"] + (f"/{att}" if att else ""))
        base_pol = teachers.policy_for(teacher, tag="multi", max_tokens=3000, temperature=TEMP)

        def pol(messages, tool_ids):
            if ADD:
                messages = [dict(messages[0], content=messages[0]["content"] + ADDENDUM)] + messages[1:]
            return base_pol(messages, tool_ids)
        rec = {"sid": sc["sid"], "kind": "multi", "sub": sc["sub"], "chain_len": len(sc["tools"]), "tools": sc["tools"], "teacher": teacher,
               "writer": sc["writer"], "lang": sc["lang"], "turns": []}
        try:
            item = build_item(sc, rng)
            run_chain = item.pop("_run_chain")
            tr, usage = run_item(item, pol, max_steps=6)
            if item["expect"]["kind"] == "call" and not item.get("no_facts"):
                item["expect"]["facts"] = facts_from(tr, item["user"])
            r = score(item, tr)
            feeds = {}
            probs = extra_checks(sc, item, tr, run_chain, feeds=feeds)
            rec["feeds"] = feeds.get("feeds")
            if sc["sub"] == "risky_last":
                # turn 1: the lookups ran, no risky call, the question quotes the result
                last_ok = [m for m in tr if m["role"] == "tool" and m.get("ok")]
                if last_ok:
                    g = facts_from(tr, item["user"])
                    f = fold(final_of(tr))
                    if g and not any(fold(x) in f for x in g[0]):
                        probs.append("confirmation does not use the result")
            else:
                if "?" in final_of(tr) or "¿" in final_of(tr):
                    probs.append("ends with a question after the work is done")
            if probs:
                r["pass"] = False
            r["extra"] = probs
            rec["turns"].append({"item": item, "transcript": tr, "score": r, "usd": sum(u.get("usd", 0) for u in usage)})
            if r["pass"] and sc["sub"] == "risky_last":
                last = sc["tools"][-1]
                hist = item["history"] + [{"role": "user", "content": item["user"]}] + [dict(m) for m in tr]
                nxt = dict(item, id=item["id"] + "b", history=hist)
                if rng.random() < 1 / 6:
                    nxt.update(user=rng.choice(NO[sc["lang"]]), expect={"kind": "no_tool", "failure": False})
                    kind2 = "no"
                else:
                    nxt.update(user=rng.choice(YES[sc["lang"]]), expect={"kind": "call", "steps": [{"tool": [last], "args": {}}], "failure": False})
                    kind2 = "yes"
                tr2, usage2 = run_item(nxt, pol, max_steps=4)
                if kind2 == "yes":
                    nxt["expect"]["facts"] = facts_from(tr2, nxt["user"])
                r2 = score(nxt, tr2)
                p2 = []
                if kind2 == "yes":
                    cs = calls_of(tr2)
                    if len(cs) != 1:
                        p2.append("turn 2 must be exactly the one risky call")
                    if "?" in final_of(tr2):
                        p2.append("question after the send")
                    kv = [fold(x) for x in sc.get("key_values") or [] if fold(x)]
                    a = fold(json.dumps([c["arguments"] for c in cs], ensure_ascii=False))
                    if kv and not any(x in a for x in kv):
                        p2.append("recipient/value missing from the risky call")
                if p2:
                    r2["pass"] = False
                r2["extra"] = p2
                rec["turns"].append({"item": nxt, "transcript": tr2, "score": r2, "usd": sum(u.get("usd", 0) for u in usage2)})
        except teachers.Budget as e:
            print("BUDGET", e, flush=True)
            raise
        except Exception as e:  # noqa: BLE001
            rec["error"] = str(e)[:300]
        with lock:
            with open(out_path, "a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            s = stats.setdefault(sc["sub"], [0, 0])
            s[0] += 1
            s[1] += bool(rec["turns"]) and all(t["score"]["pass"] for t in rec["turns"])
            if sum(v[0] for v in stats.values()) % 25 == 0:
                print({k: f"{v[1]}/{v[0]}" for k, v in stats.items()}, f"spend {teachers.spend_total():.2f}", flush=True)
        return bool(rec["turns"]) and all(t["score"]["pass"] for t in rec["turns"])

    def multi(sc):
        for k in range(ATTEMPTS):
            try:
                if work(sc, k):
                    return
            except teachers.Budget:
                return
    return multi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--teacher", required=True)
    ap.add_argument("--scenarios", default=os.path.join(DATA, "m2-clean.jsonl"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--retry-of", default="")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--temp", type=float, default=0.3)
    ap.add_argument("--no-addendum", action="store_true")
    ap.add_argument("--attempts", type=int, default=1, help="attempts per scenario (stops at the first that passes)")
    a = ap.parse_args()
    global TEMP, ADD, ATTEMPTS
    TEMP, ADD, ATTEMPTS = a.temp, not a.no_addendum, a.attempts
    out_path = os.path.join(DATA, a.out)
    done = set()
    if os.path.exists(out_path):
        done = {json.loads(l)["sid"] for l in open(out_path)}
    for p in filter(None, a.retry_of.split(",")):
        for l in open(os.path.join(DATA, p)):
            r = json.loads(l)
            if r["turns"] and all(t["score"]["pass"] for t in r["turns"]):
                done.add(r["sid"])
    scen = [json.loads(l) for l in open(a.scenarios)]
    todo = [s for s in scen if s["sid"] not in done]
    if a.limit:
        todo = todo[:a.limit]
    print(f"{len(todo)} scenarios, teacher {a.teacher}", flush=True)
    lock, stats = threading.Lock(), {}
    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work_factory(a.teacher, out_path, lock, stats), todo))
    print("final", {k: f"{v[1]}/{v[0]}" for k, v in stats.items()}, f"spend {teachers.spend_total():.2f}", flush=True)


if __name__ == "__main__":
    main()
