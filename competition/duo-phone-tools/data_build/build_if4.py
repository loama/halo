"""Run 4 instruction-following rows: HuggingFaceTB/smoltalk, config smol-constraints (Apache 2.0, answers by open-weight Qwen2.5-72B-Instruct),
same filter and rendering as the 400 rows of run 2 (single turn, English, 40-900 char prompt, 20-1800 char answer, no Claude/Anthropic mention, no eval overlap,
system prompt + 8 offered tools of which 3 random, plain text answer), minus every prompt already in train-run3 (exact on the folded prompt).

    python build_if4.py PARQUET build/halo_rows_if4.jsonl --n 400 --seed 19
"""
import argparse, json, os, random
import pandas as pd
import fmt
from build_eval import offered_tools
from fmt import fold
from overlap import Checker
from tools_ios import tools, schemas
from to_halo import to_row_message

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("parquet"); ap.add_argument("out")
ap.add_argument("--n", type=int, default=400); ap.add_argument("--seed", type=int, default=19)
ap.add_argument("--train", default=os.path.join(HERE, "build/train-run3.jsonl"))
a = ap.parse_args()
used = set()
for l in open(a.train):
    for m in json.loads(l)["messages"]:
        if m["role"] == "user":
            used.add(fold(m["content"]))
df = pd.read_parquet(a.parquet)
ck = Checker()
cand = []
for i, r in df.iterrows():
    msgs = list(r["messages"])
    if len(msgs) != 2 or msgs[0]["role"] != "user" or msgs[1]["role"] != "assistant":
        continue
    u, ans = msgs[0]["content"].strip(), msgs[1]["content"].strip()
    if not (40 <= len(u) <= 900 and 20 <= len(ans) <= 1800):
        continue
    if any(w in (u + ans).lower() for w in ("claude", "anthropic")):
        continue
    if not (u.isascii() or sum(c.isascii() for c in u) / len(u) > 0.97):
        continue
    if fold(u) in used:
        continue
    cand.append((i, u, ans))
print(len(df), "rows,", len(cand), "candidates not in train-run3")
random.Random(a.seed).shuffle(cand)
T = sorted(tools())
rows, seen = [], set()
for i, u, ans in cand:
    if len(rows) >= a.n:
        break
    f = fold(u)
    if f in seen or ck.check(u):
        continue
    seen.add(f)
    rng = random.Random(f"if4-{i}")
    sid = f"if4-{len(rows):04d}"
    ts = offered_tools(sid, rng.sample(T, 3))
    msgs = [{"role": "system", "content": fmt.SYSTEM}, {"role": "user", "content": u}, {"role": "assistant", "content": ans}]
    rows.append({"id": sid, "messages": [to_row_message(m) for m in msgs], "tools": json.dumps(schemas(ts), ensure_ascii=False), "task": "if",
                 "step": "text", "lang": "en", "teacher": "Qwen2.5-72B-Instruct (HuggingFaceTB/smoltalk smol-constraints)", "writer": "HuggingFaceTB"})
with open(a.out, "w") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(rows), "rows ->", a.out)
