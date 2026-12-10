"""Rescore saved transcripts with the pinned evaluator and count passes per seed."""

import argparse
import json
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "duo_phone_tools"))

from scorer import score  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("items", type=Path)
    parser.add_argument("directories", type=Path, nargs="+")
    args = parser.parse_args()
    items = [json.loads(line) for line in args.items.read_text().splitlines()]
    by_id = {item["id"]: item for item in items}
    if len(by_id) != len(items):
        raise ValueError(f"{args.items}: duplicate item IDs")
    result = {}
    for directory in args.directories:
        passes = []
        for seed in range(1, 4):
            path = directory / f"seed{seed}" / "transcripts.jsonl"
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            if len(rows) != len(by_id) or {row["id"] for row in rows} != by_id.keys():
                raise ValueError(f"{path}: incomplete or duplicate item IDs")
            passed = 0
            for row in rows:
                item = by_id[row["id"]]
                if row["cat"] != item["cat"] or row.get("error"):
                    raise ValueError(f"{path}: wrong category or evaluation error for {row['id']}")
                calculated = score(item, row["transcript"])
                if calculated != row["score"]:
                    raise ValueError(f"{path}: saved score differs for {row['id']}")
                passed += calculated["pass"]
            passes.append(passed)
        result[str(directory)] = {
            "items": len(items),
            "passes_by_seed": passes,
            "mean_pct": round(100 * mean(passes) / len(items), 1),
        }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
