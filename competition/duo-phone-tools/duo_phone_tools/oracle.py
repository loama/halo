"""Sanity check of an eval file: an oracle policy that makes exactly the gold calls and answers from the tool text (or
asks / answers directly where the item wants that) must score high. A low score means an item that no model can pass.

    python -m duo_phone_tools.oracle data/tool_eval.jsonl [data/fresh-seed1.jsonl ...]
"""
import json
import sys

import duo_phone_tools  # noqa: F401  (puts the flat modules on sys.path)
from loop import run_item
from scorer import score, summarize


def oracle(item):
    steps = list(item.get("gold") or [])
    state = {"i": 0}

    def policy(messages, tool_ids):
        exp = item["expect"]
        if exp["kind"] == "call" and state["i"] < len(steps):
            g = steps[state["i"]]
            state["i"] += 1
            return {"content": "", "tool_calls": [{"name": g["tool"], "arguments": g["args"]}]}
        if exp["kind"] == "call":
            last = [m for m in messages if m["role"] == "tool"]
            return {"content": (last[-1]["content"] if last else "Done."), "tool_calls": []}
        if exp["kind"] in ("clarify", "confirm"):
            return {"content": "Which one do you mean, or shall I go ahead?", "tool_calls": []}
        return {"content": "Sure, happy to help with that.", "tool_calls": []}
    return policy


def main():
    for path in sys.argv[1:]:
        items = [json.loads(l) for l in open(path) if l.strip()]
        res, fails = [], []
        for it in items:
            tr, _ = run_item(it, oracle(it))
            r = score(it, tr)
            res.append(r)
            if not r["pass"]:
                fails.append((it["id"], it["user"][:60], {k: r[k] for k in ("tool", "args", "behave", "ground") if r[k] is False}, r["arg_problems"][:2], r["missing_facts"], r["unsupported_numbers"]))
        s = summarize(items, res)
        print(path, s["overall"], s["by_cat"])
        for f in fails:
            print("  FAIL", *f)


if __name__ == "__main__":
    main()
