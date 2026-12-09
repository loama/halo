#!/bin/bash
# One OOD2 reviewer session (a new Claude Code session, claude.ai login) in the sandbox: run_reviewer.sh <batch name>
cd "$OOD2_SANDBOX" || exit 1
NAME=$1
python3 ood/review_dump.py "ood/v2/batches/$NAME.py" || exit 1
PROMPT="Read ood/v2/REVIEWER.md fully and follow it exactly. Your items: ood/v2/reviews/$NAME.items.json. Write ood/v2/reviews/$NAME.verdicts.json."
env -u POOL_AGENT -u POOL_PARENT -u POOL_PROJECT -u CLAUDE_CONFIG_DIR -u ANTHROPIC_API_KEY claude -p "$PROMPT" --model claude-opus-5-5 --dangerously-skip-permissions \
  --output-format json > "ood/v2/logs/review-$NAME.json" 2> "ood/v2/logs/review-$NAME.err"
echo "reviewer $NAME exit $?"
