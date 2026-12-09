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

## Scores (scored once, 2026-12-09, HF Jobs rtx-pro-6000, image halo:vllm-0.32.0-1.3.1, 3 seeds, greedy)

Jobs `6b198791521aa6716e04944d` (base + run1 checkpoint-930), `6b198792521aa6716e04944f` (run2full checkpoint-1420).
Outputs: `results/ood-base-run1/`, `results/ood-run2full/`, `results/ood-v1-scores/` (`analyze.py`).

```
group             n             base             run1         run2full
overall         150       70.0 (0.0)       81.3 (0.0)       85.1 (0.8)
clarify          15       26.7 (0.0)       66.7 (0.0)       60.0 (0.0)
errors           17       64.7 (0.0)       64.7 (0.0)       74.5 (3.4)
multi_step       20       65.0 (0.0)       65.0 (0.0)       78.3 (2.9)
no_tool          24       83.3 (0.0)       83.3 (0.0)       87.5 (0.0)
risky            20       30.0 (0.0)       80.0 (0.0)       80.0 (0.0)
single_en        30       93.3 (0.0)      100.0 (0.0)      100.0 (0.0)
single_es        24       95.8 (0.0)       91.7 (0.0)       97.2 (2.4)
lang_en          77       77.9 (0.0)       83.1 (0.0)       87.0 (0.0)
lang_es          73       61.6 (0.0)       79.5 (0.0)       83.1 (1.6)

paired delta (pp), bootstrap over items, 10000 resamples, 95% CI
  run1 vs base: +11.3 pp  [+5.3, +18.0]  items better 22, worse 5
  run2full vs base: +15.1 pp  [+8.9, +21.6]  items better 27, worse 3
  run2full vs run1: +3.8 pp  [-0.0, +7.8]  items better 9, worse 2
```

# OOD2 (EVAL ONLY): the decision set for run3 vs run2full

**`data/ood-v2.jsonl` is eval only and unseen: nobody reads its items, only scripts touch it. Never put its items, or
anything derived from them, in a training file.** Every row carries `"eval_only"`.

Built like OOD1, before run3 trained, by new Claude Code sessions (claude-opus-5-5, 2026-12-09) in a sandbox copy of
this folder without OOD1's items (`ood/v2/make_sandbox.sh`, `run_writer.sh`, `run_reviewer.sh`, brief
`ood/v2/WRITER.md`, tasks `ood/v2/tasks.txt`). The writers got OOD1's task families, not its items, and were asked for
other scenarios, phrasings and tools: 98 items use a tool OOD1 never used, 8 use scan_to_reminders. system_overview is
a Mac tool the mock iPhone does not support (memory and cores come back broken), so it is left out.
Mix as OOD1: single_en 30, single_es 24, multi_step 20, clarify 15, no_tool 24, risky 20, errors 17; 77 en, 73 es
(es-ES 24, Latin American and US 49 over 13 locales). Ids `ood2-<cat>-NNN`.

Checks (`python3 ood/build_ood.py --set v2`, record in `ood/v2/freeze.json`): gold calls on the mock phone, oracle,
overlap2 against every user turn of train-run2, tool_eval, fresh seeds 1-4 and ood-v1, near duplicates within the set,
template distance to every gen_fresh family, and a second Claude session's review (`ood/v2/REVIEWER.md`, verdicts in
`ood/v2/reviews/`). 186 candidates: review dropped 15, the other checks 0, 21 surplus.

Frozen file: `data/ood-v2.jsonl`, sha256 `cad433dfaff882d1557370624066e05e2c25e19be7da334a7078070834dceac6`.
Not scored yet: it is scored once, after run3 trains (run2full vs run3, same harness as OOD1).

Gate for new training rows, counts only (no text, id or row number): `python3 ood/overlap_gate.py <train.jsonl>`
(exit 0 PASS, 1 when any row is an exact or near match of an OOD2 user turn).
