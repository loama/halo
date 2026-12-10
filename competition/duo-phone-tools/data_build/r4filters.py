"""Extra keep-checks for run 4 traces: the system prompt asks for one to three short sentences from the result, and run 4 rows
must not end with a question or a closing offer-to-ask (clarify behaviour stays as in run 3)."""
import re

LIMITS = {"single": (3, 350), "error": (3, 350), "multi_step": (4, 480), "no_tool": (99, 1500)}


def final_of(tr):
    t = [m.get("content") or "" for m in tr if m["role"] == "assistant"]
    return t[-1].strip() if t else ""


def style_problems(cat, tr):
    text = final_of(tr)
    if not text:
        return []
    calls = any(m.get("tool_calls") for m in tr if m["role"] == "assistant")
    if calls and tr[-1].get("tool_calls"):
        return []
    out = []
    if "?" in text or "¿" in text:
        out.append("answer contains a question")
    n_sent, n_chars = LIMITS.get(cat, (99, 99999))
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    if cat != "no_tool" and (len(sents) > n_sent or len(text) > n_chars):
        out.append(f"answer too long ({len(sents)} sentences, {len(text)} chars)")
    if cat == "no_tool" and len(text) > n_chars:
        out.append("answer too long")
    return out
