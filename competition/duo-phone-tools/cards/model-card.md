---
base_model: Qwen/Qwen3.5-4B
library_name: peft
pipeline_tag: text-generation
license: cc-by-4.0
language: [en, es]
datasets:
- eduardolopezamaya/duo-phone-tools-sft
tags:
- base_model:adapter:Qwen/Qwen3.5-4B
- halo
- whitecircle-halo-competition
- lora
- sft
- tool-use
- function-calling
- peft
---
# Duo Phone Tools: Qwen3.5-4B LoRA (run 4)

A LoRA adapter for **Qwen/Qwen3.5-4B** that makes it a phone tool-calling assistant, in English and Spanish. It calls the right iPhone tool with valid arguments, asks before it texts, calls, shares or deletes, asks when something is missing, answers without a tool when none is needed, and says so when a tool fails.

**Made for the WhiteCircle Halo competition (track ft-hf). Trained with Halo SFT** (`halo launch sft`, Halo 1.3.0). Currently private; it is made public for the final submission.

- Writeup: https://huggingface.co/spaces/eduardolopezamaya/duo-phone-tools-halo
- Code and configs: https://github.com/loama/halo/tree/submission/competition/duo-phone-tools
- Training data: [eduardolopezamaya/duo-phone-tools-sft](https://huggingface.co/datasets/eduardolopezamaya/duo-phone-tools-sft), config `run4`
- Eval items: [eduardolopezamaya/duo-phone-tools-eval](https://huggingface.co/datasets/eduardolopezamaya/duo-phone-tools-eval)

This is checkpoint 1808 of run 4 (2 epochs). Files are checked against `SHA256SUMS`.

## Use

The prompt format is Qwen3.5's own chat template with `tools=`, thinking off, and Qwen's XML tool-call format. The system prompt of the Duo app is in `fmt.py` of the code repo; a different system prompt works less well because the adapter was trained with that one.

```python
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-4B")
model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen3.5-4B", torch_dtype="bfloat16", device_map="auto")
model = PeftModel.from_pretrained(model, "eduardolopezamaya/duo-phone-tools-qwen3.5-4b-lora")
```

With vLLM, serve the base with `--enable-lora --max-lora-rank 32 --lora-modules duo=<adapter dir>` (plus `--language-model-only --enable-auto-tool-choice --tool-call-parser qwen3_coder`). The adapter keys are saved as `model.layers.N...`; vLLM 0.32 with Qwen3.5 expects `model.language_model.layers.N...`, and without a rename it ignores the adapter silently. The eval code in the repo (`duo_phone_tools/eval.py`) renames them and fails loudly if the adapter answers like the base.

## How this was made

Claude Code agents (claude-opus-5-5, claude-sonnet-5-5) wrote the code and data pipeline and ran the training and evals, directed by Eduardo, the team lead. The training data has no Claude output; Claude sessions wrote only the OOD eval sets.

## Training

| | |
|---|---|
| Base | Qwen/Qwen3.5-4B, text only |
| Method | Halo SFT, LoRA r 32, alpha 32, dropout 0.05, q/k/v/o/gate/up/down |
| Data | 7,378 rows, 2 epochs, 1,808 steps (config in `sft.yaml`) |
| Loss | last assistant turn of each row only |
| Optimizer | lr 1e-4, cosine, 90 warmup steps, batch 4 x 2, max length 4096, seed 3407 |
| Hardware | 1 x RTX PRO 6000, Hugging Face Jobs, 50 min 59 s |
| Final train loss | about 0.23 (mean of the last 50 steps, `trainer_state.json`) |

Data: synthetic conversations made on AWS Bedrock by open-weight models (Z.AI GLM-5 wrote scenarios, DeepSeek V3.2, GLM-5 and Kimi K2.5 answered), kept only when the real tool scripts ran on a fake iPhone and a deterministic scorer passed every turn. 800 of the rows are HuggingFaceTB/smoltalk `smol-constraints` (instruction following). No Claude output is in the training data. Full breakdown on the dataset card.

Training settings and checkpoint statistics are in `sft.yaml` and `trainer_state.json`. The time is the running time for HF job `6b1a966927757469b972ff82`.

## Results

Pass rate in percent. An item passes only if tool, arguments, behaviour and grounding all pass (own scorer, no judge model). Greedy, 3 seeds, RTX PRO 6000, vLLM 0.32.0. Files are in the code repo under `competition/duo-phone-tools/results/`.

| Set | Comparator | Run 4 |
|---|---:|---:|
| 153 hand-written items (base) | 80.6 | 97.8 |
| Fresh seed 1 (100 template items, base) | 71.7 | 92.3 |
| OOD v3 (150 items, run 3, original jobs) | 86.2 | 90.4 |
| OOD v3 (run 3, independent rerun) | 85.8 | 91.1 |

The paired improvement over run 3 on OOD v3 was +4.2 percentage points (95% CI [0.2, 8.4]). The independent rerun found +5.3 [1.6, 9.6]. Source: `results/verify-run4/README.md`.

General check against the base (percentage points, 95% CI): IFEval -3.0 [-8.0, +2.0], MMLU-Pro +2.6 [-0.4, +5.6], GSM8K -0.3 [-2.3, +1.7], BFCL v3 +3.5 [+0.5, +7.0]. Source: `results/general-run4/general.md`.

## Limits

- Narrow: 96 iPhone tools of one app, a fake phone with one clock, 18 places and invented contacts. It is not a general assistant.
- The eval is my own. OOD v3 is the comparison used to select run 4.
- OOD sets were written by a Claude model and scored by my scorer without human review.
- IFEval was 3 points lower than the base, with a confidence interval that includes zero. Not tested on long context, vision or safety.
- One training seed. Not tested on a phone.
- Batched vLLM is not bit exact, so scores move by a few tenths between jobs.

## License and provenance

- Adapter: CC BY 4.0. The base model Qwen/Qwen3.5-4B keeps its own license (Apache-2.0).
- Training data: CC BY 4.0. Teacher models: GLM-5 and DeepSeek V3.2 (MIT), Kimi K2.5 (modified MIT, attribution clause for very large products), Qwen2.5-72B-Instruct (Qwen license) for the 800 smol-constraints answers.
- Tool scripts and descriptions come from the Duo iPhone app.

## Intended use

Research and the competition submission. Do not rely on it to send messages, make calls or delete data without a human confirmation step in the app, even though it was trained to ask first.
