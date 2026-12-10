#!/bin/bash
# One OOD3 reviewer session (a new Claude Code session, not the writer's) in the sandbox: run_reviewer.sh <batch name>
cd "$OOD3_SANDBOX" || exit 1
NAME=$1
nice -n 10 python3 ood/review_dump.py "ood/v3/batches/$NAME.py" || exit 1
PROMPT="Read ood/v3/REVIEWER.md fully and follow it exactly. Your items: ood/v3/reviews/$NAME.items.json. Write ood/v3/reviews/$NAME.verdicts.json."
env -u POOL_AGENT -u POOL_PARENT -u POOL_PROJECT -u ANTHROPIC_API_KEY nice -n 10 claude -p "$PROMPT" --model claude-opus-5-5 --dangerously-skip-permissions \
  --output-format json > "ood/v3/logs/review-$NAME.json" 2> "ood/v3/logs/review-$NAME.err"
echo "reviewer $NAME exit $?"
