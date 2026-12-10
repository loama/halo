"""Tables and paired deltas for the OOD runs.

    python3 ood/analyze.py --items data/ood-v1.jsonl --run base=<dir> --run run1=<dir> --run run2full=<dir>

<dir> holds seed1..seedN/transcripts.jsonl (eval.py's <out>/<base|adapter>/<suite>/). Per model: overall, per category
and per language, mean (std) over seeds. Paired deltas: per item the pass rate averaged over seeds, the difference
between two models, a 10,000-resample bootstrap over items (95% percentile CI).
"""
import argparse
import collections
import glob
import json
import os
import random
import statistics


def load_run(d):
    seeds = []
    for p in sorted(glob.glob(os.path.join(d, "seed*", "transcripts.jsonl"))):
        seeds.append({r["id"]: bool(r["score"]["pass"]) for r in map(json.loads, open(p))})
    if not seeds:
        raise SystemExit(f"no transcripts in {d}")
    return seeds


def rate(seed, ids):
    return 100 * sum(seed[i] for i in ids) / len(ids)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True)
    ap.add_argument("--run", action="append", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    items = [json.loads(l) for l in open(a.items) if l.strip()]
    runs = {k: load_run(v) for k, v in (x.split("=", 1) for x in a.run)}
    groups = [("overall", [it["id"] for it in items])]
    for c in sorted({it["cat"] for it in items}):
        groups.append((c, [it["id"] for it in items if it["cat"] == c]))
    for lg in ("en", "es"):
        groups.append((f"lang_{lg}", [it["id"] for it in items if it["lang"] == lg]))
    lines = [f"{'group':14s} {'n':>4s} " + " ".join(f"{m:>16s}" for m in runs)]
    table = {}
    for g, ids in groups:
        cells = []
        for m, seeds in runs.items():
            v = [rate(s, ids) for s in seeds]
            mu, sd = statistics.mean(v), (statistics.stdev(v) if len(v) > 1 else 0.0)
            table.setdefault(m, {})[g] = {"mean": round(mu, 1), "std": round(sd, 1), "per_seed": [round(x, 1) for x in v]}
            cells.append(f"{mu:6.1f} ({sd:3.1f})")
        lines.append(f"{g:14s} {len(ids):4d} " + " ".join(f"{c:>16s}" for c in cells))
    per_item = {m: {i: sum(s[i] for s in seeds) / len(seeds) for i in seeds[0]} for m, seeds in runs.items()}
    ids = [it["id"] for it in items]
    rng = random.Random(0)
    deltas = {}
    pairs = [(x, y) for x in runs for y in runs if x != y and (x, y) in {("run2full", "run1"), ("run2full", "base"), ("run1", "base"), ("run3", "run2full")}]
    lines.append("\npaired delta (pp), bootstrap over items, 10000 resamples, 95% CI")
    for x, y in pairs:
        d = [per_item[x][i] - per_item[y][i] for i in ids]
        mu = 100 * sum(d) / len(d)
        bs = sorted(100 * sum(d[rng.randrange(len(d))] for _ in d) / len(d) for _ in range(10000))
        lo, hi = bs[249], bs[9749]
        wins = sum(v > 0 for v in d)
        losses = sum(v < 0 for v in d)
        deltas[f"{x}-{y}"] = {"delta": round(mu, 1), "ci95": [round(lo, 1), round(hi, 1)], "items_better": wins, "items_worse": losses}
        lines.append(f"  {x} vs {y}: {mu:+.1f} pp  [{lo:+.1f}, {hi:+.1f}]  items better {wins}, worse {losses}")
        for g, gids in groups[1:]:
            dg = [per_item[x][i] - per_item[y][i] for i in gids]
            bsg = sorted(100 * sum(dg[rng.randrange(len(dg))] for _ in dg) / len(dg) for _ in range(2000))
            deltas[f"{x}-{y}"][g] = {"delta": round(100 * sum(dg) / len(dg), 1), "ci95": [round(bsg[49], 1), round(bsg[1949], 1)]}
    txt = "\n".join(lines)
    print(txt)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        open(os.path.join(a.out, "ood-report.txt"), "w").write(txt + "\n")
        json.dump({"table": table, "deltas": deltas}, open(os.path.join(a.out, "ood-summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
