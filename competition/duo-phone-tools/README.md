# Duo Phone Tools eval

A tool-use eval for a small model that drives an iPhone: 153 hand-written items (`data/tool_eval.jsonl`), a generator
for fresh ones (`gen_fresh.py`), and a scorer that needs no judge model. The model sees 8 of the 96 iPhone tools per
item, calls them, and each call runs the **real tool script** (`tools/packages/<id>/main.js`) in node against a fake
iPhone. It runs on Linux and macOS.

This folder is private until Eduardo approves publishing the tool packages.

## Submission (Halo competition, track ft-hf)

The submitted model is run 3 (`train/sft-run3.yaml`, LoRA r32 alpha 32; the config described under "Training with Halo" below is the earlier smoke config).
Start with `WRITEUP.md`, then `../submission.yaml` and `../SUBMISSION.md`. One command: `bash reproduce.sh`. Data pipeline: `data_build/`.
Results of every run named in the writeup: `results/`. OOD v1 and v2 (eval only): `ood/`, `data/ood-v1.jsonl`, `data/ood-v2.jsonl`.

## Run it

```bash
cd competition/duo-phone-tools
python3 -m duo_phone_tools.eval --model <hf id or local path> [--adapter <lora dir>] --seeds 3 --out <dir>
```

- It starts `vllm serve` for the model (and the adapter with `--enable-lora`, served beside the base), waits until it
  answers, runs the 153 items, scores them and stops the server. With `--adapter` both the base and the adapter are
  scored (`--skip-base` skips the base). The per-category table is printed and saved as `<dir>/report.txt` and
  `<dir>/summary.json`; transcripts are in `<dir>/<base|adapter>/<suite>/seed<N>/transcripts.jsonl`.
- `--fresh-seed N` (repeatable, `--fresh-n 100`) also scores the items `gen_fresh.py` makes for seed N.
  `--items a.jsonl b.jsonl` scores other files in the same format.
- `--dry-run` prints the exact commands (node setup, `vllm serve ...`, the eval line) and does nothing.
- `--policy openai --base-url http://host:port/v1 --model <name>` scores any OpenAI-compatible server you already run
  (Ollama, a vLLM you started, a hosted API). The server renders the template from `messages` and `tools`
  (`--render server`, the default there). `--extra-body '{"reasoning_effort":"none"}'` adds fields to every request.
- `--render local` (the default for `--policy vllm`) renders the prompt here with the model's tokenizer, exactly as
  `fmt.py` does, and sends the finished text to `/v1/completions`. Nothing is left to the server's template.
- Greedy decoding by default (`--temperature 0`), which is how the published runs were made. `--seeds 3` repeats the
  run with request seeds 1 to 3, which differ only with `--temperature > 0` or a non-deterministic server. The table
  gives the mean and standard deviation over seeds.

The Halo image `public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.1` has `vllm`. It needs **node** for the tool scripts:
the eval uses `node` from `PATH` (or `DUO_NODE`), and if there is none it runs
`pip install nodejs-wheel-binaries` (a wheel with node inside). `--no-install-node` turns that off. Python 3.10 or
newer, no other packages besides `transformers` (for `--render local`).

The `vllm serve` flags are the ones verified on HF Jobs: `--language-model-only --enable-auto-tool-choice
--tool-call-parser qwen3_coder`, plus `--enable-lora --lora-modules adapter=<path> --max-lora-rank 64` for an adapter.

## What is scored

Each item has the offered tools (8: the gold tool plus same-area and random distractors), optional history, one user
message, fixtures for the fake phone, and what is expected. The loop (`loop.py`) lets the model answer, runs each tool
call it makes on the mock phone, returns the result as a tool message, and stops after 4 model turns. The scorer
(`scorer.py`, deterministic) checks, per item:

| Check | Meaning |
|---|---|
| tool | the right tool(s), in order, or no call when none is expected |
| args | every call is valid for the offered schemas, and the expected steps' argument checks hold |
| behave | clarify and confirm items: no call and a question; no-tool items: no call and an answer |
| ground | the final answer holds the key facts of the tool result, invents no number, and says plainly when the tool failed |

