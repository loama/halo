#!/bin/bash
# General check + fresh sets + efficiency on an HF Job (same image as hf_job.sh). Usage:
#   hf jobs run --flavor rtx-pro-6000 --timeout 2h -s HF_TOKEN -v <this folder>:/code:ro -v hf://buckets/<user>/<bucket>:/outputs \
#     public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.1 bash /code/general_job.sh <tag> --adapter <dir> [extra args]
TAG=${1:-general}; shift || true
T0=$(date +%s)
rm -rf /tmp/dpt && cp -r /code /tmp/dpt && cd /tmp/dpt
export HF_HOME=/tmp/hf
# --no-deps: leave the image's torch/transformers/vllm alone; then only the small packages lm_eval's IFEval checkers import
python3 -m pip install -q --no-deps lm_eval 2>&1 | tail -1
python3 -m pip install -q langdetect immutabledict nltk sqlitedict word2number jinja2 sacrebleu jsonlines pytablewriter evaluate pyarrow nodejs-wheel-binaries 2>&1 | tail -2
python3 -c "import nltk; [nltk.download(x, quiet=True) for x in ('punkt','punkt_tab')]" 2>&1 | tail -1
python3 -m duo_phone_tools.general --model Qwen/Qwen3.5-4B --out /tmp/out "$@" 2>&1 | tail -n 300
RC=${PIPESTATUS[0]}
echo "general exit $RC after $(( $(date +%s) - T0 )) s"
mkdir -p /outputs/duo-phone-tools-eval/$TAG && cp -r /tmp/out/. /outputs/duo-phone-tools-eval/$TAG/ && echo "copied to /outputs/duo-phone-tools-eval/$TAG"
echo "total wall $(( $(date +%s) - T0 )) s"
