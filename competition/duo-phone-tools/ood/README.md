# OOD eval set (EVAL ONLY)

**`data/ood-v1.jsonl` is an eval-only set. Never put its items, or anything derived from them, in a training file.**
Every row carries `"eval_only"` saying so.

150 items in the eval format of `data/tool_eval.jsonl` (scored by `scorer.py` unchanged), written by Claude Code
sessions (claude-opus-5-5, 2026-12-09, `run_writer.sh`, brief `WRITER.md`, tasks `tasks.txt`), not by `gen_fresh.py`.
Each row's `ood` field records writer, date, Spanish variant, style tags, task family and checks.
Mix as the main eval scaled to 150: single_en 30, single_es 24, multi_step 20, clarify 15, no_tool 24, risky 20,
errors 17; 77 en, 73 es (es-ES 27, Latin American 46).

Checks before freezing (`build_ood.py`, record in `freeze.json`): gold calls on the mock phone (build_eval's
builder), oracle policy, overlap2 against every user turn of train-run2, tool_eval and fresh seeds 1-4, near
duplicates within the set, template distance to every gen_fresh family, and a second Claude session's review
(`REVIEWER.md`, verdicts in `reviews/`). 182 candidates: review dropped 10, the other checks 0, 22 surplus.

Frozen file: `data/ood-v1.jsonl`, sha256 `cfbf3b8eea543b7cbc66be13bbb3ce790a100280d238d1a5d4adcb4c6b2243d8`.

Score: `hf_job.sh` with `-e DPT_FRESH=` and `--items data/ood-v1.jsonl`; tables and paired bootstrap deltas with
`analyze.py`.
