#!/bin/bash
# One reviewer session (Claude Code, claude.ai login) on one batch: run_reviewer.sh <batch name>
cd "$(dirname "$0")/.."
NAME=$1
python3 ood/review_dump.py "ood/batches/$NAME.py" || exit 1
PROMPT="Read ood/REVIEWER.md fully and follow it exactly. Your items: ood/reviews/$NAME.items.json. Write ood/reviews/$NAME.verdicts.json."
env -u POOL_AGENT -u POOL_PARENT -u POOL_PROJECT claude -p "$PROMPT" --model claude-opus-5-5 --dangerously-skip-permissions \
  --output-format json > "ood/logs/review-$NAME.json" 2> "ood/logs/review-$NAME.err"
echo "reviewer $NAME exit $?"
