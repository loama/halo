---
license: cc-by-4.0
language: [en, es]
task_categories: [text-generation]
tags: [halo, whitecircle-halo-competition, tool-use, function-calling, synthetic, sft]
pretty_name: Duo Mac Tools SFT
---
# Duo Mac Tools: SFT rows (tool decision over a 333-tool Mac catalog)

Training data for the Duo Mac Tools LoRA on google/gemma-4-E4B-it, **made for the WhiteCircle Halo competition (track ft-gemma)**.

Each row is one moment on a Mac (mode, language, time, app, window, screen text, recent activity, files, the user's words) and 8 candidate tools from Duo's catalog; the answer is one JSON object: `{"tool","args","confirm","confidence"}` or `{"tool": null, "confidence"}`. The prompt is the exact one the eval and the Duo app send (`duo_mac_tools/toolcat.py`, `render`).

**No Claude output is in this data.** Every case (the moment and the gold answer) was written by an open-weight model:

| Writer | Where | Raw cases | Kept |
|---|---|---|---|
| GLM-5 (z-ai/glm-5) | OpenRouter, for Duo's w3 run (2026-12-06) | 1,259 | 1,135 |
| DeepSeek V3.2 (deepseek.v3.2) | AWS Bedrock | 1,248 | 1,126 |
| Kimi K2.5 (moonshotai.kimi-k2.5) | AWS Bedrock | 1,252 | 1,127 |
| smoltalk smol-constraints (answers by Qwen2.5-72B-Instruct) | HuggingFaceTB/smoltalk | 1,000 | 1,000 (300 in run 1) |

A case is kept only if it passes the catalog checks (tool ids, input names and types, required inputs), its file arguments appear in the moment, it is not a duplicate, it does not overlap any held-out set (the 240, the 76, fresh seeds 101 to 103: same user words or token Jaccard of 0.5 or more), and a second open model (openai.gpt-oss-120b on Bedrock, answering the same prompt) does not contradict a tool gold. Counts per step: `train-stats.json`. The writers saw only the case-writing rules (`data_build/EVAL-BRIEF.md`, rules part) and a slice of catalog tools, never an eval case.

Files: `train-if1000.jsonl` (the submitted set, 4,388 rows: the same 3,388 tool rows plus 1,000 smoltalk rows), `train.jsonl` (run 1, 3,688 rows: 3,388 tool rows, 1,699 of them want a tool; 1,150 in Spanish; 722 offer-mode), `raw/` (every writer's raw cases), `verify/` (the verifier's answers), `train-stats.json`. Code: `competition/duo-mac-tools/data_build/` in the submission branch.

## Redaction after training

One synthetic case (tr-kimi-k2.5-0076-07, written by Kimi K2.5 for a JSON formatting moment) contained a made-up string shaped like a live Stripe secret key. Before release it was replaced with `sk_live_REDACTED_EXAMPLE_KEY` in every file (raw, verify, train, train-if1000). The adapter was trained on the original row; nothing else changed.
