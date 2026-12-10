#!/bin/bash
# One command that scores the base model and the Duo Phone Tools adapter, 3 seeds, on the public Halo vLLM image.
#   bash competition/duo-phone-tools/reproduce.sh [out_dir]
# Scores: the 153 hand-written items, 100 fresh items (gen_fresh.py, seed 1) and the 150 OOD v3 items.
# Needs one GPU (RTX 6000 PRO measured), about 10 minutes, run 4 checkpoint 1808, no tokens once the adapter repo is public.
# DPT_ADAPTER overrides the adapter (a Hub id or a local dir); DPT_FRESH_SEED overrides the fresh seed.
set -e
cd "$(dirname "$0")"
export HF_HOME="${HF_HOME:-/tmp/hf}"
exec python3 -m duo_phone_tools.eval \
  --model Qwen/Qwen3.5-4B \
  --adapter "${DPT_ADAPTER:-eduardolopezamaya/duo-phone-tools-qwen3.5-4b-lora}" \
  --seeds 3 --fresh-seed "${DPT_FRESH_SEED:-1}" \
  --items data/tool_eval.jsonl data/ood-v3.jsonl \
  --out "${1:-/tmp/dpt-out}"
