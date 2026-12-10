# Submission

## Track

- Track: ft-gemma
- Model: google/gemma-4-E4B-it (LoRA adapter: eduardolopezamaya/duo-mac-tools-gemma-4-e4b-lora)
- Category (optimization tracks): not applicable
- Reference row (optimization tracks): not applicable
- Best-use tracks: none
- Team lead: @loama
- Branch of the public fork that holds the final code: TODO-EDUARDO (this work is on branch ft-gemma-duo-mac-tools of the private repo)

## What changed and why

Duo is a Mac assistant with 333 small built-in tools. On the Mac, a small local model decides from the moment (screen text, files, recent activity, the user's words, 8 candidate tools) whether a tool would help right now, which one and with what inputs, and answers with one JSON object. Gemma 4 E4B is Duo's default local model; as it ships, it offers tools nobody asked for and fills arguments the app cannot run. We trained it with Halo SFT (LoRA r32, lr 5e-5, 2 epochs, one RTX PRO 6000, 26 minutes) on 3,388 synthetic moments written by open-weight models (GLM-5, DeepSeek V3.2, Kimi K2.5), filtered by catalog checks, grounding, held-out overlap and a second open model, plus 1,000 smoltalk instruction rows. Halo itself is unchanged; E4B trains with `attn_implementation: eager` because its audio tower refuses the sdpa Halo picks for Gemma 4. Everything is under `competition/duo-mac-tools/` (config in `train/`, data pipeline in `data_build/`, eval in `duo_mac_tools/` and `data/`, results in `results/`). Full text: `competition/duo-mac-tools/WRITEUP.md`.

## Result

Decision accuracy, base vs adapter, mean of 3 seeds, same job (`results/run2b/report.txt`), RTX PRO 6000, vLLM 0.32.0, greedy:

- 240 held-out cases: 72.9 to 88.2
- 76-case check slice: 75.0 to 89.5
- fresh seed 101 (100 template cases): 76.0 to 95.0; fresh seeds 102 and 103 (selection job): 82.3 to 89.0 and 75.3 to 97.0
- unwanted offers on the 240's 111 no-tool cases: 36 to 10; arguments valid: 0.822 to 1.0; should-offer recall 0.984 to 0.881.

General check against the base: IFEval -4.0 (84.5 to 80.5) in the general job and -7.0 (86.5 to 79.5) in the selection job, MMLU-Pro 63.6 to 63.6, GSM8K 90.0 to 89.7, BFCL v3 95.0 to 95.5. Run 2b was chosen over run 1 (IFEval -11.0) and run 2a (IFEval -15.0) on fresh seeds and IFEval only. All points are in `submission.yaml`.

## How to reproduce

```bash
bash competition/duo-mac-tools/reproduce.sh /tmp/dmt-out
```

1 GPU, measured on an RTX PRO 6000, about 6 minutes, in the public image `halo:vllm-0.32.0-1.3.0`. Training: `competition/duo-mac-tools/train/sft-run2b.yaml` (command in `submission.yaml` and the writeup).

## How this was made

Claude Code agents (claude-opus-5-5) wrote the code and data pipeline and ran the training and evals, directed by Eduardo, the team lead (@loama). The training data has no Claude output: open-weight models (GLM-5 on OpenRouter; DeepSeek V3.2, Kimi K2.5 and gpt-oss-120b on AWS Bedrock) and smoltalk only. Claude wrote the 240 held-out eval cases, which are never trained on.

## What it builds on

- google/gemma-4-E4B-it (Apache-2.0)
- HuggingFaceTB/smoltalk, subset smol-constraints (1,000 training rows, Apache-2.0)
- Halo 1.3.0 SFT and the public Halo images

## Limits

IFEval drops 4 to 7 points. Recall on wanted tools drops (0.98 to 0.88): the adapter is more conservative. Small narrow eval with our own scorer; the 240 were written by Claude (eval only), the check slice and fresh sets are templates and GLM-5. bf16 on vLLM only; a 4-bit Mac build was not measured. One training seed per run. Trajectories are not attached (open decision).
