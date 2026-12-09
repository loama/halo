"""Re-score saved transcripts with the current eval file and scorer (the scorer is deterministic, so this is free).

    python rescore.py <run dir> [...]      # rewrites summary.json (keeps speed/cost fields) and per-item scores
"""
import json
import os
import sys

from scorer import score, summarize

HERE = os.path.dirname(os.path.abspath(__file__))
ITEMS = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(os.path.dirname(HERE), "data", "tool_eval.jsonl"))}

for run in sys.argv[1:]:
    rows = [json.loads(l) for l in open(os.path.join(run, "transcripts.jsonl"))]
    its, res = [], []
    for r in rows:
        r["score"] = score(ITEMS[r["id"]], r["transcript"])
        its.append(ITEMS[r["id"]]); res.append(r["score"])
    with open(os.path.join(run, "transcripts.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    p = os.path.join(run, "summary.json")
    old = json.load(open(p)) if os.path.exists(p) else {}
    new = summarize(its, res)
    if any("usage" in r for r in rows):
        usd = sum(u.get("usd", 0) for r in rows for u in r.get("usage") or [])
        new.update(usd=round(usd, 4), usd_per_item=round(usd / len(rows), 5),
                   tokens_in=sum(u.get("in", 0) for r in rows for u in r.get("usage") or []),
                   tokens_out=sum(u.get("out", 0) for r in rows for u in r.get("usage") or []),
                   errors=sum(1 for r in rows if not r.get("usage")))
    old.update(new)
    json.dump(old, open(p, "w"), indent=1)
    print(os.path.basename(run), old["overall"], old["by_cat"])
