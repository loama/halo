# competition/duo-mac-tools

Duo Mac Tools, the ft-gemma entry: a Halo SFT LoRA on google/gemma-4-E4B-it that decides when one of Duo's 333 Mac tools helps. Read `WRITEUP.md` first.

| Path | What |
|---|---|
| `reproduce.sh` | one command: base vs adapter, 3 seeds, on the 240, the 76 and fresh seed 101 |
| `hf_job.sh`, `general_job.sh` | the same eval and the general check (IFEval, MMLU-Pro, GSM8K, BFCL v3, fresh 102/103) on HF Jobs |
| `duo_mac_tools/` | prompt contract and catalog (`toolcat.py`, `catalog.json`), scorer, eval, fresh template generator, general check |
| `data/` | the 240 held-out cases, the 76-case check slice, and their exact prompts |
| `data_build/` | case writers (`gen_rows.py`), second opinion (`verify.py`), row builder (`build_rows.py`), stats |
| `train/` | Halo SFT configs (`sft-run2b.yaml` is the submitted one), launch scripts, render check, smoke |
| `results/` | every job's log and report: base, run1, run2a/2b selection, run2b final eval and general check |
| `cards/` | model and dataset cards |
