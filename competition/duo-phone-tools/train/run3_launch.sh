#!/bin/zsh
# Train run3 (same config as run2full, new dataset), wait, then score run3 and frozen run2full ONCE on OOD2.
# Usage: run3.sh <dataset file in eduardolopezamaya/duo-phone-tools-sft> <rows>
F=$1; N=$2; C=~/tmp/halo-comp
export HF_TOKEN=$(security find-generic-password -s claude-env.HF_TOKEN -w); H=~/.local/bin/hf
W=$(( (71 * N + 2895) / 5791 ))
sed -e "s#^dataset: .*#dataset: /data/$F#" -e "s#^warmup_steps: .*#warmup_steps: $W#" -e "s#run2full\$#run3#" $C/run2full/sft.yaml > $C/run3/sft.yaml
grep -E '^dataset|^warmup|^output_dir' $C/run3/sft.yaml
J=$($H jobs run --detach --name duo-phone-tools-sft-run3 --flavor rtx-pro-6000 --timeout 3h --secrets HF_TOKEN -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -e HF_HOME=/outputs/hf -e HALO_IN_CONTAINER=1 -v $C/run3:/configs:ro -v hf://datasets/eduardolopezamaya/duo-phone-tools-sft:/data:ro -v hf://buckets/eduardolopezamaya/halo-runs:/outputs public.ecr.aws/whitecircle/halo:blackwell-1.3.0 -- halo launch sft /configs/sft.yaml 2>&1 | grep -oE 'id=[0-9a-f]+' | cut -d= -f2)
echo "train run3 job $J $(date -u +%TZ)"
until s=$($H jobs inspect eduardolopezamaya/$J 2>/dev/null | grep -oE "'stage': '[A-Z]+'" | head -1); echo "$s" | grep -qE 'COMPLETED|ERROR|CANCELED'; do sleep 120; done
echo "train run3 $s $(date -u +%TZ)"; echo "$s" | grep -q COMPLETED || exit 1
ck=$($H buckets ls eduardolopezamaya/halo-runs/duo-phone-tools-sft/run3 -R 2>/dev/null | grep -oE 'checkpoint-[0-9]+' | sort -t- -k2 -n | tail -1); echo "ck $ck"
cd "/Volumes/SSD 2TB/duo-training-scratch/w-ood2/competition/duo-phone-tools"
shasum -a 256 data/ood-v2.jsonl | grep -q '^cad433dfaff882d1557370624066e05e2c25e19be7da334a7078070834dceac6' || { echo "OOD2 sha mismatch"; exit 1; }
for p in run3:duo-phone-tools-sft/run3/$ck run2full:frozen/run2full-ck1420; do
  $H jobs run --detach --name ood2-${p%%:*} --flavor rtx-pro-6000 --timeout 1h --secrets HF_TOKEN -e DPT_FRESH= -v .:/code:ro -v hf://buckets/eduardolopezamaya/halo-runs:/outputs public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.1 -- bash /code/hf_job.sh ood2-${p%%:*} --adapter /outputs/${p#*:} --skip-base --items data/ood-v2.jsonl 2>&1 | grep -oE 'id=[0-9a-f]+' | sed "s/^/ood2 ${p%%:*} /"
done
echo "launched OOD2 scoring $(date -u +%TZ); results in bucket halo-runs/duo-phone-tools-eval/ood2-{run3,run2full}"
