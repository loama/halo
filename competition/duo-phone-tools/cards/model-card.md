---
base_model: Qwen/Qwen3.5-4B
library_name: peft
pipeline_tag: text-generation
license: apache-2.0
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
# Duo Phone Tools: Qwen3.5-4B LoRA (run 3)

A LoRA adapter for **Qwen/Qwen3.5-4B** that makes it a phone tool-calling assistant, in English and Spanish. It calls the right iPhone tool with valid arguments, asks before it texts, calls, shares or deletes, asks when something is missing, answers without a tool when none is needed, and says so when a tool fails.

**Made for the WhiteCircle Halo competition (track ft-hf). Trained with Halo SFT** (`halo launch sft`, Halo 1.3.0). Currently private; it is made public for the final submission.

- Writeup: TODO public URL
- Code and configs: TODO public fork, folder `competition/duo-phone-tools/`
- Training data: [eduardolopezamaya/duo-phone-tools-sft](https://huggingface.co/datasets/eduardolopezamaya/duo-phone-tools-sft), config `run3`
- Eval items: [eduardolopezamaya/duo-phone-tools-eval](https://huggingface.co/datasets/eduardolopezamaya/duo-phone-tools-eval)

This is checkpoint 1604 of run 3 (2 epochs). Files are checked against `SHA256SUMS`.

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

## Training

| | |
|---|---|
| Base | Qwen/Qwen3.5-4B, text only |
| Method | Halo SFT, LoRA r 32, alpha 32, dropout 0.05, q/k/v/o/gate/up/down |
| Data | 6,544 rows, 2 epochs, 1,604 steps (config in `sft.yaml`) |
| Loss | last assistant turn of each row only |
| Optimizer | lr 1e-4, cosine, 80 warmup steps, batch 4 x 2, max length 4096, seed 3407 |
| Hardware | 1 x RTX PRO 6000, Hugging Face Jobs, 45 min 33 s |
| Final train loss | about 0.22 (mean of the last 50 steps, `trainer_state.json`) |

Data: synthetic conversations made on AWS Bedrock by open-weight models (Z.AI GLM-5 wrote scenarios, DeepSeek V3.2, GLM-5 and Kimi K2.5 answered), kept only when the real tool scripts ran on a fake iPhone and a deterministic scorer passed every turn. 400 of the rows are HuggingFaceTB/smoltalk `smol-constraints` (instruction following). No Claude output is in the training data. Full breakdown on the dataset card.

## Results

Pass rate in percent. An item passes only if tool, arguments, behaviour and grounding all pass (own scorer, no judge model). Greedy, 3 seeds, RTX PRO 6000, vLLM 0.32.0. Files are in the code repo under `competition/duo-phone-tools/results/`.

| Set | Base | Run 1 | Run 2 | **Run 3 (this adapter)** |
|---|---|---|---|---|
| 153 hand-written items | 80.4 | 96.3 | 96.1 | **97.4** |
| fresh seed 1 (100 template items) | 71.0 | 90.0 | 92.0 | **94.0** |
| OOD v1 (150 items written by Claude sessions, eval only) | 70.0 | 81.3 | 85.1 | not scored |
| OOD v2 (150 items, eval only) | 64.2 | not scored | 78.7 | **79.3** (79.1 in a second job) |

Run 3 against run 2 on OOD v2 is a tie: +0.7 points, 95% CI [-3.3, +4.7], 6 items won and 5 lost. Run 3 was picked by a rule set before scoring, because it gains on the behaviours the app cares most about:

| OOD v2 category | Base | Run 2 | Run 3 |
|---|---|---|---|
| clarify (ask for a missing argument) | 26.7 | 66.7 | 73.3 |
| risky (ask before acting) | 31.7 | 80.0 | 90.0 |
| errors | 64.7 | 82.4 | 82.4 |
| multi_step | 60.0 | 70.0 | 65.0 |
| no_tool | 70.8 | 83.3 | 79.2 |
| single_en | 86.7 | 86.7 | 83.3 |
| single_es | 83.3 | 75.0 | 79.2 |

General check (adapter minus base, with 95% CI): IFEval -5.0 [-11.0, +0.5], MMLU-Pro +1.6 [-1.2, +4.4], GSM8K +1.0 [-1.7, +4.0], BFCL v3 +3.0 [-0.5, +6.5]. The cost is instruction following.

## Limits

- Narrow: 96 iPhone tools of one app, a fake phone with one clock, 18 places and invented contacts. It is not a general assistant.
- The eval is our own. The 153 and fresh sets sit near the scorer's ceiling; OOD v2 is the honest comparison and run 3 does not beat run 2 there beyond noise.
- OOD sets were written by a Claude model and scored by our scorer without human review.
- IFEval drops about 5 points against the base. Not tested on long context, vision or safety.
- One training seed. Not tested on a phone.
- Batched vLLM is not bit exact, so scores move by a few tenths between jobs.

## License and provenance

- Adapter: Apache-2.0, like the base model Qwen/Qwen3.5-4B (Apache-2.0).
- Training data: CC BY 4.0 (owner to confirm). Teacher models: GLM-5 and DeepSeek V3.2 (MIT), Kimi K2.5 (modified MIT, attribution clause for very large products), Qwen2.5-72B-Instruct (Qwen license) for the 400 smol-constraints answers.
- Tool scripts and descriptions come from the Duo iPhone app.

## Intended use

Research and the competition submission. Do not rely on it to send messages, make calls or delete data without a human confirmation step in the app, even though it was trained to ask first.
