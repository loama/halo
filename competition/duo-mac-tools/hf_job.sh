#!/bin/bash
# Scores base (and adapter) on an HF Job, inside the Halo vLLM image (code mounted at /code, bucket at /outputs).
#   hf jobs run --flavor rtx-pro-6000 --timeout 1h -s HF_TOKEN -v <this folder>:/code:ro -v hf://buckets/<user>/<bucket>:/outputs \
#       public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0 bash /code/hf_job.sh <tag> [eval args, for example --adapter /outputs/...]
TAG=${1:-run}; shift || true
T0=$(date +%s)
echo "start $(date -u +%FT%TZ)"; python3 --version; vllm --version 2>&1 | tail -1; nvidia-smi --query-gpu=name --format=csv,noheader
rm -rf /tmp/dmt && mkdir -p /tmp/dmt && cp -r /code/duo_mac_tools /code/data /tmp/dmt/ && cd /tmp/dmt
export HF_HOME=/tmp/hf
python3 -m duo_mac_tools.eval --model google/gemma-4-E4B-it --seeds 3 ${DMT_FRESH---fresh-seed 101} --out /tmp/out "$@" 2>&1 | grep -v -E "it/s\]|B/s\]" | tail -n 300
RC=${PIPESTATUS[0]}
echo "eval exit $RC after $(( $(date +%s) - T0 )) s"
[ $RC -ne 0 ] && tail -60 /tmp/out/vllm.log
mkdir -p /outputs/duo-mac-tools-eval/$TAG && cp -r /tmp/out/. /outputs/duo-mac-tools-eval/$TAG/ && echo "copied to /outputs/duo-mac-tools-eval/$TAG"
echo "total wall $(( $(date +%s) - T0 )) s"
