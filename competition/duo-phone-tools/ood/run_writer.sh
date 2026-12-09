#!/bin/bash
# Runs one writer session (Claude Code, claude.ai login) on one batch: run_writer.sh <batch name> "<task>"
cd "$(dirname "$0")/.."
NAME=$1; TASK=$2
PROMPT="Read ood/WRITER.md fully and follow it exactly. Your batch file is ood/batches/$NAME.py (create it). Set WRITER = \"claude-opus-5-5\" and DATE = \"$(date +%F)\". Your task: $TASK Iterate with ood/check_batch.py until every item is OK."
env -u POOL_AGENT -u POOL_PARENT -u POOL_PROJECT claude -p "$PROMPT" --model claude-opus-5-5 --dangerously-skip-permissions \
  --output-format json > "ood/logs/$NAME.json" 2> "ood/logs/$NAME.err"
echo "writer $NAME exit $?"
