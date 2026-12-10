# Duo Phone Tools: a 4B model that drives 96 iPhone tools, in English and Spanish

Track: ft-hf (post-training a small Hugging Face model with Halo). Team lead: @TODO-github-handle

- Model (LoRA adapter on Qwen/Qwen3.5-4B): https://huggingface.co/eduardolopezamaya/duo-phone-tools-qwen3.5-4b-lora
- Training data: https://huggingface.co/datasets/eduardolopezamaya/duo-phone-tools-sft (config `run3`)
- Eval items: https://huggingface.co/datasets/eduardolopezamaya/duo-phone-tools-eval
- Code: TODO public fork URL, folder `competition/duo-phone-tools/`
- Post on X: TODO

## What this is and why

A phone assistant has to do more than pick a tool. It has to fill the arguments correctly, ask before it texts, calls, shares or deletes anything, ask when the user left something out, answer without a tool when none is needed, and say so plainly when a tool fails. A small model that does this well can run on the phone itself, with no server and no data leaving the device.

Qwen3.5-4B is good at choosing the right tool already. Its weak spot is behaviour. On our hand-written eval it picks the right tool 100% of the time, but it asks before a risky action only 17% of the time and passes 35% of the risky items. We fine-tuned it with Halo SFT on synthetic, checked conversations until it behaves.

This is a prototype of one product's tool layer (the Duo iPhone app). The 96 tools are real tool scripts from that app. It is not a general benchmark.

## How this was made

Claude Code agents did the work: the code, the data pipeline, the training runs and the evals. Eduardo, the team lead, directed them, set the rules and made the decisions, including the rule set before scoring that picked run 3. The agents were Claude Code sessions (claude-opus-5-5 and claude-sonnet-5-5) on Anthropic subscriptions.

The training data has no Claude output. Every training row was written by open-weight models on AWS Bedrock (DeepSeek V3.2, GLM-5, Kimi K2.5) or comes from a published dataset (smoltalk). Claude sessions wrote only the two OOD eval sets, which are never trained on.

## Method

Halo SFT, LoRA, one RTX PRO 6000. Config: `competition/duo-phone-tools/train/sft-run3.yaml` (also in the model repo as `sft.yaml`).

| Setting | Value |
|---|---|
| Base | Qwen/Qwen3.5-4B, text only (`text_only_model: true`) |
| Method | `halo launch sft`, Halo 1.3.0 image `blackwell-1.3.0` |
| LoRA | r 32, alpha 32, dropout 0.05, targets q, k, v, o, gate, up, down projections |
| Loss | `train_on_completions_only` with `train_on_last_assistant_only`: one row per assistant message, only the last turn is trained |
| Optimizer | learning rate 1e-4, cosine, 80 warmup steps, 2 epochs |
| Batch | 4 per device x 2 accumulation = 8, max length 4096, no packing |
| Seed | 3407 |
| Size | 6,544 rows, 1,604 steps, 45 min 33 s |

Rows are in the OpenAI message format with a `tools` column. We checked that Halo's own renderer produces the same text and the same trained tokens as the Qwen3.5 chat template on the app's prompt format (`train/check_render.py`, 24 of 24 rows byte for byte; the data builder checked every row it kept).

### How we got to run 3

- Run 1: 3,791 rows. Scored 96.3 on the 153 items, but weak on multi-step chains.
- Run 2 (`run2full`): run 1 plus 1,600 multi-step rows plus 400 instruction-following rows. The 400 rows are there to protect IFEval.
- Run 3: run 2 plus 753 clarify rows (606 clarify, 147 clarify contrast), aimed at asking for a missing argument and at confirming risky actions.

All three use the same hyperparameters. Only the data changed (and the warmup steps, scaled with the row count).

## Data

Everything is on the Hub: `eduardolopezamaya/duo-phone-tools-sft`, config `run3` = `train-run3.jsonl`, 6,544 rows. Code: `competition/duo-phone-tools/data_build/` (README in `data_build/README-data.md`).

| Part | Rows | Made by |
|---|---|---|
| Run 1 core | 3,791 | scenarios by Z.AI GLM-5, answers by DeepSeek V3.2 (3,195), GLM-5 (471), Kimi K2.5 (125) |
| Multi-step | 1,600 | scenarios by GLM-5, answers by DeepSeek V3.2 (1,258), GLM-5 (342) |
| Instruction following | 400 | HuggingFaceTB/smoltalk, subset `smol-constraints`, used as published (answers by Qwen2.5-72B-Instruct) |
| Clarify | 753 | scenarios by GLM-5, answers by DeepSeek V3.2 (736), Kimi K2.5 (10), GLM-5 (7) |

