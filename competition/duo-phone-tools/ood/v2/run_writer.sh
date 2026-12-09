#!/bin/bash
# One OOD2 writer session (a new Claude Code session, claude.ai login: default config dir ~/.claude, no API key) in the writer sandbox: run_writer.sh <batch name> "<task>"
# The sandbox ($OOD2_SANDBOX, a copy of duo-phone-tools without OOD1's items) is made by make_sandbox.sh.
cd "$OOD2_SANDBOX" || exit 1
NAME=$1; TASK=$2
PROMPT="Read ood/v2/WRITER.md fully and follow it exactly. Your batch file is ood/v2/batches/$NAME.py (create it). Set WRITER = \"claude-opus-5-5\" and DATE = \"$(date +%F)\". Your task: $TASK Iterate with ood/check_batch.py until every item is OK."
env -u POOL_AGENT -u POOL_PARENT -u POOL_PROJECT -u CLAUDE_CONFIG_DIR -u ANTHROPIC_API_KEY claude -p "$PROMPT" --model claude-opus-5-5 --dangerously-skip-permissions \
  --output-format json > "ood/v2/logs/$NAME.json" 2> "ood/v2/logs/$NAME.err"
echo "writer $NAME exit $?"
