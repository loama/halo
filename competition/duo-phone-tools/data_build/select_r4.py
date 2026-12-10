"""Pick the run 4 tool rows from build/halo_rows_r4_all.jsonl: whole conversations (all rows of a scenario), by md5 order of the scenario id,
until each task's row quota is met; single is mostly English (the OOD2 gap was single_en). Then train-run4 = train-run3 + selection + 400 IF rows.

    python select_r4.py
"""
import hashlib, json, os, collections
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")
QUOTA = {"multi": {"en": 80, "es": 80}, "no_tool": {"en": 70, "es": 50}, "single": {"en": 56, "es": 14}, "error": {"en": 40, "es": 40}}
rows = [json.loads(l) for l in open(f"{B}/halo_rows_r4_all.jsonl")]
conv = collections.defaultdict(list)
for r in rows:
    conv[r["id"].rsplit("-", 1)[0]].append(r)
sel, got = [], collections.Counter()
for sid in sorted(conv, key=lambda s: hashlib.md5(s.encode()).hexdigest()):
    rs = conv[sid]
    t, lang = rs[0]["task"], rs[0]["lang"]
    if got[(t, lang)] + len(rs) > QUOTA[t][lang] + 1:  # allow one row over
        continue
    got[(t, lang)] += len(rs)
    sel += rs
with open(f"{B}/halo_rows_r4_sel.jsonl", "w") as f:
    for r in sel:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(sel), "rows", dict(got))
train = [l for l in open(f"{B}/train-run3.jsonl")]
iff = [l for l in open(f"{B}/halo_rows_if4.jsonl")]
with open(f"{B}/train-run4.jsonl", "w") as f:
    f.writelines(train)
    for r in sel:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
    f.writelines(iff)
print("train-run4", len(train), "+", len(sel), "+", len(iff), "=", len(train) + len(sel) + len(iff))
c = collections.Counter(r["teacher"] for r in sel); print(c, collections.Counter(r["step"] for r in sel))
