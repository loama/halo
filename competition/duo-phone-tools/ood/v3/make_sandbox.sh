#!/bin/bash
# Writer/reviewer sandbox for OOD3: a copy of duo-phone-tools without OOD1's or OOD2's items (data/ood-v1.jsonl,
# data/ood-v2.jsonl, ood/batches, ood/reviews, ood/freeze.json, ood/README.md, all of ood/v2/, results/) and without
# OOD3's own built file. Usage: make_sandbox.sh <dir>; then export OOD3_SANDBOX=<dir>/duo-phone-tools
set -e
SRC="$(cd "$(dirname "$0")/../.." && pwd)"
mkdir -p "$1"
rsync -a --delete --exclude data/ood-v1.jsonl --exclude data/ood-v2.jsonl --exclude data/ood-v3.jsonl \
  --exclude /ood/batches --exclude /ood/reviews --exclude /ood/freeze.json --exclude /ood/README.md --exclude /ood/logs \
  --exclude /ood/v2 --exclude /results --exclude /ood/v3/batches --exclude /ood/v3/reviews --exclude /ood/v3/logs \
  --exclude /ood/v3/freeze.json --exclude __pycache__ "$SRC/" "$1/duo-phone-tools/"
mkdir -p "$1/duo-phone-tools/ood/v3/batches" "$1/duo-phone-tools/ood/v3/reviews" "$1/duo-phone-tools/ood/v3/logs"
echo "sandbox: $1/duo-phone-tools"
