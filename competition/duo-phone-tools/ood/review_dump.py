"""Dump a batch's built items for the reviewer: <set dir>/reviews/<batch>.items.json (ood/ or ood/v2/) (key: <batch>#<index>).

    python3 ood/review_dump.py ood/batches/<file>.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ood_lib as L  # noqa: E402


def main(path):
    name = os.path.basename(path)[:-3]
    out = {}
    for k, (spec, meta) in enumerate(L.load_batch(path)):
        row, bad = L.build(spec, f"{name}#{k + 1}")
        out[row["id"]] = {"cat": row["cat"], "lang": row["lang"], "variant": meta["variant"], "history": row["history"],
                          "user": row["user"], "fixtures": row["fixtures"], "offered_tools": row["tools"],
                          "expect": row["expect"], "gold_results": row["gold"], "build_problems": bad}
    rdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(path))), "reviews")
    os.makedirs(rdir, exist_ok=True)
    p = os.path.join(rdir, f"{name}.items.json")
    json.dump(out, open(p, "w"), ensure_ascii=False, indent=1)
    print(f"{len(out)} items -> {p}")


if __name__ == "__main__":
    main(sys.argv[1])
