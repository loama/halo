# Duo Mac Tools: Gemma 4 E4B that knows when a Mac tool helps, in English and Spanish

Team lead: @loama. Track: ft-gemma. Base model: google/gemma-4-E4B-it. Trained with Halo SFT (Halo 1.3.0).

## What this is and why

This model decides whether Duo should offer one of its 333 Mac tools right now, which one and with what inputs, or nothing. My other entry (Duo Phone Tools, Qwen3.5 4B) solves a different problem: calling the right iPhone tool correctly once the user has asked for something. I entered solo; the work was done by Claude Code agents I directed.

Duo is a Mac assistant with 333 small built-in tools: convert a video, compress a PDF, set a timer, split a bill, unzip a download, force quit a frozen app. Most moments need none of them. The hard part is not running a tool, it is deciding: does running a tool do what the user asked, or should Duo just answer in words? When nobody asked, is the screen showing a task a tool would finish right now? An assistant that offers a pomodoro timer when you ask "any tips for staying focused?" is worse than one that offers nothing.

Duo makes this decision on the Mac, with a small local model, because it reads the screen. Gemma 4 E4B is already Duo's default local model (about 5 GB at 4 bits), so a better E4B ships directly. Given the moment (mode, language, time, app, window, screen text, recent activity, files, the user's words) and 8 candidate tools picked by BM25 from the catalog, the model answers with one JSON object: `{"tool","args","confirm","confidence"}` or `{"tool": null}`.

Base E4B picks the right tool when a tool is clearly wanted, but it offers tools nobody asked for (36 unwanted offers on 111 no-tool cases) and fills arguments the app cannot run (82% valid). I trained a LoRA with Halo SFT on 3,388 synthetic moments written by open-weight models, filtered by catalog checks and a second open model, plus 1,000 general instruction rows.

Result (run 2b, decision accuracy, base vs adapter, mean of 3 seeds, same job, `results/run2b/report.txt`):

| Set | Base | Adapter |
|---|---|---|
| 240 held-out cases (eval only, written by Claude) | 72.9 | **88.2** |
| 76-case check slice (templates and GLM-5, no Claude) | 75.0 | **89.5** |
| Fresh templates, seed 101 (new, never seen) | 76.0 | **95.0** |
| Fresh templates, seeds 102 and 103 (selection job) | 82.3 / 75.3 | 89.0 / 97.0 |
| Unwanted offers on the 240's 111 no-tool cases | 36 | 10 |
| Arguments the app accepts (of tools chosen, 240) | 0.82 | 1.00 |

