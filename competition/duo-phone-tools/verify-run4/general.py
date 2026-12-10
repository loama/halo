"""Recompute the reported general deltas from saved per-item outcomes."""

import argparse
import json
import random
from pathlib import Path


BENCHMARKS = {"IFEval": 200, "MMLU-Pro": 500, "GSM8K": 300, "BFCL": 200}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    result = {}
    for name, count in BENCHMARKS.items():
        path = args.directory / f"general_{name}.json"
        rows = json.loads(path.read_text())
        base, adapter = rows["base"], rows["adapter"]
        base_ids = [row["id"] for row in base]
        adapter_ids = [row["id"] for row in adapter]
        if len(base_ids) != count or base_ids != adapter_ids or len(set(base_ids)) != count:
            raise ValueError(f"{path}: wrong item count or mismatched item IDs")
        if any(type(row["ok"]) is not bool for row in base + adapter):
            raise ValueError(f"{path}: non-boolean benchmark outcome")
        deltas = [int(a["ok"]) - int(b["ok"]) for b, a in zip(base, adapter)]
        rng = random.Random(0)
        samples = sorted(
            100 * sum(deltas[rng.randrange(count)] for _ in range(count)) / count
            for _ in range(10000)
        )
        result[name] = {
            "items": count,
            "base_passes": sum(row["ok"] for row in base),
            "adapter_passes": sum(row["ok"] for row in adapter),
            "delta_pp": round(100 * sum(deltas) / count, 1),
            "ci95_pp": [round(samples[250], 1), round(samples[9750], 1)],
        }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
