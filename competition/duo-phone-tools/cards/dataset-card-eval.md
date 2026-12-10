---
license: cc-by-4.0
language: [en, es]
pretty_name: Duo Phone Tools eval items
task_categories: [text-generation]
tags: [tool-use, function-calling, evaluation, halo, whitecircle-halo-competition]
configs:
- config_name: tool_eval
  data_files: [{split: test, path: tool_eval.jsonl}]
- config_name: fresh-seed1
  data_files: [{split: test, path: fresh-seed1.jsonl}]
- config_name: fresh-seed2
  data_files: [{split: test, path: fresh-seed2.jsonl}]
- config_name: fresh-seed3
  data_files: [{split: test, path: fresh-seed3.jsonl}]
- config_name: ood-v1
  data_files: [{split: test, path: ood-v1.jsonl}]
- config_name: ood-v2
  data_files: [{split: test, path: ood-v2.jsonl}]
- config_name: ood-v3
  data_files: [{split: test, path: ood-v3.jsonl}]
---
# Duo Phone Tools eval items (private until the final submission)

Eval items for the model `eduardolopezamaya/duo-phone-tools-qwen3.5-4b-lora`, a LoRA on Qwen/Qwen3.5-4B trained with Halo for the
WhiteCircle Halo competition (track ft-hf). Training data: `eduardolopezamaya/duo-phone-tools-sft`. **These items are for evaluation only. Do not train on them.**

Each item has 8 offered iPhone tools (from a set of 96), optional history, one user message, fixtures for a fake phone, what is expected, and the gold calls. The scorer runs every call the model makes
through the tool's real `main.js` on a scripted fake iPhone and checks tool choice, arguments, behaviour (ask before risky actions, ask when something is missing, no tool when none is needed) and grounding. No judge model is used.
Scorer, fake phone and tool scripts are in the code repo: `competition/duo-phone-tools/` (private fork of whitecircle/halo; the public fork link goes here at submission).

| File | Items | Who wrote it |
|---|---|---|
| `tool_eval.jsonl` | 153 | by hand (`eval_items.py`), no model in the loop |
| `fresh-seed1.jsonl`, `fresh-seed2.jsonl`, `fresh-seed3.jsonl` | 100 each | templates in `gen_fresh.py` (about 70 small functions, no LLM). Regenerate with any seed: `python3 -m duo_phone_tools.gen_fresh --seed N --n 100` |
| `ood-v1.jsonl` | 150 | Claude Code sessions (claude-opus-5-5, 2026-12-09), reviewed by a second Claude session, frozen before it was scored. sha256 `cfbf3b8e...` |
| `ood-v2.jsonl` | 150 | same method, new sessions that never saw ood-v1's items, frozen before run 3 was trained. sha256 `cad433df...` |
| `ood-v3.jsonl` | 150 | Written and reviewed in separate Claude Code sessions, frozen before scoring run 3 against run 4. SHA-256 `285f2a71d5ef5a75fd9011ecf5a85baeb8dff18505b4105e1528a2309078592f` (`ood/v3/freeze.json`). |

The OOD sets are written by a Claude model. They are eval items only; no Claude output is in the training data.
Categories: single_en, single_es, multi_step, clarify, no_tool, risky, errors. Languages: English and Spanish (es-ES and Latin American).

Numbers for the model on these sets are in the model card and in the writeup (link added when the writeup is published).

License: CC BY 4.0 (owner to confirm before this is made public).
