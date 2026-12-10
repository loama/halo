---
license: cc-by-4.0
language: [en, es]
pretty_name: Duo Phone Tools SFT
task_categories: [text-generation]
tags: [tool-use, function-calling, sft, halo, qwen3.5, synthetic]
configs:
- config_name: default
  data_files:
  - split: train
    path: train.jsonl
- config_name: run2
  data_files:
  - split: train
    path: train-run2.jsonl
- config_name: run3
  data_files:
  - split: train
    path: train-run3.jsonl
- config_name: run4
  data_files:
  - split: train
    path: train-run4.jsonl
---
# Duo Phone Tools SFT

**Training data for the WhiteCircle Halo competition, track ft-hf.** The model trained on it, with Halo SFT (Halo 1.3.0), is
[eduardolopezamaya/duo-phone-tools-qwen3.5-4b-lora](https://huggingface.co/eduardolopezamaya/duo-phone-tools-qwen3.5-4b-lora) (LoRA on Qwen/Qwen3.5-4B).
The submitted model uses config `run4`. Eval items are in [eduardolopezamaya/duo-phone-tools-eval](https://huggingface.co/datasets/eduardolopezamaya/duo-phone-tools-eval) and are not in any file here.
Writeup: TODO public URL. Code that made the data: TODO public fork, `competition/duo-phone-tools/data_build/`. Private until the final submission.

## Configs, rows and sources

Each row is one assistant message to train on: `id, messages, tools, task, step, lang, teacher, writer`. Every config contains the one before it.

| Config (file) | Rows | What is added |
|---|---|---|
| `default` (`train.jsonl`) | 3,791 | run 1 core: single, multi_step, risky, clarify, errors, no_tool |
| `run2` (`train-run2.jsonl`) | 5,791 | + 1,600 multi-step rows + 400 instruction-following rows |
| `run3` (`train-run3.jsonl`) | 6,544 | + 753 clarify rows (606 clarify, 147 clarify contrast) |
| `run4` (`train-run4.jsonl`) | 7,378 | + 434 tool rows (multi-step 162, no_tool 122, error 80, single 70) + 400 instruction-following rows |

Who made each part (the `writer` and `teacher` columns; ids of Bedrock models in the table below):

| Part | Rows | Scenarios and user turns by | Assistant turns by |
|---|---|---|---|
| run 1 core | 3,791 | Z.AI GLM-5 | DeepSeek V3.2 3,195; GLM-5 471; Kimi K2.5 125 |
| multi-step (run 2) | 1,600 | GLM-5 | DeepSeek V3.2 1,258; GLM-5 342 |
| instruction following (run 2) | 400 | HuggingFaceTB/smoltalk subset `smol-constraints`, used as published | Qwen2.5-72B-Instruct (as published in that dataset) |
| clarify (run 3) | 753 | GLM-5 | DeepSeek V3.2 736; Kimi K2.5 10; GLM-5 7 |
| tool rows (run 4) | 434 | GLM-5 | DeepSeek V3.2 376; GLM-5 53; Kimi K2.5 5 |
| instruction following (run 4) | 400 | HuggingFaceTB/smoltalk subset `smol-constraints`, used as published (prompts not in run 3) | Qwen2.5-72B-Instruct (as published in that dataset) |

Total for `run3`: DeepSeek V3.2 5,189; GLM-5 820; Qwen2.5-72B-Instruct 400; Kimi K2.5 135. English 3,492, Spanish 3,052. Tasks: multi 2,325, single 1,689, clarify 841, risky 613, if 400, no_tool 328, error 201, clarify_contrast 147.

| Answer teacher | Run 3 | Added in run 4 | Run 4 total |
|---|---:|---:|---:|
| DeepSeek V3.2 | 5,189 | 376 | 5,565 |
| GLM-5 | 820 | 53 | 873 |
| Kimi K2.5 | 135 | 5 | 140 |
| Qwen2.5-72B-Instruct (smol-constraints) | 400 | 400 | 800 |
| Total | 6,544 | 834 | 7,378 |

The tool results inside the conversations come from running the real tool scripts on a scripted fake iPhone (deterministic code, no model). A judge model (GLM-5 or DeepSeek V3.2) was used only to check the one-question rule on clarify turns during generation; it wrote no row.

**Source check.** All Bedrock models are open-weight models called through AWS Bedrock (us-east-1, Converse API): `zai.glm-5`, `deepseek.v3.2`, `moonshotai.kimi-k2.5` (`openai.gpt-oss-120b-1:0` was used in a pilot only, no rows). No Claude output was used to make the training files. Claude sessions wrote the three OOD sets for the separate eval repo.

`train.jsonl` is 3,791 rows: the first build gave 3,812; 21 rows were removed because 5 matched exactly and 16 nearly matched user turns of the fresh seed 1 eval items (`train-overlap-fresh.json`).
Overlap of the run 3 rows with the 153 eval items, fresh seeds 1 to 4 and OOD v1: 0 near duplicates (`overlap2-newrows` files and the code repo).


Training data for "Duo Phone Tools 4B" (Qwen3.5-4B LoRA, Halo SFT, track ft-hf). It teaches a small model to drive 96 iPhone tools:
call the right one with the right arguments, ask before sending, calling, sharing or deleting, ask when something is missing, answer
without a tool when none is needed, and say plainly when a tool fails.

**No Claude output is in the data, and none was used to make it.** Scenarios, user turns, traces and fixes come from open-weight models on AWS Bedrock
(Z.AI GLM-5 wrote the scenarios; DeepSeek V3.2, GLM-5 and Kimi K2.5 answered them) or from deterministic code (the mock phone, the scorer,
the converter). Nothing from the earlier r2/r3 data was reused.

## Result

| | |
|---|---|
| Rows (one per assistant message to train on) | **3,812** (r3's tool rows: 2,408) |
| Conversations kept | 2,405 of 2,872 scenarios (83.7%) |
| Execution and validity pass rate | DeepSeek V3.2 alone 70.8% (2,033/2,872); GLM-5 retry fixed 303 of 839; Kimi K2.5 retry fixed 69 of 536. Over all 4,247 attempts: 56.6% |
| Overlap with the 153 eval items | **0 exact, 0 near** (0 of 3,812 rows) |
| Render check (Qwen/Qwen3.5-4B template, `tools=`, `enable_thinking=False`) | **3,812 of 3,812 rows byte-identical** to `fmt.py`'s rendering; 5 saved in `build/halo_rows-render-check.json` |
| Teacher spend (estimated from tokens x list prices, `spend.json`) | **9.0 USD** (cap 45) |

Rows by category: single 1,702 | multi_step 725 | risky 618 | clarify 235 | errors 204 | no_tool 328. Languages: en 1,961, es 1,851.
Steps: call 1,658, text 2,154. Teachers: deepseek.v3.2 3,212 rows, zai.glm-5 475, moonshotai.kimi-k2.5 125.
(Single was down-sampled from 2,802 rows to keep the r3 mix; `--max-single 1700`.)

### Pilot (30 scenarios, same set per model)
deepseek.v3.2 22/30, zai.glm-5 20/30, moonshotai.kimi-k2.5 18/30, openai.gpt-oss-120b 15/30. DeepSeek V3.2 was best on execution and on risky/clarify, so it is the primary teacher.

### Scenarios per kind that no teacher solved (`build/unsolved.jsonl`, not trained)
single 180/1578, clarify 88/166, risky 107/328, multi 85/360, errors 7/111, no_tool 0/329. Clarify and risky are where open teachers most often call
instead of asking, or ask again after a "yes". These are reported, not hidden: the model learns them only from the cases that passed.

## Drop reasons (record level, 4,247 attempts)
- failed the execution or validity check: 1,842 (wrong or missing tool, schema-invalid call, called a risky tool before the user said yes,
  no question when one was needed, answer not grounded in the result, a number that is not in the request or result)
- eval overlap on a user turn (`overlap.py`): 0 records (21 scenarios were dropped before any teacher call, see `build/scenarios-overlap.json`; 62 more were dropped by `gen_scenarios.py` itself)
- scenario already answered by an earlier teacher: not counted as a loss (retry runs only touch failed scenarios)
- duplicate rows: 35
- single down-sample: 1,100 rows

## What the checks are (same as r3)
Every call runs the tool's real `main.js` on a scripted fake iPhone (`mock_exec.py` + `phone_shim.js`, fixed clock Sat 5 Dec 2026 10:30 Madrid) and the
result goes back as a `tool` message (`loop.py`, up to 4 turns). `scorer.py` then checks tool choice, argument schema and values, behaviour
(clarify and risky: a question and no forbidden call first; then the follow-up "yes" or "no, wait"), and grounding. A conversation is kept only if every turn passes.
Each turn offers 8 tools: the right ones plus same-category distractors.

Shim fix before generating: `notify.cancel` returns `{found, cancelled, declined}` and asks first, as `ToolPrimitivesPhone.swift` does on main.
Tool packages come from `ToolCatalog/packages` on main (plus `packages-ios` for `number_to_words`); `tools.json` is rebuilt from them and is unchanged.

## Files
- `build/halo_rows.jsonl`: the dataset. Row = `id, messages, tools, task, step, lang, teacher, writer`. `messages` are OpenAI roles; assistant
  `tool_calls` are `{type: function, function: {name, arguments}}` with `arguments` as JSON text; `tool` messages carry the result. The last message is the
  assistant turn to train on. `tools` is the 8 offered tools as a JSON string of function schemas (a string because parameter names differ per tool, so a
  JSON column would not share one Arrow type; Halo's `tools_field` parses it, and `arguments` text is parsed to a mapping as Halo does for Qwen3.5).
  Halo config: `conversation_field: messages`, `tools_field: tools`, `train_on_last_assistant_only: true`.
- `build/scenarios*.jsonl`, `build/traces-*.jsonl`, `build/pilot-*`: scenarios, full traces with scores, pilot runs. `build/unsolved.jsonl`.
- `build/halo_rows-overlap.json`, `-stats.json`, `-render-check.json`; `spend.json`.
- Code: `gen_scenarios.py`, `gen_traces.py`, `teachers.py` (Bedrock Converse, open models only), `overlap.py`, `to_halo.py`, plus the r3 modules `mock_exec.py`, `loop.py`, `fmt.py`, `scorer.py`, `tools_ios.py`, `build_eval.py`, `eval_items.py`.

## Reproduce
```
export TOOL_PACKAGES=<ToolCatalog/packages>:<ToolCatalog/packages-ios>   # main
export EVAL_FILE=../eval/tool_eval.jsonl                                # the 153 eval items; FRESH_FILE=<gen_fresh output> adds fresh items
python gen_scenarios.py --scale 1.8 --out build/scenarios.jsonl          # glm-5 on Bedrock
python overlap.py scenarios build/scenarios.jsonl --filter build/scenarios-clean.jsonl
python gen_traces.py --plan single=v3.2,multi=v3.2,clarify=v3.2,risky=v3.2,no_tool=v3.2,error=v3.2 --scenarios build/scenarios-clean.jsonl --out traces-v3.2.jsonl
python gen_traces.py --plan <same with glm-5>   --retry-of traces-v3.2.jsonl --out traces-glm-5.jsonl ...
python gen_traces.py --plan <same with kimi-k2.5> --retry-of traces-v3.2.jsonl,traces-glm-5.jsonl --out traces-kimi-k2.5.jsonl ...
python to_halo.py build/halo_rows.jsonl --traces traces-v3.2.jsonl,traces-glm-5.jsonl,traces-kimi-k2.5.jsonl --max-single 1700
python overlap.py rows build/halo_rows.jsonl
```
Needs boto3 and transformers; AWS credentials with Bedrock access (us-east-1); macOS `jsc` for the mock phone until the node executor lands.

## Known limits
- Teacher output is not perfect even when checked: the scorer verifies behaviour and grounding, not wording quality.
- The scenarios were all written by one model (GLM-5), so phrasing is less varied than human text. The eval is hand-written.
- Fresh items from `gen_fresh.py` were not available yet; the overlap check used the 153 eval items and `eval_items.py`. Re-run `overlap.py` with `FRESH_FILE` when they exist.
- Spend is an estimate from list prices, not an AWS bill.


## Teachers and versions
Bedrock model ids, us-east-1, Converse API, temperature 0.3 for traces and 0.7 for scenarios: `zai.glm-5` (scenario writer and retry teacher),
`deepseek.v3.2` (primary teacher), `moonshotai.kimi-k2.5` (second retry), `openai.gpt-oss-120b-1:0` (pilot only, no rows). All open-weight models.

## License
Data: CC BY 4.0 (owner to confirm before it is made public). Teacher licenses: GLM-5 and DeepSeek V3.2 are MIT; Kimi K2.5 is a modified MIT license (attribution clause for very large commercial products); the 800 `smol-constraints` rows in run 4 are Apache-2.0 as published by HuggingFaceTB, with answers generated by Qwen2.5-72B-Instruct (Qwen license). The base model Qwen/Qwen3.5-4B is Apache-2.0. Code: see the repository.
The tool descriptions in `tools.json` come from the Duo tool manifests.

Code, scenarios, traces and the full README: `loama/halo-private`, branch `ft-hf-duo-phone-tools-data`, `competition/duo-phone-tools/data/`.

## Run 2: `train-run2.jsonl` (5,791 rows)
`train.jsonl` (run 1, 3,791 rows) is unchanged. `train-run2.jsonl` = those 3,791 rows + **1,600 new multi-step rows** + **400 instruction-following rows** (`train-run2-if.jsonl`, for ablation). `train-run2-multi.jsonl` is the same without the IF rows (5,391) (`task: multi`, ids `m2-NNNN-k`), aimed at run 1's weak spot
(`call, result, call, answer` chains: 81.7 on the 153 items, 76.9 on fresh).
- Why run 1 failed there: it stops after the first call and asks "should I set that up?" for a step the user already asked for; it computes a number itself instead of using the result of the next tool (tip_split's 10.65 each vs its own 9.26); its final answer drops the place or name the result gave; it passes the user's word ("biblioteca") instead of the resolved place.
- New scenarios (GLM-5, `gen_multi2.py`): 596 two-tool chains, 300 three-tool chains, 240 chains ending in a risky tool (lookups run, then ask, then call after "yes", or stop after "no"), 90 conditional chains (fixtures make the condition true or false), 99 partial failures (a permission is off for step 1 or later). English and Spanish.
- Kept only if the trace passes the mock phone and the scorer, and: the calls are exactly the chain in order, the answer is grounded in the results, no closing question after the work is done, a risky last step is confirmed first, the user's values reach the arguments.
- Teachers (open weights, Bedrock): DeepSeek V3.2 first (with a multi-step addendum in the teacher prompt only; rows carry the normal system prompt), GLM-5 retry (2 attempts, temperature 0.7). 776 of 1,324 scenarios kept (58.6%), 29% of 2,642 attempts; the 2,516 rows from them were capped to 1,600 (all conditional and failure rows kept, rest by hash).
- Rows by kind: plain 2-tool 573, plain 3-tool 383, risky last 381, conditional 191, failures 72. Chain length 2: 1,090, 3: 510. Teachers: v3.2 1,258, glm-5 342. en 745, es 855.
- Overlap of the new rows with the 153 eval items and fresh-seed1/2/3: 0 near (Jaccard >= 0.5 and difflib), 0 exact except bare confirmations ("yes please", "go ahead", "si", "adelante"), which are skipped by `overlap.py` and are in run 1 too. `train-run2-overlap2-newrows.txt` is the independent `overlap2.py` output.
- Render check (Qwen3.5-4B template): 2,516 of 2,516 candidate rows byte-identical to `fmt.py`, 20 saved examples in the repo.
- Estimated Bedrock spend for run 2 data: 11.0 USD (cap 13), from tokens x list prices.
Still no Claude output anywhere. Private.

### Instruction-following mix (`train-run2-if.jsonl`, 400 rows, task `if`)
Run 1 dropped IFEval from 84 to 80, so run 2 adds plain constraint-following chat. Source: `HuggingFaceTB/smoltalk`, config `smol-constraints` (36K samples, decontaminated against IFEval by its authors).
License: Apache 2.0 (smoltalk card: the new datasets Smol-Magpie-Ultra, Smol-constraints, Smol-rewrite, Smol-summarize are Apache 2.0). Generator: open-weight Qwen2.5-72B-Instruct, per the SmolLM2 / smoltalk release (the dataset card itself does not name the model for this subset; no Claude is named there).
Why not `allenai/tulu-3-sft-personas-instruction-following`: its card does not say which model wrote the responses, and the Tulu 3 persona data is known to use closed models, so it could not be shown to be Claude-free.
Selection: random (seed 9), single-turn, English, 40-900 char prompt, 20-1,800 char answer, no mention of Claude or Anthropic, no overlap with the eval items. Format: same system prompt as every row, 3 random offered tools in the `tools` column (the answer is plain text with no call), so the template and the render check are the same; 400 of 400 rendered with the Qwen3.5-4B template.

## Run 3: `train-run3.jsonl` (6,544 rows)
`train-run2.jsonl` (5,791 rows, unchanged) + **753 clarify rows** (`halo_rows_c3_sel.jsonl`, tasks `clarify` and `clarify_contrast`), aimed at asking one focused question when a required argument is missing or vague ("there", "her flat", which contact, which time or unit, data the user will paste later), and at NOT asking when everything is given, the chat already holds it, or a lookup tool can find it.
- Scenarios: GLM-5 (Bedrock), 37 tools with required arguments, en (US, UK, Indian, Australian, Irish) and es (Spain, Mexico, Argentina, Colombia, Chile). Traces: DeepSeek V3.2 (736 rows), GLM-5 (7), Kimi K2.5 (10); kept only if they pass the mock phone and the scorer, the question turn has no call at all, one question, and an open-weight judge says it asks for the missing required argument only. For part of the traces the teacher had an extra rule on required arguments (never guess; ask one question; look up or reuse when possible). That rule is NOT in the training prompt.
- Kinds (scenarios): ask 280 (question, then the call after the answer; high-risk tools add the confirm step and the "yes"), contrast 140 (all given, or the history / a lookup holds it: call directly). Rows: 606 clarify, 147 clarify_contrast; 420 call and 333 text; 398 en, 355 es. Plain answers after a tool result are dropped from these scenarios.
- Overlap of the new rows: 0 exact, 0 near vs the 153 eval items, fresh-seed1-4 and ood-v1 (`overlap.py`, and the independent `overlap2` run: only bare confirmations match exactly); OOD2 counts-only gate: PASS (0 exact, 0 near) on the new rows and on the whole file.
- Render check: 1,969 candidate rows byte-identical with the Qwen3.5-4B template; the 753 are a subset.
- Estimated Bedrock spend for run 3 data: about 6.5 USD, from tokens x list prices.

## Run 4: `train-run4.jsonl` (7,378 rows)
`train-run3.jsonl` (6,544 rows, unchanged) + **434 tool rows** (`halo_rows_r4_sel.jsonl`) + **400 instruction-following rows** (`halo_rows_if4.jsonl`), aimed at the weak spots of run 3 on the hidden OOD sets: multi-step requests, answering without a tool when a related tool is offered, plain single-tool asks in English with new phrasings, and tool errors. Clarify and risky rows are untouched.
- Tool rows by task: multi 162 (2 and 3 step chains, a few conditional and permission-denied chains; en 81, es 81), no_tool 122 (the topic tool and same-category tools are offered but the answer needs no phone data; en 71, es 51), error 80 (permission off, hardware missing, offline, nothing found; en 40, es 40), single 70 (en 56, es 14). 189 call rows and 245 text rows; en 248, es 186.
- Scenarios: GLM-5 (Bedrock), 1,292 kept after dropping any user text equal or near (trigram Jaccard >= 0.5) to a user turn of train-run3 or an earlier scenario file. Traces: DeepSeek V3.2 376 rows, GLM-5 53, Kimi K2.5 5, kept only when they pass the mock phone and the scorer, plus run 4 style checks (no question at the end of an answer, at most 3 sentences after a tool result, 4 for chains; errors: no repeated failing call). A teacher-only style note (not in the training prompt) was added on the second DeepSeek pass and the GLM-5 / Kimi retries.
- Instruction-following rows: the same filter and rendering as the run 2 rows (single turn, English, 40-900 char prompt, 20-1,800 char answer, no Claude or Anthropic mention), seed 19, prompts not already in train-run3.
- Overlap of the new rows: 0 exact, 0 near vs the 153 eval items, fresh seeds 1 to 4, OOD v1 (`overlap.py` and the independent `overlap2`), and the counts-only gates for OOD v1, v2 and v3: PASS on the new rows and on the whole file.
- Render check: all 1,193 candidate tool rows byte-identical to `fmt.py` with the Qwen3.5-4B template; 20 of the new rows sampled across tasks render correctly (`train-run4-render-check-20.json` in the code repo).
- Estimated Bedrock spend for run 4 data: about 3.4 USD, from tokens x list prices.
