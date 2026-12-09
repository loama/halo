"""A 24-row fixture in Halo's SFT row format, for the render check and the 10-step smoke run. NOT training data:
the rows come from the oracle policy (gold calls, the tool text as the answer) over fresh items of seed 900, so they
exercise every message shape (system, user, assistant with tool_calls, tool, history, no-tool answers) and nothing else.

    python train/make_smoke_rows.py train/smoke_rows.jsonl

Row format (the one the data worker uses, same keys): {"id", "messages", "tools"}.
  messages: OpenAI roles; each message has role, content, tool_calls (null or [{"type": "function", "function":
            {"name", "arguments": <JSON text>}}]) and name (a tool message's tool name, else null). The LAST message is
            the assistant turn to train on (train_on_last_assistant_only: true).
  tools:    the 8 offered tools as a JSON string of OpenAI function schemas (Halo's `tools_field` parses it).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import duo_phone_tools  # noqa: E402,F401
import gen_fresh  # noqa: E402
import fmt  # noqa: E402
from loop import run_item, start  # noqa: E402
from oracle import oracle  # noqa: E402
from tools_ios import schemas  # noqa: E402


def row_message(m):
    out = {"role": m["role"], "content": m.get("content") or "", "tool_calls": None, "name": None}
    if m["role"] == "assistant" and m.get("tool_calls"):
        out["tool_calls"] = [{"type": "function", "function": {"name": c["name"], "arguments": json.dumps(c["arguments"], ensure_ascii=False)}} for c in m["tool_calls"]]
    if m["role"] == "tool":
        out["name"] = m.get("name")
    return out


def main(out_path, seed=900, n=60, want=24):
    items = gen_fresh.generate(seed, n)
    rows = []
    # a spread of shapes: every category contributes, calls and answers after a result both appear
    for it in items:
        tr, _ = run_item(it, oracle(it))
        msgs = start(it) + tr
        for i, m in enumerate(msgs):
            if m["role"] != "assistant" or i < len(start(it)):
                continue
            body = [{k: v for k, v in x.items() if k in ("role", "content", "tool_calls", "name")} for x in msgs[: i + 1]]
            if m.get("tool_calls"):
                body[-1]["content"] = ""
            rows.append({"id": f"smoke-{it['id']}-{i}", "messages": [row_message(x) for x in body], "tools": json.dumps(schemas(it["tools"]), ensure_ascii=False)})
    step = max(1, len(rows) // want)
    rows = rows[::step][:want]
    with open(out_path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    calls = sum(1 for r in rows if r["messages"][-1]["tool_calls"])
    print(f"{len(rows)} rows -> {out_path} ({calls} end in a tool call, {len(rows) - calls} in text)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "smoke_rows.jsonl"))
