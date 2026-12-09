"""One item through a model and the mock phone: the model answers; each tool call it makes runs on the mock
(mock_exec, the real tool scripts on a fake iPhone) and the result goes back as a tool message, up to 4 model
turns. Shared by the MLX eval, the teacher bake-off and the training-data generator.

A policy is `policy(messages, tool_ids) -> {"content": str, "tool_calls": [{"name", "arguments"}], "usage": {...}}`
where messages start with the system prompt.
"""
from fmt import SYSTEM, coerce
from mock_exec import run_tool


def start(item):
    return [{"role": "system", "content": SYSTEM}] + item.get("history", []) + [{"role": "user", "content": item["user"]}]


def run_item(item, policy, max_steps=4):
    msgs = start(item)
    transcript, usage = [], []
    for _ in range(max_steps):
        out = policy(msgs, item["tools"])
        usage.append(out.get("usage") or {})
        calls = [{"name": c["name"], "arguments": coerce(c["name"], c.get("arguments") or {})} for c in out.get("tool_calls") or []]
        a = {"role": "assistant", "content": (out.get("content") or "").strip(), "tool_calls": calls}
        if out.get("raw") is not None:
            a["raw"] = out["raw"]
        msgs.append(a); transcript.append(a)
        if not calls:
            break
        for c in calls:
            if c["name"] in item["tools"]:
                res = run_tool(c["name"], c["arguments"], item.get("lang", "en"), item.get("fixtures") or {})
            else:
                res = {"ok": False, "text": "That tool isn't on this iPhone." if item.get("lang") != "es" else "Esa herramienta no está en este iPhone."}
            t = {"role": "tool", "name": c["name"], "content": res["text"], "ok": res["ok"]}
            msgs.append(t); transcript.append(t)
    return transcript, usage
