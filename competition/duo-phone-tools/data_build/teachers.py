"""Open-weight teacher policies for loop.run_item, on AWS Bedrock (Converse API, boto3, us-east-1). No Claude and no
closed model is reachable from here: only the models in PRICE can be called. Same system prompt and the same tool
schemas for all of them. Every call's tokens are priced (list prices, USD per million tokens, estimates) and added
to SPEND_FILE; past CAP every policy raises Budget.

    models (all open weights): GLM-5 (Z.AI), Kimi K2.5 (Moonshot), DeepSeek V3.2, gpt-oss-120b (OpenAI), Qwen3-Next-80B
"""
import json
import os
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SPEND_FILE = os.environ.get("TEACHER_SPEND", os.path.join(HERE, "spend.json"))
CAP = float(os.environ.get("TEACHER_CAP", "45"))

PRICE = {  # (input, output) USD per million tokens; rounded up from public list prices
    "zai.glm-5": (1.00, 3.20),
    "moonshotai.kimi-k2.5": (0.60, 3.00),
    "deepseek.v3.2": (0.62, 1.85),
    "openai.gpt-oss-120b-1:0": (0.15, 0.60),
    "qwen.qwen3-next-80b-a3b": (0.15, 1.20),
}
SHORT = {k: k.split(".", 1)[1].split(":")[0] for k in PRICE}


class Budget(Exception):
    pass


_lock = threading.Lock()


class _FileLock:
    def __enter__(self):
        import fcntl
        os.makedirs(os.path.dirname(SPEND_FILE), exist_ok=True)
        self.f = open(SPEND_FILE + ".lock", "w")
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a):
        import fcntl
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def _read():
    return json.load(open(SPEND_FILE)) if os.path.exists(SPEND_FILE) else {}


def spend_total():
    with _lock, _FileLock():
        return sum(v["usd"] for v in _read().values())


def add_spend(model, tag, tin, tout):
    pi, po = PRICE[model]
    usd = (tin * pi + tout * po) / 1e6
    with _lock, _FileLock():
        s = _read()
        t = s.setdefault(f"{SHORT[model]}:{tag}", {"calls": 0, "in": 0, "out": 0, "usd": 0.0})
        t["calls"] += 1; t["in"] += tin; t["out"] += tout
        t["usd"] = round(t["usd"] + usd, 5)
        tmp = SPEND_FILE + f".{os.getpid()}.tmp"
        json.dump(s, open(tmp, "w"), indent=1)
        os.replace(tmp, SPEND_FILE)
    return usd


def check_budget():
    if spend_total() >= CAP:
        raise Budget(f"teacher spend reached {CAP} USD")


_bedrock = None


def bedrock():
    global _bedrock
    if _bedrock is None:
        import boto3
        from botocore.config import Config
        _bedrock = boto3.client("bedrock-runtime", region_name="us-east-1",
                                config=Config(read_timeout=300, retries={"max_attempts": 8, "mode": "adaptive"}))
    return _bedrock


def to_converse(messages):
    """Our transcript -> (system, Converse messages). Tool results are `toolResult` blocks, grouped in one user turn."""
    system = [{"text": messages[0]["content"]}]
    out, pending = [], []
    for k, m in enumerate(messages[1:]):
        if m["role"] == "user":
            out.append({"role": "user", "content": [{"text": m["content"]}]})
        elif m["role"] == "assistant":
            blocks = []
            if m.get("content"):
                blocks.append({"text": m["content"]})
            pending = []
            for j, c in enumerate(m.get("tool_calls") or []):
                tid = f"call{k}x{j}"
                pending.append(tid)
                blocks.append({"toolUse": {"toolUseId": tid, "name": c["name"], "input": c["arguments"]}})
            out.append({"role": "assistant", "content": blocks or [{"text": "OK."}]})
        elif m["role"] == "tool":
            tid = pending.pop(0) if pending else f"callx{k}"
            block = {"toolResult": {"toolUseId": tid, "content": [{"text": m["content"] or "(empty)"}]}}
            if out and out[-1]["role"] == "user" and "toolResult" in out[-1]["content"][0]:
                out[-1]["content"].append(block)
            else:
                out.append({"role": "user", "content": [block]})
    return system, out


def policy_for(model, tag="gen", max_tokens=3000, temperature=0.3):
    """model: a key of PRICE (or its SHORT name)."""
    from tools_ios import schemas
    model = next(k for k in PRICE if model in (k, SHORT[k]))

    def policy(messages, tool_ids):
        check_budget()
        system, msgs = to_converse(messages)
        kw = {"modelId": model, "system": system, "messages": msgs,
              "inferenceConfig": {"maxTokens": max_tokens, "temperature": temperature}}
        if tool_ids:
            kw["toolConfig"] = {"tools": [{"toolSpec": {"name": s["function"]["name"], "description": s["function"]["description"],
                                                         "inputSchema": {"json": s["function"]["parameters"]}}} for s in schemas(tool_ids)]}
        o, err = None, None
        for attempt in range(4):
            try:
                o = bedrock().converse(**kw)
                break
            except Exception as e:  # noqa: BLE001
                err = e
                time.sleep(4 * (attempt + 1))
        if o is None:
            raise RuntimeError(f"{model} failed: {str(err)[:200]}")
        u = o.get("usage", {})
        usd = add_spend(model, tag, u.get("inputTokens", 0), u.get("outputTokens", 0))
        blocks = o["output"]["message"]["content"]
        text = "\n".join(b["text"] for b in blocks if "text" in b).strip()
        calls = [{"name": b["toolUse"]["name"], "arguments": b["toolUse"]["input"]} for b in blocks if "toolUse" in b]
        return {"content": text, "tool_calls": calls, "stop": o.get("stopReason"),
                "usage": {"in": u.get("inputTokens", 0), "out": u.get("outputTokens", 0), "usd": usd}}
    return policy