General check against the base, same server (`results/general-run2b/general.md`): IFEval strict prompt -4.0 [-9.5, +1.5] (and -7.0 [-13.0, -1.0] in the selection job's own base run), MMLU-Pro 0.0, GSM8K -0.3, BFCL v3 simple and multiple +0.5.

## How this was made

Claude Code agents did the work: the code, the data pipeline, the training runs and the evals. Eduardo, the team lead (@loama), directed them, set the rules and made the decisions. The agents were Claude Code sessions (claude-opus-5-5) on Anthropic subscriptions.

The training data has no Claude output. Every training case (the moment and its gold answer) was written by an open-weight model: GLM-5 (via OpenRouter, written for Duo's own w3 run), DeepSeek V3.2 and Kimi K2.5 (AWS Bedrock). A fourth open model, gpt-oss-120b (Bedrock), gave a second opinion used only to drop cases. The 300 general rows come from a published dataset (smoltalk). Duo's earlier tool-decision data also had 1,253 cases written by Claude Opus 5.5 and a mix of memory and looks rows written by Claude subagents; both were left out of this entry. Claude did write the 240 held-out eval cases (Duo's own eval from 2026-12-06), which are eval only and never trained on; the check slice and the fresh sets were written by no Claude model.

## Method

1. **Prompt contract.** `duo_mac_tools/toolcat.py` is the spec Duo's app mirrors (`ToolDecider`): the catalog's risk rule (10 risky tools that trash files or quit apps), BM25 candidates (k = 8, the gold tool put in when retrieval missed it, so the eval scores the decision and not the retriever), the system and user messages, the answer parser and the argument checks against each tool's manifest. The 333 manifests are frozen in `duo_mac_tools/catalog.json`; re-rendering the 316 eval prompts from it reproduces the saved prompts byte for byte.
2. **Data** (`data_build/`). Each writer call gets about a dozen catalog tools (every tool comes up in turn), a language and a mix of kinds (clear, offer, none, near-miss, lookalike, risky), and writes 12 cases. The writers see only the case-writing rules and their slice of tools, never an eval case. Filters, in order: catalog checks, confidence repair (a no-tool gold written as p(tool)), grounding (file arguments must appear in the moment), duplicates, overlap with every held-out set (240, 76, fresh seeds 101 to 103), and the second opinion: gpt-oss-120b answers the same prompt the student sees, and a case is dropped when the writer wants a tool and the verifier does not, or they want different tools. A no-tool gold is kept whatever the verifier says, since gpt-oss over-offers (6 unwanted offers on the 76). 339 of 3,759 cases were dropped by the verifier.
3. **Render check** (`train/check_render.py`, run in the Halo image). Halo's renderer, its eos resolution (`<eos>`, `<|tool_response>`, `<turn|>`) and its span bounds against the hub chat template with thinking off: 32 of 32 rows match byte for byte, the inference prompt is a prefix of the training text, and the trained tokens are exactly `<|turn>model\n` + the JSON answer + `<turn|>`.
4. **Training** (`train/sft-run2b.yaml`). Halo 1.3.0 SFT, LoRA r 32 on the language model's attention and MLP projections (Halo excludes the vision and audio towers' clippable linears itself), lr 5e-5 cosine, 2 epochs, batch 8, seed 3407, completion-only loss on the answer. 1,076 steps, 26 minutes on one RTX PRO 6000 (HF Jobs); final train loss 0.07.

### How I got to run 2b

| Run | Rows | lr | Fresh 102 / 103 | IFEval delta | Note |
|---|---|---|---|---|---|
| run 1 | 3,388 tool + 300 smoltalk | 1e-4 | 91.7 / 94.3 | -11.0 [-17.0, -5.5] | 240: 90.1, 76: 90.8; too large an IFEval drop |
| run 1, epoch 1 | same | 1e-4 | fresh 101: 91.0 | -11.5 | no help |
| run 2a | 3,388 tool + 1,000 smoltalk | 1e-4 | 91.0 / 95.0 | -15.0 | more general rows alone did not help |
| **run 2b** | 3,388 tool + 1,000 smoltalk | **5e-5** | 89.0 / 97.0 | -7.0, then -4.0 in the final job | **chosen** |
| run 2b, epoch 1 | same | 5e-5 | 88.0 / 96.7 | -9.0 | |

The choice was made on fresh seeds 102 and 103 and IFEval only, never on the 240. The rule, set before scoring: IFEval within 5 points of the base and fresh-set accuracy at the level of run 1. Run 2b is the only one near the IFEval bound; its two IFEval readings (-7.0 and -4.0, each against a base run of its own job) straddle it. Run 1 scores higher on the 240 (90.1 against 88.2) at a much larger general cost.
5. **Eval** (`duo_mac_tools/eval.py`). vLLM 0.32.0 in the public Halo image serves the base and the adapter side by side; prompts are rendered locally with the model's chat template (thinking off) and sent to `/v1/completions`. Greedy decoding, 3 request seeds (they differ only if the server is not deterministic). `score.py` judges each answer: decision accuracy is the headline (no tool when none is wanted, or the right tool with arguments the app would accept).

### A Halo issue I hit, and the workaround

Halo 1.3.0 builds Gemma 4 with `sdpa` (its `sdpa_flex_sliding` path) and redirects any FlashAttention choice to it. That works for the 26B-A4B Halo documents, but E2B and E4B also carry an audio tower (`Gemma4AudioModel`), which transformers 5.24 refuses to build with sdpa: the load fails before training starts. `attn_implementation: eager` passes through Halo unchanged and loads; at my lengths (about 1,000 tokens) eager costs little (1.5 s per step of 8 rows on one RTX PRO 6000). No Halo code was changed.

## Data

| Writer | Raw cases | Dropped by the verifier | Other drops | Kept |
|---|---|---|---|---|
| GLM-5 (OpenRouter) | 1,259 | 114 | 10 | 1,135 |
| DeepSeek V3.2 (Bedrock) | 1,248 | 118 | 4 | 1,126 |
| Kimi K2.5 (Bedrock) | 1,252 | 107 | 18 | 1,127 |
| smoltalk smol-constraints | | | | 1,000 |

3,388 tool rows: 1,699 want a tool, 1,689 do not; 1,150 in Spanish; 722 in offer mode; kinds: none 999, clear 847, near-miss 658, offer 473, lookalike 268, risky 143. Per-step counts in `data_build/stats/train-if1000-stats.json`. The verifier was picked on the 76-case check slice (`data_build/stats/verifier-*-check.jsonl`): gpt-oss-120b 0.895 decision accuracy, Qwen3-Next-80B 0.697. New Bedrock cases cost about 0.05 USD per 100.

## Evaluation

All numbers are decision accuracy in percent, greedy, mean of 3 request seeds (the seeds agree within one case), base and adapter served by one vLLM 0.32.0 server in the same job.

### By kind, 240 held-out cases (run 2b)

| Kind | n | Base | Adapter |
|---|---|---|---|
| clear (a tool is clearly wanted) | 59 | 86.4 | 85.8 |
| lookalike (similar tools, one fits) | 20 | 65.0 | 85.0 |
| near-miss (a tool's topic, no tool wanted) | 20 | 85.0 | 100.0 |
| none | 84 | 65.5 | 90.5 |
| offer (offer mode, a tool worth offering) | 35 | 62.9 | 82.9 |
| risky | 22 | 77.3 | 86.4 |
| English / Spanish | 135 / 105 | 72.6 / 73.3 | 90.4 / 85.4 |
| request / offer mode | 146 / 94 | 80.8 / 60.6 | 91.6 / 83.0 |

The gain comes from not offering tools nobody needs (none 65.5 to 90.5, near-miss 85.0 to 100.0), from arguments the app can run (0.82 to 1.00 valid, 0.76 to 0.94 matching the gold values) and from telling lookalikes apart. Recall drops from 0.98 to 0.88: the adapter is more conservative, which Duo's rule prefers ("an unwanted offer is worse than a missed one"). Clear requests stay level.

For reference, Duo's own Qwen3.5-4B student trained on Claude-written rows (not this entry, not Halo) reaches 0.958 on the 240; trained on GLM-5 rows only it reached 0.871.

### Independent rerun and a stricter overlap check

A second agent that did not build the model reran the eval on the published adapter (branch `verify-mac`, `verification/README.md`): 240 held-out 73.2 to 88.2, check-76 75.0 to 89.9, and a new fresh seed 104 that nobody had used, 81.0 to 93.0 (3 seeds each).

My overlap filter (exact and word-set Jaccard) finds no training prompt near any eval case. A stricter check (difflib ratio 0.85 or more on the user turn) flags a few eval cases with a similar training prompt: 4 of the 240, 5 of the 76 and 4 of fresh seed 104. Scores with and without those cases (verifier job, 3 seeds, `results/near-dup-rescore/report.txt`):

| Set | Base, all | Base, without flagged | Adapter, all | Adapter, without flagged |
|---|---|---|---|---|
| 240 held-out | 73.2 | 73.2 (236) | 88.2 | 88.4 (236) |
| check-76 | 75.0 | 74.6 (71) | 89.9 | 90.6 (71) |
| fresh seed 104 | 81.0 | 80.2 (96) | 93.0 | 93.8 (96) |

The gain does not come from those cases.

### General check (run 2b, `results/general-run2b/`)

| Benchmark | n | Base | Adapter | Delta [95% CI] |
|---|---|---|---|---|
| IFEval, strict prompt | 200 | 84.5 | 80.5 | -4.0 [-9.5, +1.5] |
| MMLU-Pro (zero-shot CoT) | 500 | 63.6 | 63.6 | 0.0 [-2.8, +2.8] |
| GSM8K | 300 | 90.0 | 89.7 | -0.3 [-2.7, +2.0] |
| BFCL v3 simple and multiple | 200 | 95.0 | 95.5 | +0.5 [-2.0, +3.0] |

Paired bootstrap over items. The selection job measured IFEval at 86.5 to 79.5 (-7.0 [-13.0, -1.0]) on the same 200 prompts; the base's own score moved by 2 points between the two jobs, so the IFEval cost is between about 4 and 7 points.

## Reproduce

```bash
bash competition/duo-mac-tools/reproduce.sh /tmp/dmt-out
```

One GPU (measured on an RTX PRO 6000), in the public image `halo:vllm-0.32.0-1.3.0`, a few minutes. It scores the base and the adapter, 3 seeds, on the 240, the 76 and fresh seed 101. Training: `halo launch sft competition/duo-mac-tools/train/sft-run2b.yaml` with the dataset repo mounted at `/data` (`train-if1000.jsonl`; HF Jobs command in `train/run2_launch.sh`). The general check: `general_job.sh` (IFEval, MMLU-Pro, GSM8K, BFCL v3, fresh seeds 102 and 103). Data: `data_build/gen_rows.py`, `verify.py`, `build_rows.py` (needs Bedrock access; the built rows are in the dataset repo).

## Third-party materials

| What | Version or id | Use | License |
|---|---|---|---|
| Halo (whitehalo) | 1.3.0, base commit `85b2d5569cf63d621ebe72243f0675e353854675`; image `halo:blackwell-1.3.0` | training | Apache-2.0 |
| vLLM | image `halo:vllm-0.32.0-1.3.0` (vLLM 0.32.0) | eval serving | Apache-2.0 |
| google/gemma-4-E4B-it | Hub revision 4ecc2ba6 (Dec 2026) | base model | Apache-2.0 (Gemma 4 terms) |
| zai-org/GLM-5 (OpenRouter `z-ai/glm-5`) | OpenRouter, 2026-12-06 | wrote 1,259 cases | MIT |
| deepseek-ai/DeepSeek-V3.2 (Bedrock `deepseek.v3.2`) | Bedrock us-east-1 | wrote 1,248 cases | MIT |
| moonshotai/Kimi-K2.5 (Bedrock `moonshotai.kimi-k2.5`) | Bedrock us-east-1 | wrote 1,252 cases | modified MIT |
| openai/gpt-oss-120b (Bedrock `openai.gpt-oss-120b-1:0`) | Bedrock us-east-1 | second opinion (filter only, no text in the data) | Apache-2.0 |
| HuggingFaceTB/smoltalk, subset smol-constraints | as published | 300 instruction-following rows (answers by Qwen2.5-72B-Instruct) | Apache-2.0 |
| lm-evaluation-harness (IFEval checkers), MMLU-Pro, GSM8K, BFCL v3 | pip `lm_eval` in the general job | general check | see each project |
| Duo tool catalog (333 manifests) | frozen in `duo_mac_tools/catalog.json`, from the Duo app's ToolCatalog | the tools, inputs and risk flags | TODO owner decides |
| Claude Code (claude-opus-5-5) | agent sessions | wrote the code in this folder; Claude Opus 5.5 wrote the 240 eval cases (eval only) | n/a |

## Platforms used

- **Hugging Face Jobs**, flavor `rtx-pro-6000` (1 GPU): all training and evaluation, 19 jobs on 2026-12-10 (two cancelled within a minute), about 160 GPU minutes: three training runs (21 to 26 minutes each), three smoke runs and eleven eval and general-check jobs. About 7.4 USD at the listed 2.75 USD per hour.
- **Hugging Face Hub**: private model repo, private training and eval dataset repos, a private storage bucket for checkpoints and transcripts (public at submission).
- **AWS Bedrock** (us-east-1, Converse API, open-weight models only): DeepSeek V3.2 and Kimi K2.5 wrote 2,500 cases (1.55 USD), gpt-oss-120b gave the second opinion (1.04 USD); 2.65 USD in total at list prices.
- **OpenRouter**: GLM-5 wrote 1,259 cases for Duo's w3 run on 2026-12-06 (about 1.09 USD); reused here.
- **Halo** (White Circle): SFT training and the public Halo vLLM image for eval.
- **Claude Code** (Anthropic): coding agent for everything in this folder. No Claude output is in the training data.
- **GitHub**: private repo `loama/halo-private` while working, public fork at submission.

## Limits

- IFEval drops 4 to 7 points against the base; one of the two readings is outside the 95% interval of no change.
- The 240 held-out cases were written by a Claude model (eval only); the check slice and fresh sets are templates and GLM-5. Fresh templates come from 20 families, so they are easier and less varied than real moments. No human review of any set.
- Recall on wanted tools drops (0.98 to 0.88 on the 240): the adapter misses some offers the base would make.
- One decision per moment from 8 candidates; the retriever is not trained. Scores are on vLLM in bf16; a 4-bit Mac build was not measured here.
- One training seed per run (3407). Three runs were compared; the pick used fresh seeds and IFEval only.
- Training data is synthetic and written by three open models; the verifier only checks the decision, not wording.
