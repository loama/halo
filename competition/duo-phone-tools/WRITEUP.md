# Duo Phone Tools: a 4B model that drives 96 iPhone tools, in English and Spanish

Track: ft-hf (post-training a small Hugging Face model with Halo). Team lead: @loama

- Model (LoRA adapter on Qwen/Qwen3.5-4B): https://huggingface.co/eduardolopezamaya/duo-phone-tools-qwen3.5-4b-lora
- Training data: https://huggingface.co/datasets/eduardolopezamaya/duo-phone-tools-sft (config `run4`)
- Eval items: https://huggingface.co/datasets/eduardolopezamaya/duo-phone-tools-eval
- Code: TODO public fork URL, folder `competition/duo-phone-tools/`
- Post on X: TODO

## What this is and why

This model calls iPhone tools: once the user asks for something, it picks which of 96 tools to use and how, fills the arguments, asks before risky actions and asks when something is missing. My second entry (Duo Mac Tools, Gemma 4 E4B) solves a different problem: deciding whether to offer one of 333 Mac tools at all. I entered solo; the work was done by Claude Code agents I directed.

A phone assistant has to do more than pick a tool. It has to fill the arguments correctly, ask before it texts, calls, shares or deletes anything, ask when the user left something out, answer without a tool when none is needed, and say so plainly when a tool fails. A small model that does this well can run on the phone itself, with no server and no data leaving the device.

Qwen3.5-4B is good at choosing the right tool already. Its weak spot is behaviour. On my hand-written eval it picks the right tool 100% of the time, but it asks before a risky action only 17% of the time and passes 35% of the risky items. I fine-tuned it with Halo SFT on synthetic, checked conversations until it behaves.

This is a prototype of one product's tool layer (the Duo iPhone app). The 96 tools are real tool scripts from that app. It is not a general benchmark.

## How this was made

Claude Code agents did the work: the code, the data pipeline, the training runs and the evals. Eduardo, the team lead, directed them, set the rules and made the decisions, including the decision to submit run 4. The agents were Claude Code sessions (claude-opus-5-5 and claude-sonnet-5-5) on Anthropic subscriptions.

The training data has no Claude output. Every training row was written by open-weight models on AWS Bedrock (DeepSeek V3.2, GLM-5, Kimi K2.5) or comes from a published dataset (smoltalk). Claude sessions wrote only the three OOD eval sets, which are never trained on.

## Method

Halo SFT, LoRA, one RTX PRO 6000. Config: `competition/duo-phone-tools/train/sft-run4.yaml` (also in the model repo as `sft.yaml`).

| Setting | Value |
|---|---|
| Base | Qwen/Qwen3.5-4B, text only (`text_only_model: true`) |
| Method | `halo launch sft`, Halo 1.3.0 image `blackwell-1.3.0` |
| LoRA | r 32, alpha 32, dropout 0.05, targets q, k, v, o, gate, up, down projections |
| Loss | `train_on_completions_only` with `train_on_last_assistant_only`: one row per assistant message, only the last turn is trained |
| Optimizer | learning rate 1e-4, cosine, 90 warmup steps, 2 epochs |
| Batch | 4 per device x 2 accumulation = 8, max length 4096, no packing |
| Seed | 3407 |
| Size | 7,378 rows, 1,808 steps, 50 min 59 s |

Rows are in the OpenAI message format with a `tools` column. I checked that Halo's own renderer produces the same text and the same trained tokens as the Qwen3.5 chat template on the app's prompt format (`train/check_render.py`, 24 of 24 rows byte for byte; the data builder checked every row it kept).

The training settings and time come from [sft-run4.yaml](train/sft-run4.yaml) and [HF job metadata](results/run4-jobs.json).

### How I got to run 4

- Run 1: 3,791 rows. Scored 96.3 on the 153 items, but weak on multi-step chains.
- Run 2 (`run2full`): run 1 plus 1,600 multi-step rows plus 400 instruction-following rows. The 400 rows are there to protect IFEval.
- Run 3: run 2 plus 753 clarify rows (606 clarify, 147 clarify contrast), aimed at asking for a missing argument and at confirming risky actions.
- Run 4 adds 434 tool rows and 400 instruction-following rows. Run 3 stopped some chains early, called tools for advice, and retried tools after errors. Run 4 adds examples for those cases and new single-tool phrasings. It keeps all run 3 rows. [Data build](data_build/README-data.md)

Warmup steps scale with the row count.

## Data

