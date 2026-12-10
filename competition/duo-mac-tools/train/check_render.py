"""Check that Halo renders and masks the SFT rows exactly as the eval renders the same conversation at inference.

Run it where Halo is installed (the Halo image):

    python3 train/check_render.py <rows.jsonl> [--n 5] [--model google/gemma-4-E4B-it] [--marker "<|turn>model\\n"]

For each row it loads the row as Halo does (datasets' JSON loader), renders it with Halo's own functions
(render_row_conversation, tokenize_training_row, resolve_eos_token_ids from the model and generation configs,
resolve_span_bounds, resolve_completion_spans with the padded span policy and train_on_last_assistant_only) and
compares with the eval's rendering (eval.Renderer: the hub chat template, thinking off):

  A  Halo's rendered text == the hub template's rendering of the full conversation, byte for byte
  B  the eval's generation prompt (the conversation without its answer) is a prefix of that text
  C  Halo's token ids == the tokenizer's ids of the hub text, and the prompt's ids are a prefix of them
  D  the tokens Halo trains on decode to the marker plus the answer, closed by the turn's terminator, and nothing of
     the prompt is trained
Exit code 1 on any mismatch.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

ap = argparse.ArgumentParser()
ap.add_argument("rows")
ap.add_argument("--n", type=int, default=5)
ap.add_argument("--model", default="google/gemma-4-E4B-it")
ap.add_argument("--marker", default="<|turn>model\n")
a = ap.parse_args()

from datasets import load_dataset  # noqa: E402
from transformers import AutoConfig, AutoTokenizer, GenerationConfig  # noqa: E402

from halo.data.completion_spans import PADDED_SPAN_POLICY, build_span_labels, resolve_completion_spans, resolve_span_bounds  # noqa: E402
from halo.data.pipeline.text_rows import render_row_conversation, tokenize_training_row  # noqa: E402
from halo.data.turn_markers import resolve_eos_token_ids  # noqa: E402

tok = AutoTokenizer.from_pretrained(a.model)
cfg = AutoConfig.from_pretrained(a.model)
try:
    gen = GenerationConfig.from_pretrained(a.model)
except OSError:
    gen = None
eos = resolve_eos_token_ids(tok, cfg, gen)
print("eos ids:", sorted(eos), [tok.convert_ids_to_tokens(i) for i in sorted(eos)])
marker_ids = tok.encode(a.marker, add_special_tokens=False)
bounds = resolve_span_bounds(tok, a.marker, eos)
print("span bounds:", bounds)
ds = load_dataset("json", data_files=a.rows, split="train")


def hub(msgs, generation):
    return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=generation, enable_thinking=False)


bad = shown = 0
for i, row in enumerate(ds):
    row = dict(row)
    msgs = [{"role": m["role"], "content": m["content"]} for m in row["messages"]]
    full, prompt = hub(msgs, False), hub(msgs[:-1], True)
    halo_text = render_row_conversation(row, tok, "messages")
    enc = tokenize_training_row(row, tok, eos, conversation_field="messages")
    ids = list(enc["input_ids"])
    spans = resolve_completion_spans(ids, marker_ids, eos, train_on_last_assistant_only=True, span_bounds=bounds, **PADDED_SPAN_POLICY)
    labels = build_span_labels(ids, ids, spans)
    trained = tok.decode([t for t in labels if t != -100], skip_special_tokens=False)
    fids = tok(full, add_special_tokens=False)["input_ids"]
    pids = tok(prompt, add_special_tokens=False)["input_ids"]
    answer = msgs[-1]["content"]
    first_trained = next(k for k, t in enumerate(labels) if t != -100) if any(t != -100 for t in labels) else len(ids)
    checks = {
        "A text == hub": halo_text == full,
        "B prompt is a prefix": halo_text.startswith(prompt),
        "C ids == hub ids": ids[: len(fids)] == fids and ids[: len(pids)] == pids,
        "D trained = marker + answer + end": trained in (a.marker + answer + "<turn|>", a.marker + answer + "<turn|>\n")
        and first_trained >= len(pids) - len(marker_ids),
    }
    ok = all(checks.values())
    bad += not ok
    if i < a.n or not ok:
        print(f"row {i} {row['id']}: {'OK' if ok else 'MISMATCH'} {checks} ({len(ids)} tokens, {sum(1 for t in labels if t != -100)} trained)")
        if not ok:
            print("  trained:", repr(trained[:300]), "\n  expected:", repr((a.marker + answer + "<turn|>")[:300]))
            print("  halo tail:", repr(halo_text[-200:]), "\n  hub tail: ", repr(full[-200:]))
        elif not shown:
            shown = 1
            print("  --- trained text of this row ---\n" + trained[:400] + "\n  --- end ---")
print(f"{len(ds) - bad}/{len(ds)} rows match the hub template byte for byte")
sys.exit(1 if bad else 0)
