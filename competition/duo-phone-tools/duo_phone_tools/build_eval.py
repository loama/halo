"""eval_items.ITEMS -> eval/tool_eval.jsonl (the held-out tool eval). Runs every gold call on the mock phone: the
histories get real results, single-call items get their key facts from the gold result, and a gold call that fails
when it shouldn't stops the build.

    python build_eval.py [--show]
"""
import json
import os
import random
import re
import sys

from eval_items import ITEMS
from mock_exec import run_tool
from tools_ios import tools

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "data", "tool_eval.jsonl")
N_TOOLS = 8
PLACES = ["Farmacia Puerta del Sol", "Café Comercial", "Puerta del Sol", "Madrid Atocha", "Parking Plaza Mayor",
          "Iberdrola", "Carlos Ruiz", "Laura Martín", "Bea Ruiz", "Office Printer", "Living Room", "Adolfo Suárez"]


def offered_tools(item_id, wanted):
    T = tools()
    rng = random.Random(item_id)
    out = [w for w in dict.fromkeys(wanted) if w in T]
    cats = {T[w]["category"] for w in out}
    same = sorted(t for t in T if T[t]["category"] in cats and t not in out)
    rng.shuffle(same)
    rest = sorted(t for t in T if t not in out and t not in same)
    rng.shuffle(rest)
    for t in same[:3] + rest:
        if len(out) >= N_TOOLS:
            break
        out.append(t)
    rng.shuffle(out)
    return out


def result_numbers(text, user=""):
    """Numbers a result adds (not already in the request), whole tokens only, with both decimal marks and with
    thousands separators: a grounded answer uses at least one of them. Links, dates and coordinates don't count."""
    def toks(t):
        t = re.sub(r"https?://\S+", " ", t)
        t = re.sub(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2})?", " ", t)
        return re.findall(r"(?<![\w.,])(\d+(?:[.,:]\d+)*)", t)
    have = set(toks(user))
    out = []
    for n in toks(text):
        if len(re.sub(r"\D", "", n)) < 2 or n in have or n == "2026":
            continue
        for v in (n, n.replace(".", ","), n.replace(",", "."), re.sub(r"[.,]0+$", "", n)):
            if v not in out:
                out.append(v)
    for n in list(out):
        if n.isdigit() and len(n) >= 4:
            out += [f"{int(n):,}", f"{int(n):,}".replace(",", ".")]
    return out


def fold_(s):
    from fmt import fold
    return fold(s)


def auto_facts(text, user=""):
    facts = []
    for p in PLACES:
        if p in text and fold_(p.split()[-1]) not in fold_(user):
            facts.append([p, p.split()[-1]])
            break
    nums = result_numbers(text, user)
    if nums:
        facts.append(nums)
    return facts


def build_row(it, iid):
    """One I(...) spec -> (eval row, [problems]). Runs the gold calls on the mock phone: histories get real results,
    single-call items get their key facts from the gold result, and a gold call that fails when it shouldn't is a
    problem (the hand-written build stops on it, gen_fresh drops the item)."""
    bad = []
    wanted = [t for s in it["steps"] for t in s["tool"]] + [t for a in (it["alts"] or []) for s in a for t in s["tool"]]
    wanted += [f if isinstance(f, str) else f["tool"] for f in (it["forbid"] or [])] + it["offer"]
    hist_wanted = [h[1] for h in it["history"] if h[0] == "call"]
    tl = offered_tools(iid, wanted + hist_wanted)
    lang, fx = it["lang"], it["fixtures"]
    history = []
    for h in it["history"]:
        if h[0] in ("user", "assistant"):
            history.append({"role": h[0], "content": h[1]})
        else:
            res = run_tool(h[1], h[2], lang, fx)
            if not res["ok"]:
                bad.append(f"{iid}: history call {h[1]} failed: {res['text']}")
            history.append({"role": "assistant", "content": "", "tool_calls": [{"name": h[1], "arguments": h[2]}]})
            history.append({"role": "tool", "name": h[1], "content": res["text"]})
    gold = []
    for s in it["steps"]:
        res = run_tool(s["tool"][0], s["gold"], lang, fx)
        gold.append({"tool": s["tool"][0], "args": s["gold"], "ok": res["ok"], "text": res["text"]})
        if not res["ok"] and not it["failure"]:
            bad.append(f"{iid}: gold {s['tool'][0]}({s['gold']}) failed: {res['text']}")
    facts = it["facts"]
    if facts is None:
        facts = auto_facts(gold[-1]["text"], it["user"]) if (it["auto_facts"] and it["kind"] == "call" and len(gold) == 1) else []
    exp = {"kind": it["kind"], "facts": facts, "failure": it["failure"]}
    if it["kind"] == "call":
        exp["steps"] = [{"tool": s["tool"], "args": s["args"]} for s in it["steps"]]
        if it["alts"]:
            exp["alts"] = [[{"tool": s["tool"], "args": s["args"]} for s in a] for a in it["alts"]]
        if it["unordered"]:
            exp["unordered"] = True
        if it.get("either"):
            exp["either"] = True
    if it["forbid"] is not None:
        exp["forbid"] = it["forbid"]
    row = {"id": iid, "cat": it["cat"], "lang": lang, "tools": tl, "history": history, "user": it["user"],
           "fixtures": fx, "expect": exp, "gold": gold}
    return row, bad


def main():
    show = "--show" in sys.argv
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    counters, rows, bad = {}, [], []
    for it in ITEMS:
        counters[it["cat"]] = counters.get(it["cat"], 0) + 1
        iid = f"{it['cat']}-{counters[it['cat']]:03d}"
        row, problems = build_row(it, iid)
        bad += problems
        rows.append(row)
        if show:
            print(f"{iid} [{row['lang']}] {it['user'][:70]}\n   tools={row['tools']}\n   facts={row['expect']['facts']}")
            for g in row["gold"]:
                print(f"   gold {g['tool']} ok={g['ok']}: {g['text'][:200]}")
    with open(OUT, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(rows)} items -> {OUT}")
    for b in bad:
        print("PROBLEM", b)


if __name__ == "__main__":
    main()
