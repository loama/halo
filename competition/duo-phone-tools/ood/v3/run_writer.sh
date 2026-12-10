#!/bin/bash
# One OOD3 writer session (a new Claude Code session, claude.ai login, no API key) in the writer sandbox: run_writer.sh <batch name> "<task>"
# The sandbox ($OOD3_SANDBOX, a copy of duo-phone-tools without OOD1's or OOD2's items) is made by make_sandbox.sh.
# CLAUDE_CONFIG_DIR is kept when set (the launching worker's login); niced.
cd "$OOD3_SANDBOX" || exit 1
NAME=$1; TASK=$2
PROMPT="Read ood/v3/WRITER.md fully and follow it exactly. Your batch file is ood/v3/batches/$NAME.py (create it). Set WRITER = \"claude-opus-5-5\" and DATE = \"$(date +%F)\". Your task: $TASK Iterate with ood/check_batch.py until every item is OK."
env -u POOL_AGENT -u POOL_PARENT -u POOL_PROJECT -u ANTHROPIC_API_KEY nice -n 10 claude -p "$PROMPT" --model claude-opus-5-5 --dangerously-skip-permissions \
  --output-format json > "ood/v3/logs/$NAME.json" 2> "ood/v3/logs/$NAME.err"
echo "writer $NAME exit $?"
