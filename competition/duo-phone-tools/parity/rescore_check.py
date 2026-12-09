"""Rescore the saved transcripts of the published runs with the Linux scorer and compare with what was published.

    python parity/rescore_check.py > parity/rescore_check.txt

data/saved-runs/<run>/ holds each run's transcripts.jsonl (what the model did) and summary.json (the published
scores, from results/REPORT.md's source). The scorer is deterministic and does not run any tool, so this checks the
copied scorer, eval items and tool schemas (tools.json) reproduce the published numbers; rescore.py does the same
in place. Exit code 1 on any difference.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RUNS = os.path.join(ROOT, "data", "saved-runs")
KEYS = ["overall", "n", "by_cat", "tool_choice", "schema_valid", "args_ok", "no_tool_recall", "no_tool_precision", "confirm_rate", "grounded"]
bad = 0
for run in sorted(os.listdir(RUNS)):
    tmp = tempfile.mkdtemp(prefix="duo-rescore-")
    work = os.path.join(tmp, run)
    shutil.copytree(os.path.join(RUNS, run), work)
    old_rows = [json.loads(l) for l in open(os.path.join(work, "transcripts.jsonl"))]
    old = json.load(open(os.path.join(work, "summary.json")))
    subprocess.run([sys.executable, os.path.join(ROOT, "duo_phone_tools", "rescore.py"), work], check=True, capture_output=True)
    new_rows = [json.loads(l) for l in open(os.path.join(work, "transcripts.jsonl"))]
    new = json.load(open(os.path.join(work, "summary.json")))
    same_sum = all(old[k] == new[k] for k in KEYS)
    diff_items = [o["id"] for o, n in zip(old_rows, new_rows) if o["score"] != n["score"]]
    print(f"{run}: published overall {old['overall']} -> rescored {new['overall']}; summary fields equal: {same_sum}; items whose score differs: {len(diff_items)}/{len(old_rows)}")
    print(f"   by_cat published {old['by_cat']}")
    print(f"   by_cat rescored  {new['by_cat']}")
    if not same_sum or diff_items:
        bad += 1
        print("   DIFF", [(k, old[k], new[k]) for k in KEYS if old[k] != new[k]], diff_items[:10])
    shutil.rmtree(tmp)
print("ALL REPRODUCE EXACTLY" if not bad else f"{bad} run(s) differ")
sys.exit(1 if bad else 0)
