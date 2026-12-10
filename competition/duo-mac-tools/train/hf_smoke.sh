#!/bin/bash
# HF Job (image public.ecr.aws/whitecircle/halo:blackwell-1.3.0, flavor rtx-pro-6000): render check, then a short Halo SFT
# smoke on google/gemma-4-E4B-it, then the saved adapter's tensor names.
#   hf jobs run --flavor rtx-pro-6000 --timeout 40m -s HF_TOKEN -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
#     -v <this folder>:/code:ro -v hf://buckets/<user>/halo-runs:/outputs public.ecr.aws/whitecircle/halo:blackwell-1.3.0 \
#     bash /code/train/hf_smoke.sh <tag>
TAG=${1:-smoke}
T0=$(date +%s)
export HF_HOME=/tmp/hf
cd /code; python3 -c "import halo, transformers, peft; print('halo at', halo.__file__, 'transformers', transformers.__version__, 'peft', peft.__version__)" 2>&1 | tail -1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
echo "== render check"; python3 train/check_render.py train/smoke_rows.jsonl --n 4 2>&1 | grep -v -E "it/s|B/s|examples/s" | tail -40
echo "check exit ${PIPESTATUS[0]}"
echo "== sft smoke"
OUT=/outputs/duo-mac-tools-sft/$TAG
mkdir -p $OUT
sed -e "s#^dataset: .*#dataset: /code/train/smoke_rows.jsonl#" -e "s#^test_size: .*#test_size: 0.0#" train/sft-e4b-lora.yaml > /tmp/sft-smoke.yaml
halo launch sft /tmp/sft-smoke.yaml -- --output_dir=$OUT --max_steps=12 --save_strategy=steps --save_steps=12 > /tmp/sft.log 2>&1
echo "sft exit $?"; grep -v -E "it/s\]|B/s\]" /tmp/sft.log | grep -i -E "warn|error|exclud|lora|trainable|loss|step|memory|attn|sdpa|eos|template|Traceback" | head -80 | cut -c1-300
tail -30 /tmp/sft.log | cut -c1-300
ls -la $OUT $OUT/checkpoint-* 2>&1 | head -30
python3 - "$OUT" <<'PY'
import glob, json, sys
from safetensors import safe_open
for f in sorted(glob.glob(sys.argv[1] + "/**/adapter_model.safetensors", recursive=True)):
    with safe_open(f, "pt") as s:
        keys = list(s.keys())
    print(f, len(keys), "tensors")
    for k in keys[:6] + keys[-4:]:
        print("  ", k)
    print("   non-language-model keys:", sum(1 for k in keys if "language_model" not in k))
    c = json.load(open(f.replace("adapter_model.safetensors", "adapter_config.json")))
    print("   config:", {k: c.get(k) for k in ("r", "lora_alpha", "target_modules", "exclude_modules", "base_model_name_or_path")})
PY
echo "total wall $(( $(date +%s) - T0 )) s"
