#!/bin/bash
# Writer/reviewer sandbox for OOD2: a copy of duo-phone-tools without OOD1's items (data/ood-v1.jsonl, ood/batches,
# ood/reviews, ood/freeze.json, results/). Usage: make_sandbox.sh <dir>; then export OOD2_SANDBOX=<dir>/duo-phone-tools
set -e
SRC="$(cd "$(dirname "$0")/../.." && pwd)"
mkdir -p "$1"
rsync -a --delete --exclude data/ood-v1.jsonl --exclude data/ood-v2.jsonl --exclude /ood/batches --exclude /ood/reviews \
  --exclude /ood/freeze.json --exclude /ood/README.md --exclude /ood/logs --exclude /results --exclude /ood/v2/batches \
  --exclude /ood/v2/reviews --exclude /ood/v2/logs --exclude __pycache__ "$SRC/" "$1/duo-phone-tools/"
mkdir -p "$1/duo-phone-tools/ood/v2/batches" "$1/duo-phone-tools/ood/v2/reviews" "$1/duo-phone-tools/ood/v2/logs"
echo "sandbox: $1/duo-phone-tools"
