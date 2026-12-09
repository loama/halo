#!/bin/bash
# HF Job (image public.ecr.aws/whitecircle/halo:blackwell-1.3.0, flavor rtx-pro-6000): render check, then a 10-step Halo SFT smoke.
#   hf jobs run --flavor rtx-pro-6000 --timeout 40m -s HF_TOKEN -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
#     -v <this folder>:/code:ro -v hf://buckets/<user>/halo-runs:/outputs public.ecr.aws/whitecircle/halo:blackwell-1.3.0 bash /code/train/hf_smoke.sh <tag>
TAG=${1:-smoke}
T0=$(date +%s)
export HF_HOME=/tmp/hf
cd /code; python3 -c "import halo,sys; print(\"halo at\", halo.__file__)" 2>&1 | tail -1; which halo; pwd
echo "== render check"; python3 train/check_render.py train/smoke_rows.jsonl --n 5 2>&1 | tail -40
echo "check exit ${PIPESTATUS[0]}"
echo "== sft smoke"
OUT=/outputs/duo-phone-tools-sft/$TAG
mkdir -p $OUT
if command -v halo >/dev/null; then L="halo launch"; else L="uvx whitehalo==1.3.0 launch"; fi
$L sft /code/train/sft-qwen35-4b-lora.yaml -- --output_dir=$OUT --max_steps=10 > /tmp/sft.log 2>&1
echo "sft exit $?"; tail -60 /tmp/sft.log | cut -c1-260
ls -la $OUT $OUT/checkpoint-* 2>&1 | head -30
cat $OUT/log/train_sample.txt 2>/dev/null | head -60 | cut -c1-300
echo "total wall $(( $(date +%s) - T0 )) s"
