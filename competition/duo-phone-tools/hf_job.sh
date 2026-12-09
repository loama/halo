#!/bin/bash
# Runs inside the Halo vLLM image on an HF Job (code mounted at /code, bucket at /outputs). See README, "Run it on HF Jobs".
#   hf jobs run --flavor rtx-pro-6000 --timeout 1h -s HF_TOKEN -v <this folder>:/code:ro -v hf://buckets/<user>/<bucket>:/outputs \
#       public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.1 bash /code/hf_job.sh <tag> [extra eval args]
TAG=${1:-run}; shift || true
# DPT_FRESH (env) replaces the default "--fresh-seed 1"; -e DPT_FRESH= scores only the --items files.
T0=$(date +%s)
echo "start $(date -u +%FT%TZ)"; python3 --version; vllm --version 2>&1 | tail -1; command -v node || echo "no node (the eval installs the wheel)"
rm -rf /tmp/dpt && cp -r /code /tmp/dpt && cd /tmp/dpt
export HF_HOME=/tmp/hf
python3 -m duo_phone_tools.eval --model Qwen/Qwen3.5-4B --seeds 3 ${DPT_FRESH---fresh-seed 1} --out /tmp/out "$@" 2>&1 | tail -n 400
RC=${PIPESTATUS[0]}
echo "eval exit $RC after $(( $(date +%s) - T0 )) s"
mkdir -p /outputs/duo-phone-tools-eval/$TAG && cp -r /tmp/out/. /outputs/duo-phone-tools-eval/$TAG/ && echo "copied to /outputs/duo-phone-tools-eval/$TAG"
echo "total wall $(( $(date +%s) - T0 )) s"
