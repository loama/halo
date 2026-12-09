"""Check that Halo renders and masks SFT rows exactly as fmt.py renders the same conversation at inference.

Run it where Halo is installed (the Halo image, or any env with the repo on PYTHONPATH and torch, datasets):

    python3 train/check_render.py train/smoke_rows.jsonl [--n 5] [--model Qwen/Qwen3.5-4B]

For each row it loads the row as Halo does (datasets' JSON loader, so the same Arrow normalization), renders it with
Halo's own functions (render_row_conversation, tokenize_training_row, resolve_completion_spans with the packed span
policy and train_on_last_assistant_only) and compares with fmt.py (fmt.render: tools=, enable_thinking=False):

  A  Halo's rendered text == fmt's rendering of the full conversation, byte for byte
  B  fmt's generation prompt for the conversation without its last turn (the thing the model gets at inference) is a
     prefix of that text, and the rest ends the turn with <|im_end|>
  C  Halo's token ids == the tokenizer's ids of fmt's text, and fmt's prompt tokens are a prefix of them
  D  the tokens Halo trains on (labels != -100) decode to the marker "<|im_start|>assistant\\n" plus the rest of the last
     turn, closed by <|im_end|>: exactly the tail of fmt's text, with nothing of the prompt trained
Exit code 1 on any mismatch.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import duo_phone_tools  # noqa: E402,F401
import fmt  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("rows")
ap.add_argument("--n", type=int, default=5)
ap.add_argument("--model", default="Qwen/Qwen3.5-4B")
a = ap.parse_args()

from datasets import load_dataset  # noqa: E402
from transformers import AutoTokenizer  # noqa: E402

from halo.data.completion_spans import PACKED_SPAN_POLICY, build_span_labels, resolve_completion_spans  # noqa: E402
from halo.data.pipeline.text_rows import render_row_conversation, tokenize_training_row  # noqa: E402

tok = AutoTokenizer.from_pretrained(a.model)
MARKER = "<|im_start|>assistant\n"
marker_ids = tok.encode(MARKER, add_special_tokens=False)
eos = frozenset({tok.convert_tokens_to_ids("<|im_end|>")})
ds = load_dataset("json", data_files=a.rows, split="train")


def ours(row):
    """The row as fmt.py's pipeline has it: messages in the transcript shape, tool ids from the tools text."""
    msgs = []
    for m in row["messages"]:
        d = {"role": m["role"], "content": m["content"]}
        if m.get("tool_calls"):
            d["tool_calls"] = [{"name": c["function"]["name"], "arguments": json.loads(c["function"]["arguments"])} for c in m["tool_calls"]]
        if m["role"] == "tool":
            d["name"] = m.get("name")
        msgs.append(d)
    tools = json.loads(row["tools"])
    return msgs, tools


def fmt_render(msgs, tools, generation):
    return tok.apply_chat_template(fmt.to_template_messages(msgs), tools=tools, tokenize=False, add_generation_prompt=generation, enable_thinking=False)


bad = 0
shown = 0
for i, row in enumerate(ds):
    row = dict(row)
    msgs, tools = ours(row)
    full = fmt_render(msgs, tools, False)
    prompt = fmt_render(msgs[:-1], tools, True)
    halo_text = render_row_conversation(row, tok, "messages", tools_field="tools")
    enc = tokenize_training_row(row, tok, eos, conversation_field="messages", tools_field="tools")
    ids = list(enc["input_ids"])
    spans = resolve_completion_spans(ids, marker_ids, eos, train_on_last_assistant_only=True, **PACKED_SPAN_POLICY)
    labels = build_span_labels(ids, ids, spans)
    trained = tok.decode([t for t in labels if t != -100], skip_special_tokens=False)
    fids = tok(full, add_special_tokens=False)["input_ids"]
    pids = tok(prompt, add_special_tokens=False)["input_ids"]
    checks = {
        "A text == fmt": halo_text == full,
        "B fmt prompt is a prefix": halo_text.startswith(prompt) and halo_text[len(prompt):].endswith("<|im_end|>\n"),
        "C ids == fmt ids": ids[: len(fids)] == fids and ids[: len(pids)] == pids,
        "D trained tail": trained == full[full.rindex(MARKER):].rstrip("\n"),
    }
    ok = all(checks.values())
    bad += not ok
    if i < a.n or not ok:
        print(f"row {i} {row['id']}: {'OK' if ok else 'MISMATCH'} {checks} ({len(ids)} tokens, {sum(1 for t in labels if t != -100)} trained)")
        if not ok:
            for k, v in checks.items():
                if not v:
                    print("  failed:", k)
            print("  trained:", repr(trained[:200]), "\n  expected:", repr(full[full.rindex(MARKER):][:200]))
        elif shown == 0:
            shown = 1
            print("  --- trained text of this row ---\n" + trained[:400] + "\n  --- end ---")
print(f"{len(ds) - bad}/{len(ds)} rows match fmt.py byte for byte")
sys.exit(1 if bad else 0)
