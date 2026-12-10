# Duo Mac Tools: Gemma 4 E4B that knows when a Mac tool helps, in English and Spanish

Team lead: @loama. Track: ft-gemma. Base model: google/gemma-4-E4B-it. Trained with Halo SFT (Halo 1.3.0).

## What this is and why

Duo is a Mac assistant with 333 small built-in tools: convert a video, compress a PDF, set a timer, split a bill, unzip a download, force quit a frozen app. Most moments need none of them. The hard part is not running a tool, it is deciding: does running a tool do what the user asked, or should Duo just answer in words? When nobody asked, is the screen showing a task a tool would finish right now? An assistant that offers a pomodoro timer when you ask "any tips for staying focused?" is worse than one that offers nothing.

Duo makes this decision on the Mac, with a small local model, because it reads the screen. Gemma 4 E4B is already Duo's default local model (about 5 GB at 4 bits), so a better E4B ships directly. Given the moment (mode, language, time, app, window, screen text, recent activity, files, the user's words) and 8 candidate tools picked by BM25 from the catalog, the model answers with one JSON object: `{"tool","args","confirm","confidence"}` or `{"tool": null}`.

Base E4B picks the right tool when a tool is clearly wanted, but it offers tools nobody asked for (36 unwanted offers on 111 no-tool cases) and fills arguments the app cannot run (82% valid). We trained a LoRA with Halo SFT on 3,388 synthetic moments written by open-weight models, filtered by catalog checks and a second open model, plus 300 general instruction rows.

RESULTS_SUMMARY_PLACEHOLDER

## How this was made

Claude Code agents did the work: the code, the data pipeline, the training run and the evals. Eduardo, the team lead (@loama), directed them, set the rules and made the decisions. The agents were Claude Code sessions (claude-opus-5-5) on Anthropic subscriptions.

The training data has no Claude output. Every training case (the moment and its gold answer) was written by an open-weight model: GLM-5 (via OpenRouter, written for Duo's own w3 run), DeepSeek V3.2 and Kimi K2.5 (AWS Bedrock). A fourth open model, gpt-oss-120b (Bedrock), gave a second opinion used only to drop cases. The 300 general rows come from a published dataset (smoltalk). Duo's earlier tool-decision data also had 1,253 cases written by Claude Opus 5.5 and a mix of memory and looks rows written by Claude subagents; both were left out of this entry. Claude did write the 240 held-out eval cases (Duo's own eval from 2026-12-06), which are eval only and never trained on; the check slice and the fresh sets were written by no Claude model.

## Method

1. **Prompt contract.** `duo_mac_tools/toolcat.py` is the spec Duo's app mirrors (`ToolDecider`): the catalog's risk rule (10 risky tools that trash files or quit apps), BM25 candidates (k = 8, the gold tool put in when retrieval missed it, so the eval scores the decision and not the retriever), the system and user messages, the answer parser and the argument checks against each tool's manifest. The 333 manifests are frozen in `duo_mac_tools/catalog.json`; re-rendering the 316 eval prompts from it reproduces the saved prompts byte for byte.
2. **Data** (`data_build/`). Each writer call gets about a dozen catalog tools (every tool comes up in turn), a language and a mix of kinds (clear, offer, none, near-miss, lookalike, risky), and writes 12 cases. The writers see only the case-writing rules and their slice of tools, never an eval case. Filters, in order: catalog checks, confidence repair (a no-tool gold written as p(tool)), grounding (file arguments must appear in the moment), duplicates, overlap with every held-out set (240, 76, fresh seeds 101 to 103), and the second opinion: gpt-oss-120b answers the same prompt the student sees, and a case is dropped when the writer wants a tool and the verifier does not, or they want different tools. A no-tool gold is kept whatever the verifier says, since gpt-oss over-offers (6 unwanted offers on the 76). 339 of 3,759 cases were dropped by the verifier.
3. **Render check** (`train/check_render.py`, run in the Halo image). Halo's renderer, its eos resolution (`<eos>`, `<|tool_response>`, `<turn|>`) and its span bounds against the hub chat template with thinking off: 32 of 32 rows match byte for byte, the inference prompt is a prefix of the training text, and the trained tokens are exactly `<|turn>model\n` + the JSON answer + `<turn|>`.
4. **Training** (`train/sft-e4b-lora.yaml`). Halo 1.3.0 SFT, LoRA r 32 on the language model's attention and MLP projections (Halo excludes the vision and audio towers' clippable linears itself), lr 1e-4 cosine, 2 epochs, batch 8, seed 3407, completion-only loss on the answer. TRAINING_PLACEHOLDER
5. **Eval** (`duo_mac_tools/eval.py`). vLLM 0.32.0 in the public Halo image serves the base and the adapter side by side; prompts are rendered locally with the model's chat template (thinking off) and sent to `/v1/completions`. Greedy decoding, 3 request seeds (they differ only if the server is not deterministic). `score.py` judges each answer: decision accuracy is the headline (no tool when none is wanted, or the right tool with arguments the app would accept).

### A Halo issue we hit, and the workaround

Halo 1.3.0 builds Gemma 4 with `sdpa` (its `sdpa_flex_sliding` path) and redirects any FlashAttention choice to it. That works for the 26B-A4B Halo documents, but E2B and E4B also carry an audio tower (`Gemma4AudioModel`), which transformers 5.24 refuses to build with sdpa: the load fails before training starts. `attn_implementation: eager` passes through Halo unchanged and loads; at our lengths (about 1,000 tokens) eager costs little (1.5 s per step of 8 rows on one RTX PRO 6000). No Halo code was changed.

## Data

DATA_TABLE_PLACEHOLDER

## Evaluation

EVAL_PLACEHOLDER

## Reproduce

```bash
bash competition/duo-mac-tools/reproduce.sh /tmp/dmt-out
```

One GPU (measured on an RTX PRO 6000), in the public image `halo:vllm-0.32.0-1.3.0`, a few minutes. It scores the base and the adapter, 3 seeds, on the 240, the 76 and fresh seed 101. Training: `halo launch sft competition/duo-mac-tools/train/sft-e4b-lora.yaml` with the dataset at `/data/train.jsonl` (HF Jobs command in `train/run1_launch.sh`). The general check: `general_job.sh` (IFEval, MMLU-Pro, GSM8K, BFCL v3, fresh seeds 102 and 103). Data: `data_build/gen_rows.py`, `verify.py`, `build_rows.py` (needs Bedrock access; the built rows are in the dataset repo).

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

PLATFORMS_PLACEHOLDER

## Limits

LIMITS_PLACEHOLDER
