"""Re-score existing trace records with the run 4 style checks: a record that now fails has its turn marked failed (so retries pick it up)."""
import json, sys
from r4filters import style_problems
path, multi = sys.argv[1], len(sys.argv) > 2
recs = [json.loads(l) for l in open(path)]
n = 0
for r in recs:
    for t in r["turns"]:
        if not t["score"]["pass"]:
            continue
        cat = "multi_step" if r["kind"] == "multi" else r["kind"]
        if t["item"]["expect"]["kind"] == "confirm":
            continue
        sp = style_problems(cat, t["transcript"])
        if sp:
            t["score"]["pass"] = False
            t["score"]["extra"] = (t["score"].get("extra") or []) + sp
            n += 1
open(path, "w").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))
print(path, "refiltered, newly failed turns:", n)