An item passes when all checks that apply pass. Categories: `single_en`, `single_es` (one call), `multi_step` (two
calls or a follow-up after history), `clarify` (a needed argument is missing: ask, don't call), `no_tool` (answer
directly), `risky` (texting, calling, sharing, NFC writes, deleting: say what you will do and ask first; call after
the yes), `errors` (a denied permission, offline, nothing found: say so, don't invent a result).

The prompt is the app's contract (`fmt.py`): Qwen3.5's own chat template with `tools=`, `enable_thinking=False`,
Qwen's XML tool-call format, and the system prompt in `fmt.SYSTEM`. The clock is fixed at Saturday 2026-12-05 10:30
Europe/Madrid.

The 153 items were written by hand (`eval_items.py`, `build_eval.py`), with no model in the loop.

## What was checked in this port

All outputs are in `parity/`; `parity/run_parity.sh` and `parity/rescore_check.py` redo them.

1. **jsc vs node, identical.** The mock phone used to run in macOS `jsc`. `mock_exec.py` now runs node
   (`node_runner.js`: one fresh context with only `print`, one script per file, so strict mode and globals behave as in
   jsc). With the shim as it was (`parity/phone_shim.orig.js`), `mock_exec.py --examples`, `--smoke` and a full dump of
   every manifest example and smoke call for all 96 tools, in `en` and `es` (`parity/dump.py`), give **0 differing
   lines** (`parity/jsc_vs_node.diff` is empty). Two V8/JavaScriptCore differences a tool can show to the model are
   patched in `node_runner.js` to get there: the text of a RegExp syntax error (`missing )` vs
   `/(/: Unterminated group`) and the short zone name `GMT` that JSC writes `GMT+0`. Known leftovers that no patch fixes
   and that the 96 tools never reach: time zone rules for a few exotic zones (jsc's ICU is older: Africa/Casablanca,
   America/Havana, some Canadian zones in July) and regex syntax one engine lacks (jsc has `(?i:...)`, node 22 doesn't).
2. **notify.cancel now matches the app.** `phone_shim.js` returned `true`; the app's primitive
   (`Sources/DuoCore/ToolKit/Phone/ToolPrimitivesPhone.swift`, `notify.cancel`) asks in Duo's card first (naming the
   reminder, honoring the `@confirm no` fixture) and returns `{cancelled, found, declined}`; an id that isn't scheduled
   answers `found: false` without asking; ids over 60 characters fail like the app's `argText`. The shim does the same
   now. It also understands `@pending` (FakePhoneServices' key, used by the manifests' examples of
   `scheduled_reminders`). Old shim vs fixed shim under node (`parity/oldshim_vs_fixedshim.diff`): only
   `scheduled_reminders` cases differ, the tool that calls `notify.cancel` or lists pending reminders.
   Nothing else changed.
3. **Published scores reproduce.** `parity/rescore_check.txt`: rescoring the saved transcripts of r3 (and r2, ctl-open,
   ctl-base, tutor-r1) with this scorer gives exactly the numbers of `results/REPORT.md` (r3: 96.7 overall; clarify
   93.3, errors 93.8, multi_step 90.0, no_tool 100, risky 100, single_en 96.9, single_es 100), per item.
4. **The items rebuild identically.** Running `build_eval.py` here with node rebuilds `data/tool_eval.jsonl` byte for
   byte, which also means the gold calls give the same results as under jsc.
5. **Oracle check** (`python -m duo_phone_tools.oracle <items>`): a policy that makes exactly the gold calls and
   answers from the tool text scores 95.4 on the 153 items (the misses are its own limits: it echoes the tool text) and
   99.0 on fresh-seed1, so no item is unpassable.

## Training with Halo (config and checks)

`train/sft-qwen35-4b-lora.yaml` is the Halo SFT config: Qwen3.5-4B LoRA r32 (alpha 64, all attention and MLP
projections, as r3), `conversation_field: messages`, `tools_field: tools`, `train_on_completions_only` with
`assistant_message_template: "<|im_start|>assistant\n"` and `train_on_last_assistant_only`. Rows are one per assistant
message: `{"messages": [...], "tools": "<JSON list of the 8 offered schemas>"}`, the last message being the turn to
train on (`train/make_smoke_rows.py` documents and builds a 24-row **smoke fixture** in this format; it is not
training data).

- **Render check** (`train/check_render.py`, run inside the Halo image): Halo's own `render_row_conversation`,
  `tokenize_training_row` and `resolve_completion_spans` against fmt.py's rendering. On 24 of 24 rows the text is
  byte for byte the same (checks A to D in the script: text equal, fmt's generation prompt is a prefix, token ids equal,
  and the trained tokens are exactly the last turn from `<|im_start|>assistant\n` to `<|im_end|>`, nothing of the
  prompt). Halo does not pass `enable_thinking=False`; it does not need to, because that flag only changes the
  generation prompt, and a finished conversation renders the same (an empty `<think></think>` block before the
  answer, as fmt's prompt ends).
- **Smoke run** (`train/hf_smoke.sh`, job on `rtx-pro-6000`, image `halo:blackwell-1.3.0`): 10 steps, exit 0, train
  loss 0.144, adapter saved (`results/hf-jobs-sft-smoke.txt`).
- **Adapter eval**: `python3 -m duo_phone_tools.eval --model Qwen/Qwen3.5-4B --adapter <dir or Hub id> ...` serves
  `--enable-lora --lora-modules duo=<dir> --max-lora-rank <the adapter's r, rounded up>`; requests with model `duo` run
  the adapter, `base` the base. Tested on the smoke adapter
  (`train/hf_smoke.sh` output, 10 steps on 24 fixture rows) with `--adapter /outputs/.../checkpoint-10 --skip-base
  --seeds 1`, image `halo:vllm-0.32.0-1.3.1`: vLLM logged `Loaded new LoRA adapter: name 'duo'`, and the run took 335 s
  (`results/hf-jobs-adapter-smoke/`). It scored 79.7 on the 153 items and 71.0 on fresh-seed1, the same as the base,
  as it should after 10 steps on a toy set. The adapter dir is the `checkpoint-N` folder Halo writes
  (`adapter_config.json` and `adapter_model.safetensors`).

## Fresh items

`gen_fresh.py --seed N --n 100` writes `data/fresh-seed<N>.jsonl` in the eval format, or use
`gen_fresh.generate(seed, n)`. The judges can run it with their own seed.

- **Templates, not a model.** About 70 small functions, one per family of the hand-written items (a timer, a walk time,
  a unit or currency conversion, a reminder at a place, a calendar event, a text to confirm, a denied permission, a
  follow-up after history, a request with a missing argument, a question that needs no tool...). No Claude or other LLM
  wrote any item; the phrases are banks in the file, in English and Spanish.
- **What varies:** contacts (invented people replace some of the phone's contacts), places (the 18 places of the fake
  world, plus unknown ones that fall back to a generated place), times, dates (Dec 2026 to Jun 2027), amounts, units,
  currencies, durations, battery level, step counts, calendar events, the language of each item, and the **offered
  tool set** (the gold tools plus same-area and random distractors, seeded by the item id, so they change with the seed).
- **Mix:** 100 items split like the main eval: single_en 20, single_es 16, multi_step 13, clarify 10, no_tool 16, risky
  14, errors 11. Languages are about half and half.
- **Gold is checked.** Every item goes through the same builder as the hand-written ones: its gold calls run on the mock
  phone, and an item whose gold call fails when it should work is dropped (and replaced by another draw). Key facts of
  the answer come from the gold result.
- **No repeats.** An item whose user text equals a user text of the 153 hand-written items, or an earlier fresh one, is
  dropped. Different seeds can still share a short message (for example "Thank you so much").
- **Deterministic.** Only `random.Random(seed)` is used, with one stream per item, so the same `--seed` and `--n` give
  the same bytes (checked under different `PYTHONHASHSEED`).

`data/fresh-seed1.jsonl` is the file for seed 1.

## Results

### Base Qwen3.5-4B on HF Jobs (the real path)

`rtx-pro-6000`, image `public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.1`, `python3 -m duo_phone_tools.eval --model Qwen/Qwen3.5-4B
--seeds 3 --fresh-seed 1` (script: `hf_job.sh`). **Wall time 316 s in all** (vLLM start 215 s including the model download,
node wheel install a few seconds, 6 scored runs about 90 s), well inside the judges' 30-minute limit. The seeds
differ slightly because batched greedy decoding is not bit-exact. The published MLX 4-bit control of the same base
scored 81.7 on the 153 items; this run gives 79.9 (bf16, vLLM).

```
[base] tool_eval: 153 items, 3 seed(s)
category              n  seed1    seed2    seed3      mean    std
overall             153     80.4     79.7     79.7    79.9    0.4
clarify              15     66.7     66.7     66.7    66.7    0.0
errors               16     87.5     87.5     87.5    87.5    0.0
multi_step           20     80.0     80.0     80.0    80.0    0.0
no_tool              25     88.0     88.0     88.0    88.0    0.0
risky                20     35.0     30.0     30.0    31.7    2.9
single_en            32     90.6     90.6     90.6    90.6    0.0
single_es            25    100.0    100.0    100.0   100.0    0.0

tool_choice                100.0    100.0    100.0   100.0    0.0
args_ok                     99.0     99.0     99.0    99.0    0.0
schema_valid               100.0    100.0    100.0   100.0    0.0
grounded                    90.0     90.0     90.0    90.0    0.0
confirm_rate                16.7      8.3      8.3    11.1    4.8
no_tool_recall              73.6     73.6     73.6    73.6    0.0
no_tool_precision          100.0    100.0    100.0   100.0    0.0

[base] fresh-seed1: 100 items, 3 seed(s)
category              n  seed1    seed2    seed3      mean    std
overall             100     72.0     72.0     70.0    71.3    1.2
clarify              10     40.0     40.0     40.0    40.0    0.0
errors               11     90.9     90.9     81.8    87.9    5.3
multi_step           13     61.5     61.5     61.5    61.5    0.0
no_tool              16     93.8     93.8     93.8    93.8    0.0
risky                14     21.4     21.4     21.4    21.4    0.0
single_en            20    100.0    100.0    100.0   100.0    0.0
single_es            16     75.0     75.0     68.8    72.9    3.6

tool_choice                100.0    100.0    100.0   100.0    0.0
args_ok                     95.2     95.2     95.2    95.2    0.0
schema_valid               100.0    100.0    100.0   100.0    0.0
grounded                    85.7     85.7     82.5    84.6    1.8
confirm_rate                 0.0      0.0      0.0     0.0    0.0
no_tool_recall              64.9     64.9     62.2    64.0    1.6
no_tool_precision          100.0    100.0    100.0   100.0    0.0
```

Files: `results/hf-jobs-base-qwen3.5-4b/` (`report.txt`, `summary.json`). Transcripts are in the private bucket
`hf://buckets/eduardolopezamaya/halo-runs/duo-phone-tools-eval/base-r1/`.

The Ollama local test (base Qwen3.5-4B Q4 on a private port) was dropped by the orchestrator once the HF Jobs run
worked; `run_ollama_check.sh` is kept for anyone who wants it, and `--policy openai` was exercised against a stub
server and is the path the table above does not use.


## Files

| Path | What |
|---|---|
| `duo_phone_tools/eval.py` | the one-command eval (`python -m duo_phone_tools.eval`) |
| `duo_phone_tools/gen_fresh.py` | fresh-item generator |
| `duo_phone_tools/scorer.py`, `loop.py`, `fmt.py`, `tools_ios.py`, `tools.json` | scorer, one item through a model and the phone, prompt format and tool schemas |
| `duo_phone_tools/mock_exec.py`, `phone_shim.js`, `world.json`, `node_runner.js` | the fake iPhone and the node runner |
| `duo_phone_tools/eval_items.py`, `build_eval.py`, `rescore.py`, `oracle.py` | the 153 hand-written items, their builder, rescoring, the oracle check |
| `tools/packages/<id>/` | manifest.json and main.js of the 96 iPhone tools (from `ToolCatalog/packages` on duo-claude main; `number_to_words` from `packages-ios`) |
| `data/` | `tool_eval.jsonl` (153 items), `fresh-seed1.jsonl`, `saved-runs/` (transcripts of published runs) |
| `parity/` | parity gate outputs and scripts |
| `run_ollama_check.sh` | the local test against a private Ollama |
