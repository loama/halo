# Halo run4 independent verification

Evaluator checkout: `d7f2d6acdb030a475dc308d02292a7f9052c058e` (`eval-ood3`). Model: `Qwen/Qwen3.5-4B`. All three reruns use three decoding seeds, greedy decoding, 16 workers, the Halo vLLM 1.3.1 image, and RTX PRO 6000 GPUs.

## Check 1. Input identity

PASS. SHA-256 for `adapter_model.safetensors` is `3cf76785b5259155f4efc4e005d6b6b16340e0512e87e6892420f55f649fde14` for both `frozen/run4-ck1808` and `duo-phone-tools-sft/run4/checkpoint-1808`. This matches the backup's `SHA256SUMS` and the hash of the backed-up file. Both bucket copies of `adapter_config.json` also match the backup checksum `fb29a5a1723d48a0c6c1653f1c12d73b943b40c70f80a310c4cfb6b931e3006d`.

PASS. SHA-256 for `data/ood-v3.jsonl` is `285f2a71d5ef5a75fd9011ecf5a85baeb8dff18505b4105e1528a2309078592f`, the pinned digest.

## Check 2. OOD3 reruns

PASS for the selection criterion. Run4 improves overall by +5.3 pp [1.6, 9.6], and every category is flat or higher. FAIL for exact numeric replication. The original jobs and new jobs differ in four category cells. The pinned scorer reproduced all 900 new transcript scores and found no evaluation errors. The intervals use a paired item bootstrap after averaging each item's score across its three seeds.

| Category | Items | Author run3 | Author run4 | Rerun run3 | Rerun run4 |
|---|---:|---:|---:|---:|---:|
| Overall | 150 | 86.2 | 90.4 | 85.8 | 91.1 |
| Clarify | 15 | 100.0 | 100.0 | 100.0 | 100.0 |
| Errors | 17 | 76.5 | 76.5 | 76.5 | 78.4 |
| Multi-step | 20 | 85.0 | 95.0 | 83.3 | 95.0 |
| No tool | 24 | 91.7 | 100.0 | 91.7 | 100.0 |
| Risky | 20 | 86.7 | 85.0 | 85.0 | 85.0 |
| Single tool, English | 30 | 86.7 | 88.9 | 86.7 | 91.1 |
| Single tool, Spanish | 24 | 79.2 | 87.5 | 79.2 | 87.5 |

| Paired run4 minus run3 | Author | Rerun |
|---|---:|---:|
| Difference, pp (95% CI) | +4.2 [0.2, 8.4] | +5.3 [1.6, 9.6] |
| Items won / lost | 9 / 3 | 11 / 2 |

## Check 3. Run4 standard and fresh suites

PASS. All seeds completed with the base included. Rescoring agrees with the job's summaries. The run4 standard score is 0.4 pp above the run3 reference and fresh seed 1 is 1.7 pp below it. The base also varies by 0.2 pp and 0.7 pp respectively. The author reference values come from the run3 submission branch's `results/reproduce-run3/report.txt`.

| Suite | Author base | Author run3 adapter | Rerun base | Rerun run4 adapter |
|---|---:|---:|---:|---:|
| 153 hand-written items | 80.4 | 97.4 | 80.6 | 97.8 |
| Fresh seed 1, 100 items | 71.0 | 94.0 | 71.7 | 92.3 |

## Check 4. General benchmarks

PASS. The private bucket's `duo-phone-tools-eval/general-run4/general.md` agrees with both the brief and the independently recomputed pass counts and paired intervals in [general.json](general.json). The original general job is `6b1aa2b527757469b97349cf`. SHA-256 of `general.md` is `e67353c2896464349bb4ffea4c753684666a870e7c50929bac3b4f2060a5c00f`.

| Benchmark | Items | Base passes | Adapter passes | Author delta (95% CI), pp | Recomputed delta (95% CI), pp |
|---|---:|---:|---:|---:|---:|
| IFEval strict prompt | 200 | 165 | 159 | -3.0 [-8.0, +2.0] | -3.0 [-8.0, +2.0] |
| MMLU-Pro | 500 | 336 | 349 | +2.6 [-0.4, +5.6] | +2.6 [-0.4, +5.6] |
| GSM8K | 300 | 273 | 272 | -0.3 [-2.3, +1.7] | -0.3 [-2.3, +1.7] |
| BFCL v3 simple and multiple | 200 | 181 | 188 | +3.5 [+0.5, +7.0] | +3.5 [+0.5, +7.0] |

The paired recomputation verifies item IDs, score counts, and intervals from the archived outcomes. It uses 10,000 resamples and seed 0, as in the original general check.

## Original OOD3 outputs

The original jobs are `6b1aa2b427757469b97349c2` (run3) and `6b1aa2b3521aa6716e07f2e0` (run4). The pinned scorer reproduced all saved score records. Their pass counts by seed are `129, 130, 129` for run3 and `136, 136, 135` for run4. The independent item bootstrap matches the stated +4.2 pp [0.2, 8.4], with 9 wins, 3 losses, and 138 ties. [Bootstrap result](author-paired.json)

## Hugging Face jobs and cost

| Output tag | Job ID | Running time | Total elapsed | Timeout |
|---|---|---:|---:|---:|
| verify-run4-ood3-run3 | `6b1aa79e86bd7fc235421a2c` | 6m 27s | 6m 33s | 18m |
| verify-run4-ood3-run4 | `6b1aa79fa2c5a64bfd8c0aec` | 6m 22s | 6m 28s | 18m |
| verify-run4-standard | `6b1aa79fa2c5a64bfd8c0aea` | 7m 46s | 7m 52s | 26m |

Estimated usage is **USD 0.94** for 20m 35s of provider-reported running time at USD 2.75/hour. Rounding each job's total elapsed time up to a whole minute gives a conservative USD 1.01 estimate. The three timeouts totaled 62 minutes against the USD 3 budget. [Provider pricing](https://huggingface.co/docs/hub/en/jobs-pricing)

## Recheck the artifacts

Use the private bucket `hf://buckets/eduardolopezamaya/halo-runs`. Under `duo-phone-tools-eval/`, download the three output tags above with their transcripts and `summary.json`, and the four `general_*.json` files from `general-run4`. Let `raw` point to the directory holding those tagged subdirectories. Run these commands from `competition/duo-phone-tools` in the verification branch.

```bash
r3="$raw/verify-run4-ood3-run3/adapter/ood-v3"
r4="$raw/verify-run4-ood3-run4/adapter/ood-v3"
standard="$raw/verify-run4-standard"
python3 ood/analyze.py --items data/ood-v3.jsonl --run "run3=$r3" --run "run4=$r4"
python3 verify-run4/rescore.py data/ood-v3.jsonl "$r3" "$r4"
python3 verify-run4/paired.py data/ood-v3.jsonl "$r3" "$r4"
python3 verify-run4/rescore.py data/tool_eval.jsonl "$standard/base/tool_eval" "$standard/adapter/tool_eval"
python3 -m duo_phone_tools.gen_fresh --seed 1 --n 100 --out "$raw/fresh-seed1.jsonl"
python3 verify-run4/rescore.py "$raw/fresh-seed1.jsonl" "$standard/base/fresh-seed1" "$standard/adapter/fresh-seed1"
python3 verify-run4/general.py "$raw/general-run4"
```

All GPU jobs ran `bash /code/hf_job.sh` with `DPT_FRESH=` and `public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.1`. OOD3 jobs used `--skip-base --items data/ood-v3.jsonl` with the corresponding frozen adapter. The standard job used `--fresh-seed 1` with the frozen run4 adapter and the default 153-item suite.