By teacher over the 6,544 rows: DeepSeek V3.2 5,189, GLM-5 820, Qwen2.5-72B-Instruct 400, Kimi K2.5 135. English 3,492, Spanish 3,052. The teacher models ran on AWS Bedrock (open-weight models only). No Claude output is in the training data (a text search of all three training files finds no mention of Claude or Anthropic).

How a conversation gets in:

1. A scenario writer produces user turns, a scripted fake phone state and the tools to offer (8 per turn: the right ones plus distractors from the same area).
2. A teacher answers. Every tool call runs the tool's real `main.js` on the fake phone (`mock_exec.py`, `phone_shim.js`, fixed clock) and the result goes back as a `tool` message, up to 4 turns.
3. A deterministic scorer (`scorer.py`) keeps the conversation only if every turn passes: right tool, valid arguments, a question and no call before a risky action, the follow-up "yes" or "no, wait", and an answer grounded in the tool result with no invented numbers.
4. Failed scenarios go to a second and then a third teacher.
5. Overlap filter against the eval items (exact and near duplicate). Result for run 3: 0 near duplicates against the 153 items, fresh seeds 1 to 4 and OOD v1; the OOD v2 gate passed (`data_build/build/overlap2-run3-newrows.txt`).

Yield is low, and we report it: DeepSeek V3.2 alone passed 70.8% of the first 2,872 scenarios; for multi-step 776 of 1,324 scenarios were kept; for clarify, the ask scenarios passed at 33% on the first teacher. Scenarios no teacher solved are not trained on.

Estimated teacher spend (tokens x list price, `spend*.json`): about 9.0 + 11.0 + 6.4 = 26 USD over the three data rounds. These are estimates, not an AWS bill.

## Evaluation

We built our own eval because no public one covers this task. The scorer needs no judge model. Each item offers 8 tools, optional history, one user message and a fake phone state. The model's calls run in node on the real tool scripts. An item passes only if every applicable check passes: tool, arguments, behaviour, grounding. Greedy decoding, 3 request seeds (batched vLLM is not bit exact, so seeds can differ slightly).

| Set | Items | Origin |
|---|---|---|
| 153 | 153 | written by hand, no model in the loop |
| fresh seeds 1 to 4 | 100 each | `gen_fresh.py`, about 70 template functions, no LLM, new seed gives new items |
| OOD v1 | 150 | written by Claude Code sessions (claude-opus-5-5), reviewed by a second session, frozen and scored before run 3 existed |
| OOD v2 | 150 | same method, new sessions that never saw OOD v1, frozen before run 3 was trained, built to decide run 3 against run 2 |

The OOD sets are eval only and are not in any training file. Because a Claude model wrote them, a model trained on open-teacher data meets a different style of phrasing there. Scores are lower on them, which is the point.

### Results: base vs run 1 vs run 2 vs run 3 (pass rate, %)

| Set | Base | Run 1 | Run 2 (`run2full`) | Run 3 (submitted) |
|---|---|---|---|---|
| 153 hand-written | 80.4 | 96.3 | 96.1 | 97.4 |
| fresh seed 1 | 71.0 | 90.0 | 92.0 | 94.0 |
| fresh seed 2 | 73.3 | 86.7 | 91.0 | not measured |
| fresh seed 3 | 74.3 | 94.7 | 93.0 | not measured |
| OOD v1 | 70.0 | 81.3 | 85.1 | not scored |
| OOD v2 | 64.2 | not scored | 78.7 | 79.3 |

Sources (files in `competition/duo-phone-tools/results/`):
- Base, run 3 on 153, fresh 1 and OOD v2 (base 64.2, run 3 79.1 in this job): `reproduce-run3/report.txt`. One job, same server, so base and run 3 are directly comparable. Earlier base runs of the 153 gave 79.9 to 80.8 (`hf-jobs-base-qwen3.5-4b/report.txt`, `hf-jobs-verify-a/report.txt`).
- Run 1 (checkpoint 930), independent rerun: `hf-jobs-verify-a/report.txt`. Base and run 1 on fresh seeds 2 and 3 (one job): `hf-jobs-general-full/fresh-seed2.txt`, `fresh-seed3.txt`.
- Run 2: 153 and fresh 1 to 3 from our own eval (`run2full-eval/report.txt`: 96.1, 92.0, 91.0, 93.0) and from an independent verifier run, `verify-run2/main/report.txt` (96.5, 92.7, 90.7, 93.0). On a fourth fresh seed used once (`verify-run2/fresh4-*/report.txt`): run 2 95.3, run 1 91.0.
- OOD v1: `ood-v1-scores/ood-report.txt`. OOD v2: `ood2-analysis/ood-report.txt`.

Run 3 was scored on OOD v2 in two jobs: 79.3 (decision job, 3 seeds identical) and 79.1 (reproduce job, seeds 79.3, 79.3, 78.7). The gap is batch noise in vLLM.

