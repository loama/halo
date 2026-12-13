# Submission

- Track: ft-hf
- Team lead: @loama
- Submission branch: `submission`
- Model: Qwen/Qwen3.5-4B with the run 4 LoRA adapter at `eduardolopezamaya/duo-phone-tools-qwen3.5-4b-lora`

## What changed

Duo Phone Tools calls 96 iPhone tools in English and Spanish. It asks for missing arguments and requests confirmation before risky actions. I trained checkpoint 1808 with Halo SFT on 7,378 rows. Run 4 adds 434 checked tool rows and 400 instruction-following rows. Training ran for 50 min 59 s on one RTX PRO 6000. [Training recipe](duo-phone-tools/train/sft-run4.yaml) [Data build](duo-phone-tools/data_build/README-data.md) [Job metadata](duo-phone-tools/results/run4-jobs.json)

## Results

Pass rates are percentages, averaged over 3 seeds. The verifier ran the base and run 4 in the same standard job.

| Suite | Base | Run 4 |
|---|---:|---:|
| 153 hand-written items | 80.6 | 97.8 |
| Fresh seed 1 (100 template items) | 71.7 | 92.3 |

On the 150-item OOD v3 set, run 4 scored 90.4 against run 3's 86.2. The paired gain was 4.2 points (95% CI [0.2, 8.4]). The independent rerun scored 91.1 against 85.8, a gain of 5.3 points (95% CI [1.6, 9.6]). [Verification](duo-phone-tools/results/verify-run4/README.md)

In the general check, changes against base were -3.0 points on IFEval, +2.6 on MMLU-Pro, -0.3 on GSM8K and +3.5 on BFCL v3. [General check](duo-phone-tools/results/general-run4/general.md)

## How to reproduce

```bash
bash competition/duo-phone-tools/reproduce.sh /tmp/dpt-out
```

The script uses one GPU and scores the base and run 4. The staged model requires Hub authentication. The proof completed in 8 min 52 s of GPU running time. [Proof results](duo-phone-tools/results/reproduce-run4/README.md) [Writeup and training command](duo-phone-tools/WRITEUP.md)

## How this was made

Claude Code agents (claude-opus-5-5 and claude-sonnet-5-5) wrote the code and data pipeline and ran training and evaluation. Eduardo, the team lead, directed the work. Training responses come from open-weight teachers on AWS Bedrock and smoltalk. Claude sessions wrote the OOD evaluation sets. [Provenance](duo-phone-tools/WRITEUP.md#how-this-was-made)

## Limits

The evaluation uses a fake phone and a scorer built for these tools. I trained with one seed. Phone deployment, long context, vision and general safety are untested. Agent trajectories are not released (they may hold private data).
