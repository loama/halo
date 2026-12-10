# Submission

## Track

- Track: ft-hf
- Model: Qwen/Qwen3.5-4B (LoRA adapter: eduardolopezamaya/duo-phone-tools-qwen3.5-4b-lora)
- Category (optimization tracks): not applicable
- Reference row (optimization tracks): not applicable
- Best-use tracks: none
- Team lead: @TODO-github-handle
- Branch of the public fork that holds the final code: submission

## What changed and why

Duo Phone Tools is a phone assistant that calls 96 iPhone tools, in English and Spanish. Qwen3.5-4B picks the right tool but rarely asks before a risky action (it asks 17% of the time on our eval and passes 35% of risky items). We trained it with Halo SFT (LoRA r32, 2 epochs, one RTX PRO 6000, 46 minutes) on 6,544 synthetic conversations made by open-weight teachers on AWS Bedrock. A conversation is kept only if the real tool scripts run on a fake iPhone and a deterministic scorer passes every turn. Halo itself is unchanged; everything is under `competition/duo-phone-tools/` (config in `train/`, data pipeline in `data_build/`, eval in `duo_phone_tools/` and `data/`, results in `results/`). Full text: `competition/duo-phone-tools/WRITEUP.md`.

## Result

Pass rate, base vs adapter, mean of 3 seeds, same job (`results/reproduce-run3/report.txt`), RTX PRO 6000, vLLM 0.32.0, greedy:

- 153 hand-written items: 80.4 to 97.4
- fresh seed 1 (100 template items): 71.0 to 94.0
- OOD v2 (150 items, eval only): 64.2 to 79.1
- risky, 153: 35.0 to 95.0. clarify, 153: 66.7 to 100.0. Asks before a risky action (confirm_rate), 153: 16.7 to 91.7.

Run 3 vs the previous run (run 2) on OOD v2 is a tie: +0.7 points, 95% CI [-3.3, +4.7], 6 items won, 5 lost. Run 3 gains on clarify and risky, loses one multi-step item. General check against the base: IFEval -5.0 [-11.0, +0.5], MMLU-Pro +1.6, GSM8K +1.0, BFCL v3 +3.0. All points are in `submission.yaml`.

## How to reproduce

```bash
bash competition/duo-phone-tools/reproduce.sh /tmp/dpt-out
```

1 GPU, measured on an RTX PRO 6000, about 9 minutes, in the public image `halo:vllm-0.32.0-1.3.0`. Training: `competition/duo-phone-tools/train/sft-run3.yaml` (command in `submission.yaml` and the writeup).

## How this was made

Claude Code agents (claude-opus-5-5, claude-sonnet-5-5) wrote the code and data pipeline and ran the training and evals, directed by Eduardo, the team lead. The training data has no Claude output: open-weight teachers on AWS Bedrock and smoltalk only. Claude sessions wrote only the OOD eval sets, which are never trained on.

## What it builds on

- Qwen/Qwen3.5-4B (Apache-2.0)
- HuggingFaceTB/smoltalk, subset smol-constraints (400 training rows, Apache-2.0)
- Halo 1.3.0 SFT and the public Halo images

## Limits

Small, narrow eval with our own scorer; the 153 and fresh sets are near the scorer's ceiling and do not separate run 2 from run 3. OOD v1 and v2 were written by Claude sessions (eval only). IFEval drops about 5 points. One training seed. Not tested on a phone, long context or safety. Trajectories are not attached (open decision).
