"""The chat and tool-call format the iPhone app's MLX path uses, and checks on calls.

Prompt: Qwen3.5's own chat template with `tools=` (what mlx-swift-lm's MLXFoundationModels bridge passes from a
`LanguageModelSession`'s tools), thinking off (`enable_thinking=False`, as tutor-r1 was trained and evaluated).
Calls: Qwen3.5's XML function format, which mlx-swift-lm parses as `ToolCallFormat.xmlFunction` / `.qwen35`:

    <tool_call>
    <function=timer>
    <parameter=duration>
    10 min
    </parameter>
    </function>
    </tool_call>

Tool results go back as `tool` messages (the template wraps them in <tool_response> inside a user turn).
"""
import json
import re
import unicodedata

from tools_ios import tools

NOW_LINE = "Today is Saturday, 5 December 2026, 10:30 in Madrid."

SYSTEM = f"""You are Duo, the user's coworker on their iPhone. Help with questions, reasoning, and planning in their language. {NOW_LINE}
You can use the iPhone tools above: location and maps, contacts, calendar, reminders and notifications, NFC tags, battery and device, the local network, scans, and exact calculations and conversions.
- Use a tool only when the request needs the phone or an exact result. Answer directly for facts, advice, writing and chat.
- Fill arguments only from what the user said. Never invent a person, place, time, amount or text. If something a tool needs is missing or unclear, ask one short question instead of calling.
- Before anything that sends, shares, calls, deletes, adds a contact or writes an NFC tag, say exactly what you will do in one sentence and ask the user to confirm. Call the tool only after they say yes.
- After a tool result, answer in one to three short sentences from that result only, in the user's language. If the tool failed or permission is off, say so plainly and what the user can do; never make up a result.
- Never say you did something a tool didn't do."""


# ------------------------------------------------------------------------------------------- render / parse
def to_template_messages(messages):
    """Our transcript -> messages for the HF chat template (tool_calls in OpenAI shape)."""
    out = []
    for m in messages:
        if m["role"] == "assistant" and m.get("tool_calls"):
            out.append({"role": "assistant", "content": m.get("content") or "",
                        "tool_calls": [{"type": "function", "function": {"name": c["name"], "arguments": c["arguments"]}}
                                       for c in m["tool_calls"]]})
        elif m["role"] == "tool":
            out.append({"role": "tool", "content": m["content"]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out


def render(tok, messages, tool_ids, add_generation_prompt=True):
    from tools_ios import schemas
    return tok.apply_chat_template(to_template_messages(messages), tools=schemas(tool_ids), tokenize=False,
                                   add_generation_prompt=add_generation_prompt, enable_thinking=False)


CALL_RE = re.compile(r"<tool_call>\s*<function=([^>\s]+)>([\s\S]*?)</function>\s*</tool_call>")
PARAM_RE = re.compile(r"<parameter=([^>\s]+)>\n?([\s\S]*?)\n?</parameter>")


def parse(text):
    """Model text -> (visible text, [calls]). Strips a stray think block. Also accepts a JSON call in <tool_call>
    (Qwen's older format), as mlx-swift-lm's .qwen35 format does."""
    text = re.sub(r"<think>[\s\S]*?</think>", "", text)
    calls = []
    for m in CALL_RE.finditer(text):
        args = {k: v for k, v in PARAM_RE.findall(m.group(2))}
        calls.append({"name": m.group(1).strip(), "arguments": args})
    for m in re.finditer(r"<tool_call>\s*(\{[\s\S]*?\})\s*</tool_call>", text):
        try:
            j = json.loads(m.group(1))
            calls.append({"name": j.get("name"), "arguments": j.get("arguments") or {}})
        except Exception:
            pass
    visible = re.split(r"<tool_call>", text)[0].strip()
    return visible, calls


def coerce(name, args):
    """Parameter strings -> schema types, as mlx-swift-lm's ToolArgumentNormalization does."""
    t = tools().get(name)
    if not t:
        return args
    props = t["schema"]["function"]["parameters"]["properties"]
    out = {}
    for k, v in args.items():
        typ = props.get(k, {}).get("type")
        if isinstance(v, str):
            s = v.strip()
            if typ in ("number", "integer"):
                try:
                    n = float(s)
                    v = int(n) if typ == "integer" and n == int(n) else n
                except ValueError:
                    v = s
            elif typ == "boolean":
                v = s.lower() in ("true", "yes", "1") if s.lower() in ("true", "false", "yes", "no", "1", "0") else s
            else:
                v = s
        out[k] = v
    return out


def schema_problems(name, args, offered):
    """Why a call isn't valid against the offered tools' schemas ([] when it is)."""
    if name not in offered:
        return [f"{name} not offered"]
    p = tools()[name]["schema"]["function"]["parameters"]
    probs = []
    for r in p.get("required", []):
        if r not in args or args[r] in ("", None):
            probs.append(f"missing {r}")
    for k, v in args.items():
        spec = p["properties"].get(k)
        if spec is None:
            probs.append(f"unknown {k}")
            continue
        typ = spec["type"]
        ok = {"string": isinstance(v, str), "boolean": isinstance(v, bool),
              "number": isinstance(v, (int, float)) and not isinstance(v, bool),
              "integer": isinstance(v, int) and not isinstance(v, bool)}[typ]
        if not ok:
            probs.append(f"{k} not {typ}")
        elif "enum" in spec and v not in spec["enum"]:
            probs.append(f"{k}={v!r} not in enum")
    return probs


def fold(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", s).strip()


def assistant_completion(tok, messages, tool_ids):
    """The exact text the model must generate for the last assistant message (training target), from the template:
    render(all) minus render(prefix, add_generation_prompt)."""
    full = tok.apply_chat_template(to_template_messages(messages), tools=__import__("tools_ios").schemas(tool_ids),
                                   tokenize=False, add_generation_prompt=False, enable_thinking=False)
    prompt = render(tok, messages[:-1], tool_ids)
    assert full.startswith(prompt), "template is not prefix-stable here"
    comp = full[len(prompt):]
    assert comp.endswith("<|im_end|>\n"), repr(comp[-30:])
    return prompt, comp[: -len("\n")]
