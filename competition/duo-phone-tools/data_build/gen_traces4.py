"""Run 4 traces for single / no_tool / error scenarios (gen_run4.py). gen_traces.py with two changes:
  no_tool: the scenario's topic tool and its same-category tools are offered (a tool that looks right is on the list), expect no call;
  error:   a trace is dropped if it repeats an identical failing call or makes more than 2 calls (stop and say plainly what failed).
Multi-step scenarios go through gen_traces_multi2.py.

    python gen_traces4.py --plan single=v3.2,no_tool=v3.2,error=v3.2 --scenarios build/r4-scenarios.jsonl --out r4-traces-v3.2.jsonl
"""
import json
import gen_traces as G
from r4filters import style_problems
from build_eval import offered_tools

_item_for, _score = G.item_for, G.score


def item_for(sc, rng):
    if sc["kind"] == "no_tool" and sc.get("tool"):
        return {"id": sc["sid"], "lang": sc["lang"], "history": [], "user": sc["user"], "fixtures": {}, "cat": "no_tool",
                "tools": offered_tools(sc["sid"], [sc["tool"]]), "expect": {"kind": "no_tool", "failure": False}}
    return _item_for(sc, rng)


def score(item, tr):
    r = _score(item, tr)
    if item.get("cat") == "error":
        calls = [(c["name"], json.dumps(c["arguments"], sort_keys=True)) for m in tr if m["role"] == "assistant" for c in (m.get("tool_calls") or [])]
        if len(calls) > 2 or len(set(calls)) < len(calls):
            r["pass"] = False
            r["extra"] = ["repeated or too many calls after a failure"]
    sp = style_problems(item.get('cat'), tr)
    if sp:
        r['pass'] = False
        r['extra'] = (r.get('extra') or []) + sp
    return r


G.item_for, G.score = item_for, score

ADD = ("\n\nStyle: answer directly and briefly in the user's language. Do not end with a question and do not offer more help or follow-ups. "
       "After a tool result use one to three short sentences from the result only. If a tool failed, say plainly that it failed and why, "
       "give the one thing the user can do, and do not retry the same call.")
_policy_for = G.teachers.policy_for


def policy_for(name, tag="gen", **kw):
    base = _policy_for(name, tag=tag, **kw)

    def pol(messages, tool_ids):
        return base([dict(messages[0], content=messages[0]["content"] + ADD)] + messages[1:], tool_ids)
    return pol


G.teachers.policy_for = policy_for
if __name__ == "__main__":
    G.main()
