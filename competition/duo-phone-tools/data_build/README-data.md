# Duo Phone Tools: training data (open teachers only)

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

## Run 3 (clarify rows)
`build/train-run3.jsonl` = `train-run2-with-if.jsonl` (5,791) + `build/halo_rows_c3_sel.jsonl` (753 rows: 606 clarify, 147 clarify_contrast). Writer `gen_clarify3.py` (GLM-5), tracer `gen_traces3.py`
(staged turns, one-question check, open-weight judge on the question, `--hint` = teacher-only rule on required arguments, not in the training prompt). Teachers: v3.2 736 rows, kimi-k2.5 10, glm-5 7.
Scenarios kept: ask 280 + contrast 140 (of 449 ask and 262 contrast/hist that passed). Yield: v3.2 ask 33%, contrast 53%, hist 54%; the hint raised retries of failed asks to 18%; GLM-5 and Kimi retries 9% and 10%.
Overlap: 0 exact, 0 near vs the 153, fresh 1-4 and ood-v1 (`overlap.py`, `build/overlap2-run3-newrows.txt`); OOD2 gate PASS. Spend 6.4 USD (`spend-run3.json`). Plain answers after a tool result were dropped from the clarify scenarios to keep the addition near the target size.

## Run 4

The training dataset on the Hub uses config `run4`. Its `train-run4.jsonl` contains 6,544 unchanged run 3 rows, 434 new tool rows and 400 more instruction-following rows. The new tool rows cover 162 multi-step, 122 no-tool, 80 error and 70 single-tool examples. DeepSeek V3.2 wrote 376, GLM-5 wrote 53, and Kimi K2.5 wrote 5. The instruction-following responses come from smoltalk's `smol-constraints` subset.

`gen_run4.py` writes scenarios. `gen_traces4.py` and `gen_traces_multi4.py` run the teachers. `r4filters.py` and `refilter.py` enforce the run 4 checks. `build_if4.py` selects 400 instruction-following rows at seed 19 from the smol-constraints parquet. `select_r4.py` takes `build/train-run3.jsonl`, `build/halo_rows_if4.jsonl`, and the rendered tool candidates `build/halo_rows_r4_all.jsonl`. It selects whole conversations and writes `build/train-run4.jsonl`. The inputs and generation records are in the private data branch at `3fb659bad476fb98cbe228a92e83e51fa5e64e6e`. The finished datasets are in the Hub repo.

The assembled file has SHA-256 `48d39c6519c1ea72a7ee4db563fc15e6b8ccf40a10c2116f253c5d92bca5fbf0`. It matches the Hub file.

`build/overlap2-run4-newrows.txt` and `build/overlap2-run4-if4.txt` report the checks on the two additions. The counts-only OOD gates passed on the full training file ([gate output](build/overlap-run4-ood.txt)). `build/train-run4-render-check-20.json` records the rendered sample. `spend-run4.json` records about USD 3.4 in estimated Bedrock charges.
