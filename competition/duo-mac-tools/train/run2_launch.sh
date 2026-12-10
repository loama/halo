#!/bin/zsh
# Train run2a (lr 1e-4) and run2b (lr 5e-5) on HF Jobs: train-if1000.jsonl (3,388 tool rows + 1,000 smoltalk rows).
export HF_TOKEN=$(security find-generic-password -s claude-env.HF_TOKEN -w); H=~/.local/bin/hf
cd "$(dirname "$0")"
for R in run2a run2b; do
$H jobs run --detach --name duo-mac-tools-sft-$R --flavor rtx-pro-6000 --timeout 2h --secrets HF_TOKEN \
  -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -e HF_HOME=/outputs/hf -e HALO_IN_CONTAINER=1 \
  -v .:/configs:ro -v hf://datasets/eduardolopezamaya/duo-mac-tools-sft:/data:ro -v hf://buckets/eduardolopezamaya/halo-runs:/outputs \
  public.ecr.aws/whitecircle/halo:blackwell-1.3.0 -- halo launch sft /configs/sft-$R.yaml
done
