#!/bin/bash
# One command that scores base google/gemma-4-E4B-it and the Duo Mac Tools adapter, 3 seeds, on the public Halo vLLM image.
#   bash competition/duo-mac-tools/reproduce.sh [out_dir]
# Scores: the 240 held-out cases, the 76-case check slice and 100 fresh template cases (gen_fresh.py, seed 101).
# Needs one GPU (RTX 6000 PRO measured), about 6 minutes, no tokens once the adapter repo is public.
# DMT_ADAPTER overrides the adapter (a Hub id or a local dir); DMT_FRESH_SEED overrides the fresh seed.
set -e
cd "$(dirname "$0")"
export HF_HOME="${HF_HOME:-/tmp/hf}"
exec python3 -m duo_mac_tools.eval \
  --model google/gemma-4-E4B-it \
  --adapter "${DMT_ADAPTER:-eduardolopezamaya/duo-mac-tools-gemma-4-e4b-lora}" \
  --seeds 3 --fresh-seed "${DMT_FRESH_SEED:-101}" \
  --out "${1:-/tmp/dmt-out}"
