"""Check complete OOD3 seed outputs and bootstrap the paired item differences."""

import argparse
import json
import random
from pathlib import Path
from statistics import mean


def read_scores(directory, items):
    expected_seeds = {f"seed{seed}" for seed in range(1, 4)}
    actual_seeds = {path.name for path in directory.glob("seed*") if path.is_dir()}
    if actual_seeds != expected_seeds:
        raise ValueError(f"{directory}: expected three seeds, got {sorted(actual_seeds)}")
    scores = {}
    for seed in sorted(expected_seeds):
        path = directory / seed / "transcripts.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        by_id = {row["id"]: row for row in rows}
        if len(rows) != len(items) or by_id.keys() != items.keys():
            raise ValueError(f"{path}: incomplete or duplicate item IDs")
        for item, row in by_id.items():
            if row["cat"] != items[item] or row.get("error"):
                raise ValueError(f"{path}: wrong category or evaluation error for {item}")
            passed = row["score"]["pass"]
            if type(passed) is not bool:
                raise ValueError(f"{path}: non-boolean pass for {item}")
            scores.setdefault(item, []).append(passed)
    return {item: mean(passes) for item, passes in scores.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("items", type=Path)
    parser.add_argument("run3", type=Path)
    parser.add_argument("run4", type=Path)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.items.read_text().splitlines()]
    items = {row["id"]: row["cat"] for row in rows}
    if len(rows) != 150 or len(items) != 150:
        raise ValueError("expected 150 unique OOD3 items")
    run3 = read_scores(args.run3, items)
    run4 = read_scores(args.run4, items)
    differences = [run4[item] - run3[item] for item in items]
    rng = random.Random(20261210)
    samples = sorted(100 * mean(rng.choices(differences, k=len(items))) for _ in range(50000))
    print(json.dumps({
        "items": len(items),
        "seeds_per_run": 3,
        "run3_pct": round(100 * mean(run3.values()), 1),
        "run4_pct": round(100 * mean(run4.values()), 1),
        "delta_pp": round(100 * mean(differences), 1),
        "ci95_pp": [round(samples[1249], 1), round(samples[48749], 1)],
        "wins": sum(delta > 0 for delta in differences),
        "losses": sum(delta < 0 for delta in differences),
        "ties": sum(delta == 0 for delta in differences),
        "bootstrap_resamples": len(samples),
        "bootstrap_seed": 20261210,
    }, indent=2))


if __name__ == "__main__":
    main()
