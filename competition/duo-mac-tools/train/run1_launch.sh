#!/bin/zsh
# Train run1 on HF Jobs: Halo SFT (train/sft-e4b-lora.yaml) on eduardolopezamaya/duo-mac-tools-sft train.jsonl, one RTX PRO 6000.
export HF_TOKEN=$(security find-generic-password -s claude-env.HF_TOKEN -w); H=~/.local/bin/hf
cd "$(dirname "$0")"
$H jobs run --detach --name duo-mac-tools-sft-run1 --flavor rtx-pro-6000 --timeout 2h --secrets HF_TOKEN \
  -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -e HF_HOME=/outputs/hf -e HALO_IN_CONTAINER=1 \
  -v .:/configs:ro -v hf://datasets/eduardolopezamaya/duo-mac-tools-sft:/data:ro -v hf://buckets/eduardolopezamaya/halo-runs:/outputs \
  public.ecr.aws/whitecircle/halo:blackwell-1.3.0 -- halo launch sft /configs/sft-e4b-lora.yaml
