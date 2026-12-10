"""Check a writer's batch file: builds every item on the mock phone (gold check), runs the oracle policy, the overlap2
check and the template-distance check, and prints a line per item plus every problem.

    python3 ood/check_batch.py ood/batches/<file>.py [--show]   (ood/v2/batches/..., ood/v3/batches/... pick that set's corpus)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ood_lib as L  # noqa: E402
from loop import run_item  # noqa: E402
from oracle import oracle  # noqa: E402
from scorer import score  # noqa: E402

CATS = {"single_en", "single_es", "multi_step", "clarify", "no_tool", "risky", "errors"}


def check(path, show=False):
    if os.sep + "v2" + os.sep in os.path.abspath(path):
        L.use_ood1()
    elif os.sep + "v3" + os.sep in os.path.abspath(path):
        L.use_v3()
    items = L.load_batch(path)
    rows, report = [], []
    seen = set()
    for k, (spec, meta) in enumerate(items):
        iid = f"{os.path.basename(path)[:-3]}-{k + 1:03d}"
        probs = []
        if spec["cat"] not in CATS:
            probs.append(f"unknown cat {spec['cat']}")
        if spec["cat"] == "single_en" and spec["lang"] != "en" or spec["cat"] == "single_es" and spec["lang"] != "es":
            probs.append("single_en must be en, single_es must be es")
        key = L.fold(spec["user"])
        if key in seen:
            probs.append("duplicate user text in this batch")
        seen.add(key)
        try:
            row, bad = L.build(spec, iid)
        except Exception as e:  # noqa: BLE001
            report.append((iid, spec["user"], [f"BUILD ERROR {type(e).__name__}: {e}"], None, None))
            continue
        probs += [f"GOLD: {b}" for b in bad]
        tr, _ = run_item(row, oracle(row))
        sc = score(row, tr)
        if not sc["pass"]:
            probs.append("ORACLE FAILS: " + json.dumps({k2: sc[k2] for k2 in ("tool", "args", "behave", "ground", "arg_problems", "missing_facts", "unsupported_numbers") if sc.get(k2) not in (None, True, [])}, ensure_ascii=False))
        for o in L.item_overlaps(row):
            probs.append(f"OVERLAP {o[1]} J={o[2]} r={o[3]} with {o[5]}: {o[4][:90]!r}")
        tc = L.template_check(row)
        if tc["hit"]:
            probs.append(f"TEMPLATE: a gen_fresh family makes this (same signature, masked text ratio {tc['text']})")
        rows.append(row)
        report.append((iid, spec["user"], probs, row, tc))
    n_bad = 0
    for iid, user, probs, row, tc in report:
        flag = "OK " if not probs else "BAD"
        n_bad += bool(probs)
        extra = f" sig={int(tc['sig'])} tpl={tc['text']} any={tc['any_text']}" if tc else ""
        print(f"{flag} {iid} [{row['cat'] if row else '?'}/{row['lang'] if row else '?'}]{extra} {user[:90]!r}")
        for p in probs:
            print("    -", p)
        if show and row:
            print("    tools:", row["tools"])
            print("    expect:", json.dumps(row["expect"], ensure_ascii=False)[:400])
            for g in row["gold"]:
                print(f"    gold {g['tool']}({json.dumps(g['args'], ensure_ascii=False)}) ok={g['ok']}: {g['text'][:300]}")
    print(f"\n{len(report)} items, {n_bad} with problems")
    return n_bad


if __name__ == "__main__":
    sys.exit(1 if check(sys.argv[1], "--show" in sys.argv) else 0)