Everything is on the Hub: `eduardolopezamaya/duo-phone-tools-sft`, config `run4` = `train-run4.jsonl`, 7,378 rows. Code: `competition/duo-phone-tools/data_build/` (README in `data_build/README-data.md`).

| Part | Rows | Made by |
|---|---|---|
| Run 1 core | 3,791 | scenarios by Z.AI GLM-5, answers by DeepSeek V3.2 (3,195), GLM-5 (471), Kimi K2.5 (125) |
| Multi-step | 1,600 | scenarios by GLM-5, answers by DeepSeek V3.2 (1,258), GLM-5 (342) |
| Instruction following | 400 | HuggingFaceTB/smoltalk, subset `smol-constraints`, used as published (answers by Qwen2.5-72B-Instruct) |
| Clarify | 753 | scenarios by GLM-5, answers by DeepSeek V3.2 (736), Kimi K2.5 (10), GLM-5 (7) |
| Run 4 tools | 434 | DeepSeek V3.2 (376), GLM-5 (53), Kimi K2.5 (5) |
| Run 4 instruction following | 400 | A second sample of smol-constraints |

By teacher over the 6,544 run 3 rows: DeepSeek V3.2 5,189, GLM-5 820, Qwen2.5-72B-Instruct 400, Kimi K2.5 135. Run 4 totals are 5,565, 873, 800 and 140, respectively. [Dataset card](cards/dataset-card-sft.md) The teacher models ran on AWS Bedrock (open-weight models only). No Claude output is in the training data (a text search of the earlier training files finds no mention of Claude or Anthropic).

How a conversation gets in:

1. A scenario writer produces user turns, a scripted fake phone state and the tools to offer (8 per turn: the right ones plus distractors from the same area).
2. A teacher answers. Every tool call runs the tool's real `main.js` on the fake phone (`mock_exec.py`, `phone_shim.js`, fixed clock) and the result goes back as a `tool` message, up to 4 turns.
3. A deterministic scorer (`scorer.py`) keeps the conversation only if every turn passes: right tool, valid arguments, a question and no call before a risky action, the follow-up "yes" or "no, wait", and an answer grounded in the tool result with no invented numbers.
4. Failed scenarios go to a second and then a third teacher.
5. Check for exact and near duplicates against the eval items. The full run 4 training file passed the counts-only OOD gates. [Data build](data_build/README-data.md)

Yield is low, and I report it: DeepSeek V3.2 alone passed 70.8% of the first 2,872 scenarios; for multi-step 776 of 1,324 scenarios were kept; for clarify, the ask scenarios passed at 33% on the first teacher. Scenarios no teacher solved are not trained on.

Estimated teacher spend (tokens x list price, `spend*.json`): about 9.0 + 11.0 + 6.4 + 3.4 = 29.8 USD over four rounds. [Run 4 spend](data_build/spend-run4.json)

## Evaluation

I built my own eval because no public one covers this task. The scorer needs no judge model. Each item offers 8 tools, optional history, one user message and a fake phone state. The model's calls run in node on the real tool scripts. An item passes only if every applicable check passes: tool, arguments, behaviour, grounding. Greedy decoding, 3 request seeds (batched vLLM is not bit exact, so seeds can differ slightly).

| Set | Items | Origin |
|---|---|---|
| 153 | 153 | written by hand, no model in the loop |
| fresh seeds 1 to 4 | 100 each | `gen_fresh.py`, about 70 template functions, no LLM, new seed gives new items |
| OOD v1 | 150 | written by Claude Code sessions (claude-opus-5-5), reviewed by a second session, frozen and scored before run 3 existed |
| OOD v2 | 150 | same method, new sessions that never saw OOD v1, frozen before run 3 was trained, built to decide run 3 against run 2 |
| OOD v3 | 150 | separate writer and reviewer sessions, frozen before scoring run 3 against run 4 ([freeze record](ood/v3/freeze.json)) |

The OOD sets are eval only and are not in any training file. Because a Claude model wrote them, a model trained on open-teacher data meets a different style of phrasing there. Scores are lower on them, which is the point.

### Results by training run

Pass rates are percentages. The run 4 and paired base scores on the 153 and fresh seed 1 sets come from the same verifier job.