Run 3 was not scored on OOD v1, and run 3 was not scored on fresh seeds 2 to 4. Run 1 and run 2 were scored on OOD v1 before run 3 existed.

### Run 3 vs run 2 on OOD v2: a tie

OOD v2 was the set we used to decide between run 2 and run 3. The rule, set before scoring: submit run 3 only if it beats run 2 on OOD v2 with no category down by more than 5 points. It did, by one item, and the margin is inside the noise.

Paired bootstrap over items, 10,000 resamples (`ood2-analysis/ood-summary.json`): run 3 minus run 2 is **+0.7 points, 95% CI [-3.3, +4.7]**. Run 3 won 6 items and lost 5. That is a tie overall.

| OOD v2 category | n | Base | Run 2 | Run 3 | Run 3 minus run 2 [95% CI] |
|---|---|---|---|---|---|
| overall | 150 | 64.2 | 78.7 | 79.3 | +0.7 [-3.3, +4.7] |
| clarify | 15 | 26.7 | 66.7 | 73.3 | +6.7 [0.0, +20.0] |
| risky | 20 | 31.7 | 80.0 | 90.0 | +10.0 [0.0, +25.0] |
| errors | 17 | 64.7 | 82.4 | 82.4 | 0.0 [-17.6, +17.6] |
| multi_step | 20 | 60.0 | 70.0 | 65.0 | -5.0 [-15.0, 0.0] |
| no_tool | 24 | 70.8 | 83.3 | 79.2 | -4.2 [-12.5, 0.0] |
| single_en | 30 | 86.7 | 86.7 | 83.3 | -3.3 [-16.7, +6.7] |
| single_es | 24 | 83.3 | 75.0 | 79.2 | +4.2 [0.0, +12.5] |

The base column for OOD v2 comes from the reproduce job (`reproduce-run3/report.txt`); run 2 and run 3 columns from the decision job.

Why run 3 anyway: it gains on exactly the behaviours the product cares about most. Confirming before a risky action went from 73.3% to 86.7% (`confirm_rate`, `ood2-run3/report.txt`) and clarify and risky rose by 6.7 and 10.0 points. What it gives up: multi-step chains dropped by one item (exactly the 5 point limit of our rule), no_tool and single_en dropped a little, and `schema_valid` went from 100 to 99.1. None of these is statistically separate from zero either. If you value multi-step chains over confirmation, run 2 is as good a choice.

### General check

We ran a short general set on the base and on each adapter (`general_job.sh`, `duo_phone_tools/general.py`; tables in `results/general-run3.md` and `results/general-run2full.md`). IFEval strict prompt (n 200), MMLU-Pro (n 500), GSM8K (n 300), BFCL v3 simple and multiple (n 200). Each model is compared with a base run in the same job.

| Benchmark | Run 2 minus base [95% CI] | Run 3 minus base [95% CI] |
|---|---|---|
| IFEval | -4.0 [-8.5, +0.5] (83.5 to 79.5) | **-5.0 [-11.0, +0.5]** (84.5 to 79.5) |
| MMLU-Pro | -0.4 [-3.2, +2.4] | +1.6 [-1.2, +4.4] |
| GSM8K | -1.7 [-4.3, +0.7] | +1.0 [-1.7, +4.0] |
| BFCL v3 | +3.0 [0.0, +6.5] | +3.0 [-0.5, +6.5] |

Instruction following is the cost: about 5 points lower than the base for run 3, and the interval touches zero but is mostly below it. A run 2 variant with the same data minus the 400 instruction-following rows scored -7.5 on IFEval (`results/general-run2multi.md`, not submitted). Nothing else moved outside the noise.

### Efficiency

We did not claim fewer tokens or fewer tool calls. For run 1 we measured tokens per answer and latency (`results/hf-jobs-general-full/efficiency.md`): the adapter answers a little longer than the base (72.6 vs 59.2 tokens per answer). We did not repeat that for run 3.

## Reproduce

On a machine with one Hopper or Blackwell GPU, inside the public Halo vLLM image `public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0` (about 9 minutes):

```bash
git clone <public fork> && cd halo
bash competition/duo-phone-tools/reproduce.sh /tmp/dpt-out
```

It scores the base and the adapter on the 153 items, OOD v2 and fresh seed 1, 3 seeds each, and prints per-category tables. We ran exactly this on HF Jobs (`rtx-pro-6000`): exit 0, 501 s of script time, 9 min 15 s per the Jobs page.

Train (one RTX PRO 6000, about 46 minutes), on HF Jobs with the dataset mounted at `/data`:

```bash
hf jobs run --flavor rtx-pro-6000 --timeout 3h --secrets HF_TOKEN \
  -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -e HF_HOME=/outputs/hf -e HALO_IN_CONTAINER=1 \
  -v competition/duo-phone-tools/train:/configs:ro \
  -v hf://datasets/eduardolopezamaya/duo-phone-tools-sft:/data:ro \
  -v hf://buckets/<your-bucket>:/outputs \
  public.ecr.aws/whitecircle/halo:blackwell-1.3.0 -- halo launch sft /configs/sft-run3.yaml
```

