---
license: apache-2.0
language: [en, es]
tags: [halo, whitecircle-halo-competition, tool-use, evaluation]
pretty_name: Duo Mac Tools eval
---
# Duo Mac Tools: eval cases (never trained on)

Eval sets for the Duo Mac Tools LoRA on google/gemma-4-E4B-it, **made for the WhiteCircle Halo competition (track ft-gemma)**. Private until the final submission.

- `eval-240-cases.jsonl`: 240 held-out cases written by Claude (Opus 5.5) writer agents from a brief, for Duo's own eval (2026-12-06). Six kinds (clear, offer, none, risky, near-miss, lookalike), English and Spanish, request and ambient-offer modes, 111 no-tool cases. **Claude wrote these; they are eval only and never in training data.**
- `check-76-cases.jsonl`: a check slice no Claude model wrote: 52 template cases over the catalog manifests and 24 cases by GLM-5.
- Fresh template cases: `python3 -m duo_mac_tools.gen_fresh --seed N` makes 100 new cases for any seed (seed 101 is in the headline; 102 and 103 in the general job). No model wrote them.
- `*-prompts.jsonl`: the exact prompts (system + user with 8 candidate tools) for the 240 and the 76.

Scorer: `duo_mac_tools/score.py`. Headline metric: decision accuracy (no tool when none is wanted, or the right tool with arguments the app would accept).