| Set | Historical base | Run 1 | Run 2 | Run 3 | Run 4 (submitted) | Run 4 paired base |
|---|---:|---:|---:|---:|---:|---:|
| 153 hand-written | 80.4 | 96.3 | 96.1 | 97.4 | 97.8 | 80.6 |
| Fresh seed 1 | 71.0 | 90.0 | 92.0 | 94.0 | 92.3 | 71.7 |
| Fresh seed 2 | 73.3 | 86.7 | 91.0 | | | |
| Fresh seed 3 | 74.3 | 94.7 | 93.0 | | | |
| OOD v1 | 70.0 | 81.3 | 85.1 | | | |
| OOD v2 | 64.2 | | 78.7 | 79.3 | | |
| OOD v3, original jobs | | | | 86.2 | 90.4 | |
| OOD v3, independent rerun | | | | 85.8 | 91.1 | |

Sources (files in `competition/duo-phone-tools/results/`):
- Base, run 3 on 153, fresh 1 and OOD v2 (base 64.2, run 3 79.1 in this job): `reproduce-run3/report.txt`. One job, same server, so base and run 3 are directly comparable. Earlier base runs of the 153 gave 79.9 to 80.8 (`hf-jobs-base-qwen3.5-4b/report.txt`, `hf-jobs-verify-a/report.txt`).
- Run 1 (checkpoint 930), independent rerun: `hf-jobs-verify-a/report.txt`. Base and run 1 on fresh seeds 2 and 3 (one job): `hf-jobs-general-full/fresh-seed2.txt`, `fresh-seed3.txt`.
- Run 2: 153 and fresh 1 to 3 from my own eval (`run2full-eval/report.txt`: 96.1, 92.0, 91.0, 93.0) and from an independent verifier run, `verify-run2/main/report.txt` (96.5, 92.7, 90.7, 93.0). On a fourth fresh seed used once (`verify-run2/fresh4-*/report.txt`): run 2 95.3, run 1 91.0.
- OOD v1: `ood-v1-scores/ood-report.txt`. OOD v2: `ood2-analysis/ood-report.txt`.

- Run 4 and its paired base on the 153 and fresh 1, and both OOD v3 comparisons. [Independent verification](results/verify-run4/README.md)

### Run 3 vs run 2 on OOD v2

The rule was to pick run 3 if it scored higher overall and no category fell by more than 5 points. Run 3 gained 0.7 points (95% CI [-3.3, +4.7]), winning 6 items and losing 5. Clarify gained 6.7 points and risky gained 10.0. Multi-step fell 5.0 points. [OOD v2 analysis](results/ood2-analysis/ood-summary.json)

### Run 4 vs run 3 on OOD v3

The [rule](ood/v3/selection.md) was set before scoring. Run 4 had to score higher overall on OOD v3. No category could fall by more than 5 points, and the IFEval drop against base had to be no worse than run 3's 5-point drop. In the original jobs, the largest category drop was 1.7 points on risky items. In the independent rerun every category matched or improved. Run 4's IFEval drop was 3 points. The paired 95% confidence intervals exclude zero in both comparisons. Each bootstrap resamples items after averaging each item's scores across its three seeds.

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

The table uses the verifier's item-level rescore for the original jobs because the original console reports round the per-seed percentages before averaging. [Run 3 original scoring](results/ood3-run3/report.txt) [Run 4 original scoring](results/ood3-run4/report.txt) [Independent rescore and rerun](results/verify-run4/README.md)

### General check

I ran a short general set on the base and on each adapter (`general_job.sh`, `duo_phone_tools/general.py`; tables in `results/general-run3.md` and `results/general-run2full.md`). IFEval strict prompt (n 200), MMLU-Pro (n 500), GSM8K (n 300), BFCL v3 simple and multiple (n 200). Each model is compared with a base run in the same job.

| Benchmark | Run 2 minus base [95% CI] | Run 3 minus base [95% CI] | Run 4 minus base [95% CI] |
|---|---|---|---|
| IFEval | -4.0 [-8.5, +0.5] | -5.0 [-11.0, +0.5] | -3.0 [-8.0, +2.0] |
| MMLU-Pro | -0.4 [-3.2, +2.4] | +1.6 [-1.2, +4.4] | +2.6 [-0.4, +5.6] |
| GSM8K | -1.7 [-4.3, +0.7] | +1.0 [-1.7, +4.0] | -0.3 [-2.3, +1.7] |
| BFCL v3 | +3.0 [0.0, +6.5] | +3.0 [-0.5, +6.5] | +3.5 [+0.5, +7.0] |

Run 4's BFCL interval is above zero. The other run 4 intervals include zero. [Run 4 report](results/general-run4/general.md)

### Efficiency

I did not claim fewer tokens or fewer tool calls. For run 1 I measured tokens per answer and latency (`results/hf-jobs-general-full/efficiency.md`): the adapter answers a little longer than the base (72.6 vs 59.2 tokens per answer).