Rebuild the data: `competition/duo-phone-tools/data_build/README-data.md` lists every command (needs AWS Bedrock access in us-east-1 and the tool packages).

## Third-party materials

| What | Version or id | Use | License |
|---|---|---|---|
| Halo (whitehalo) | 1.3.0, base commit `85b2d5569cf63d621ebe72243f0675e353854675` of the competition branch; image `halo:blackwell-1.3.0` | training | Apache-2.0 |
| vLLM | image `halo:vllm-0.32.0-1.3.0` (vLLM 0.32.0) | eval serving | Apache-2.0 |
| Qwen/Qwen3.5-4B | Hub revision at time of use (Dec 2026) | base model | Apache-2.0 |
| zai-org/GLM-5 (Bedrock `zai.glm-5`) | Bedrock, us-east-1 | scenario writer, teacher | MIT |
| deepseek-ai/DeepSeek-V3.2 (Bedrock `deepseek.v3.2`) | Bedrock, us-east-1 | primary teacher | MIT |
| moonshotai/Kimi-K2.5 (Bedrock `moonshotai.kimi-k2.5`) | Bedrock, us-east-1 | second retry teacher | modified MIT |
| openai/gpt-oss-120b (Bedrock `openai.gpt-oss-120b-1:0`) | Bedrock | pilot only, no rows in the data | Apache-2.0 |
| HuggingFaceTB/smoltalk, subset smol-constraints | as published | 400 instruction-following rows (answers by Qwen2.5-72B-Instruct) | Apache-2.0 for the subset |
| Qwen/Qwen2.5-72B-Instruct | n/a (answers shipped inside smol-constraints) | answered the 400 rows | Qwen license |
| lm-evaluation-harness (IFEval checkers), MMLU-Pro, GSM8K, BFCL v3 | pip `lm_eval`, installed in the general check job | general check | see each project |
| Duo tool scripts (96 iPhone tools) | `tools/packages/`, from the Duo app's ToolCatalog | the tools the model calls and the eval runs | TODO owner decides (see notes) |
| Claude Code (claude-opus-5-5, claude-sonnet-5-5) | agent sessions | wrote the code in this folder; wrote OOD v1 and v2 eval items (not training data) | n/a |

## Platforms used

- **Hugging Face Jobs**, flavor `rtx-pro-6000` (NVIDIA RTX PRO 6000 Blackwell, 1 GPU): all training and all evaluation. 37 jobs from Dec 8 to Dec 10 2026, about 6.6 GPU hours in total: 3.4 hours of training (five training runs and two smoke runs; the submitted run 3 took 45 min 33 s) and 3.2 hours of evaluation and general checks. At the listed 2.75 USD per hour that is about 18 USD of credits. Three early smoke attempts on the Hopper image failed within 3 minutes; they are in the total.
- **Hugging Face Hub**: private model repo, private training and eval dataset repos, and a private storage bucket for checkpoints and eval transcripts (public at submission).
- **AWS Bedrock** (us-east-1, Converse API): all synthetic data generation and teacher answers, with open-weight models only (GLM-5, DeepSeek V3.2, Kimi K2.5; gpt-oss-120b for a pilot). About 26 USD estimated at list price.
- **Halo** (White Circle): SFT training and the public Halo vLLM image for eval.
- **Claude Code** (Anthropic): coding agent for the pipeline, the scorer and the eval harness, and the writer of the OOD eval items. No Claude output was used as training data.
- **GitHub** (private repo `loama/halo-private` while working, public fork at submission).

We did not use Modal, Baseten, Nebius, OpenRouter, Firecrawl, Lovable or White Circle's reward API.

## Limits

- A small, narrow eval. Scores on the 153 and on fresh sets are close to the ceiling that the scorer allows (an oracle policy scores 95.4 on the 153), so they say little about run 2 vs run 3. OOD v2 is the honest comparison and it is a tie.
- The OOD sets were written by a Claude model and scored with our own scorer. No human review.
- The fake phone covers 96 tools, one clock, 18 places and invented contacts. Real use will meet cases it does not.
- The loop stops after 4 model turns.
- IFEval drops about 5 points against the base. The adapter was not tested on long context, vision or safety.
- We trained one seed (3407) for run 3.
- Teacher quality: a conversation is kept when the scorer passes it, which checks behaviour and grounding, not wording quality. All scenarios were written by one model (GLM-5), so phrasing is less varied than human text.
- Not tested on a phone. A 3-bit quantised build of a different, earlier Duo model exists; it is not this adapter and is not part of this submission.
