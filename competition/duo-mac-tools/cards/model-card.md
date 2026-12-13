---
base_model: google/gemma-4-E4B-it
library_name: peft
pipeline_tag: text-generation
license: cc-by-4.0
language: [en, es]
datasets:
- eduardolopezamaya/duo-mac-tools-sft
tags:
- base_model:adapter:google/gemma-4-E4B-it
- halo
- whitecircle-halo-competition
- lora
- sft
- tool-use
- gemma4
---
# Duo Mac Tools: Gemma 4 E4B LoRA (run 2b)

A LoRA adapter for **google/gemma-4-E4B-it** that decides, from what the user is doing on their Mac, whether one of Duo's built-in tools would help right now, which one, and with what inputs, in English and Spanish. It answers with one JSON object (`{"tool","args","confirm","confidence"}` or `{"tool": null}`), picks from 8 candidate tools out of a 333-tool catalog, fills arguments from the screen, files and the user's words, sets `confirm` for risky tools, and stays quiet when no tool is wanted.

**Made for the WhiteCircle Halo competition (track ft-gemma). Trained with Halo SFT** (`halo launch sft`, Halo 1.3.0). Currently private; it is made public for the final submission.

- Writeup: https://huggingface.co/spaces/eduardolopezamaya/duo-mac-tools-halo
- Code and configs: https://github.com/loama/halo/tree/ft-gemma-duo-mac-tools/competition/duo-mac-tools
- Training data: [eduardolopezamaya/duo-mac-tools-sft](https://huggingface.co/datasets/eduardolopezamaya/duo-mac-tools-sft) (open-weight teachers only; no Claude output)
- Eval cases: [eduardolopezamaya/duo-mac-tools-eval](https://huggingface.co/datasets/eduardolopezamaya/duo-mac-tools-eval)

This is checkpoint 1076 of run 2b (2 epochs). Files are checked against `SHA256SUMS`.

## Results

Decision accuracy (no tool when none is wanted, or the right tool with arguments the app accepts), base vs adapter, mean of 3 seeds, one vLLM 0.32.0 server, greedy, thinking off:

| Set | Base | Adapter |
|---|---|---|
| 240 held-out cases (written by Claude, eval only) | 72.9 | 88.2 |
| 76-case check slice (templates and GLM-5) | 75.0 | 89.5 |
| Fresh template cases, seed 101 | 76.0 | 95.0 |
| Unwanted offers on 111 no-tool cases (240) | 36 | 10 |
| Arguments valid (240) | 0.82 | 1.00 |

General check against the base: IFEval -4.0 to -7.0 (two jobs), MMLU-Pro 0.0, GSM8K -0.3, BFCL v3 simple and multiple +0.5.

## Use

Serve the base with the adapter (vLLM: `--enable-lora --lora-modules duo=<this repo>`), render the prompt with `duo_mac_tools.toolcat.render(case, candidates)` and the model's chat template with thinking off, and parse the first JSON object of the reply. `python3 -m duo_mac_tools.eval --model google/gemma-4-E4B-it --adapter eduardolopezamaya/duo-mac-tools-gemma-4-e4b-lora` does all of it.

## Training

Halo 1.3.0 SFT, LoRA r 32, alpha 32 on q, k, v, o, gate, up and down of the language model (the vision and audio towers are excluded), lr 5e-5 cosine, 2 epochs, batch 8, max length 4096, seed 3407, `attn_implementation: eager` (E4B's audio tower refuses the sdpa Halo picks for Gemma 4), completion-only loss on the last assistant turn. One RTX PRO 6000 on Hugging Face Jobs. Config: `competition/duo-mac-tools/train/sft-run2b.yaml`.

## Limits

A narrow skill: one decision per moment, from 8 candidates. The 240 held-out cases were written by Claude (eval only); the check slice and fresh cases are templates and GLM-5. Scores are on vLLM in bf16; a 4-bit Mac build has not been measured here. Not tested for safety or long context.