## Reproduce

On a machine with one Hopper or Blackwell GPU, inside the public Halo vLLM image `public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0`:

```bash
git clone <public fork> && cd halo
bash competition/duo-phone-tools/reproduce.sh /tmp/dpt-out
```

It scores the base and the run 4 adapter on the 153 items, OOD v3 and fresh seed 1, with 3 seeds each. It prints per-category tables. The staged model requires Hub authentication. The HF proof ran the default command in 8 min 52 s of GPU running time. [Proof results](results/reproduce-run4/README.md)

Train (one RTX PRO 6000, about 51 minutes), on HF Jobs with the dataset mounted at `/data`:

```bash
hf jobs run --flavor rtx-pro-6000 --timeout 3h --secrets HF_TOKEN \
  -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -e HF_HOME=/outputs/hf -e HALO_IN_CONTAINER=1 \
  -v competition/duo-phone-tools/train:/configs:ro \
  -v hf://datasets/eduardolopezamaya/duo-phone-tools-sft:/data:ro \
  -v hf://buckets/<your-bucket>:/outputs \
  public.ecr.aws/whitecircle/halo:blackwell-1.3.0 -- halo launch sft /configs/sft-run4.yaml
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
| HuggingFaceTB/smoltalk, subset smol-constraints | as published | 800 instruction-following rows (answers by Qwen2.5-72B-Instruct) | Apache-2.0 for the subset |
| Qwen/Qwen2.5-72B-Instruct | n/a (answers shipped inside smol-constraints) | answered the 800 rows | Qwen license |
| lm-evaluation-harness (IFEval checkers), MMLU-Pro, GSM8K, BFCL v3 | pip `lm_eval`, installed in the general check job | general check | see each project |
| Duo tool scripts (96 iPhone tools) | `tools/packages/`, from the Duo app's ToolCatalog | the tools the model calls and the eval runs | TODO owner decides (see notes) |
| Claude Code (claude-opus-5-5, claude-sonnet-5-5) | agent sessions | wrote the code in this folder; wrote the three OOD eval sets (not training data) | n/a |

## Platforms used

- **Hugging Face Jobs**, flavor `rtx-pro-6000`, ran training and evaluation. Run 4 training used 50 min 59 s. The original OOD v3 runs used 6 min 21 s for run 3 and 6 min 24 s for run 4. The general check used 13 min 20 s. The three verifier jobs used 20 min 35 s total. At USD 2.75/hour these jobs add about USD 4.47 to the run 3 package's prior estimate of about USD 18. The proof adds about USD 0.41. [Author job metadata](results/run4-jobs.json) [Verifier jobs](results/verify-run4/README.md) [Proof job](results/reproduce-run4/job.json)
- **Hugging Face Hub**: private model repo, private training and eval dataset repos, and a private bucket for checkpoints and eval transcripts.
- **AWS Bedrock** (us-east-1, Converse API): all synthetic data generation and teacher answers, with open-weight models only (GLM-5, DeepSeek V3.2, Kimi K2.5; gpt-oss-120b for a pilot). About USD 29.8 at list price, including USD 3.4 for run 4. [Run 4 spend](data_build/spend-run4.json)
- **Halo** (White Circle): SFT training and the public Halo vLLM image for eval.
- **Claude Code** (Anthropic): coding agent for the pipeline, the scorer and the eval harness, and the writer of the OOD eval items. No Claude output was used as training data.
- **GitHub** (private repo `loama/halo-private` while working, public fork at submission).

I did not use Modal, Baseten, Nebius, OpenRouter, Firecrawl, Lovable or White Circle's reward API.

## Limits

- A small, narrow eval. Scores on the 153 and on fresh sets are close to the ceiling that the scorer allows (an oracle policy scores 95.4 on the 153), so the selection uses OOD v3.
- The OOD sets were written by a Claude model and scored with my own scorer. No human review.
- The fake phone covers 96 tools, one clock, 18 places and invented contacts. Real use will meet cases it does not.
- The loop stops after 4 model turns.
- IFEval was 3 points lower than the base, with a confidence interval that includes zero. The adapter was not tested on long context, vision or safety.
- I trained one seed (3407) for run 4.
- Teacher quality: a conversation is kept when the scorer passes it, which checks behaviour and grounding, not wording quality. All scenarios were written by one model (GLM-5), so phrasing is less varied than human text.
- Not tested on a phone. A 3-bit quantised build of a different, earlier Duo model exists; it is not this adapter and is not part of this submission.
