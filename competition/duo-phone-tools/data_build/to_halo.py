"""Verified traces -> Halo SFT rows (JSONL), plus the render check.

    python to_halo.py build/halo_rows.jsonl --traces traces.jsonl[,more.jsonl] [--check 5]

Selection is the r3 pipeline's (build_train.py): one teacher per scenario (the first file with a fully verified
record wins), every turn of the record must pass the scorer, rows are one per assistant message (the call, then the
answer after the result), deduplicated, and a user turn that overlaps the eval (overlap.py) drops the record.

Row: {"id", "messages", "tools", "task", "step", "lang", "teacher", "writer"}
  messages: OpenAI roles. system, user, assistant (tool_calls = [{"type": "function", "function": {"name",
            "arguments": <JSON text>}}], content ""), tool. The LAST message is the assistant turn to train on
            (train_on_last_assistant_only: true). Every message has the keys role, content, tool_calls, name (null when unused).
  tools:    the 8 offered tools as a JSON string of OpenAI function schemas (a string, because the parameter names differ
            per tool and a JSON column of mixed structs would not load with one Arrow type). Halo's `tools_field` parses it.
Halo config: conversation_field: messages, tools_field: tools, train_on_last_assistant_only: true.

The render check re-parses each row exactly as Halo does (arguments text -> mapping, tools text -> list), renders it with
the Qwen/Qwen3.5-4B chat template (tools=, enable_thinking=False) and compares it byte for byte with fmt.py's rendering
of the original transcript.
"""
import argparse
import json
import os
import re
from collections import Counter

import fmt
from overlap import Checker
from tools_ios import schemas

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("TOOL_DATA", os.path.join(HERE, "build"))
TOKENIZER = os.environ.get("HF_TOKENIZER", "Qwen/Qwen3.5-4B")


def clean(m):
    """As build_train.clean: keep what the template renders; a call turn's text is dropped."""
    m = {k: v for k, v in m.items() if k in ("role", "content", "tool_calls", "name")}
    if m["role"] == "assistant" and m.get("tool_calls"):
        m["content"] = ""
    return m


def to_row_message(m):
    out = {"role": m["role"], "content": m.get("content") or "", "tool_calls": None, "name": None}
    if m["role"] == "assistant" and m.get("tool_calls"):
        out["tool_calls"] = [{"type": "function", "function": {"name": c["name"], "arguments": json.dumps(c["arguments"], ensure_ascii=False)}}
                             for c in m["tool_calls"]]
    if m["role"] == "tool":
        out["name"] = m.get("name")
    return out


def from_row_message(m):
    """What Halo hands the template: arguments parsed into a mapping, unused keys dropped."""
    out = {"role": m["role"], "content": m["content"]}
    if m.get("tool_calls"):
        out["tool_calls"] = [{"type": "function", "function": {"name": c["function"]["name"], "arguments": json.loads(c["function"]["arguments"])}}
                             for c in m["tool_calls"]]
    return out


def render_row(tok, row):
    msgs = [from_row_message(m) for m in row["messages"]]
    return tok.apply_chat_template(msgs[:-1], tools=json.loads(row["tools"]), tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False), \
        tok.apply_chat_template(msgs, tools=json.loads(row["tools"]), tokenize=False, add_generation_prompt=False,
                                enable_thinking=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--traces", default="traces.jsonl")
    ap.add_argument("--teachers", default="")
    ap.add_argument("--max-single", type=int, default=0, help="keep at most N rows of task 'single' (chosen by hash of the scenario id), to keep the r3 mix")
    ap.add_argument("--check", type=int, default=5)
    a = ap.parse_args()
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(TOKENIZER)
    keep = set(a.teachers.split(",")) if a.teachers else None
    ck = Checker()
    rows, seen, used, stats = [], set(), set(), Counter()
    for path in a.traces.split(","):
        for line in open(os.path.join(DATA, path)):
            rec = json.loads(line)
            if keep and rec["teacher"] not in keep:
                continue
            stats["records"] += 1
            if rec.get("error"):
                stats["drop_error"] += 1
                continue
            if rec["sid"] in used:
                stats["drop_scenario_already_used"] += 1
                continue
            if not rec["turns"]:
                stats["drop_no_turns"] += 1
                continue
            if not all(t["score"]["pass"] for t in rec["turns"]):
                stats["drop_failed_execution_or_validity_check"] += 1
                continue
            if any(ck.check(t["item"]["user"]) for t in rec["turns"]):
                stats["drop_eval_overlap"] += 1
                continue
            used.add(rec["sid"])
            stats["records_kept"] += 1
            for turn in rec["turns"]:
                it = turn["item"]
                base = [{"role": "system", "content": fmt.SYSTEM}] + [clean(m) for m in it["history"]] + [{"role": "user", "content": it["user"]}]
                tr = [clean(m) for m in turn["transcript"]]
                for k, m in enumerate(tr):
                    if m["role"] != "assistant":
                        continue
                    msgs = base + tr[: k + 1]
                    prompt, comp = fmt.assistant_completion(tok, msgs, it["tools"])
                    key = (prompt[-400:], comp)
                    if key in seen:
                        stats["drop_duplicate_row"] += 1
                        continue
                    seen.add(key)
                    rows.append({"id": f"{rec['sid']}-{len(rows)}", "messages": [to_row_message(x) for x in msgs],
                                 "tools": json.dumps(schemas(it["tools"]), ensure_ascii=False),
                                 "task": rec["kind"], "step": "call" if m.get("tool_calls") else "text", "lang": rec["lang"],
                                 "teacher": rec["teacher"], "writer": rec["writer"],
                                 "_fmt": prompt + comp})
                    stats[f"rows_{rec['kind']}"] += 1
    if a.max_single:
        import hashlib
        singles = sorted({r["id"].rsplit("-", 1)[0] for r in rows if r["task"] == "single"}, key=lambda x: hashlib.md5(x.encode()).hexdigest())
        keep_s, n = set(), 0
        cnt = Counter(r["id"].rsplit("-", 1)[0] for r in rows if r["task"] == "single")
        for sid in singles:
            if n >= a.max_single:
                break
            keep_s.add(sid); n += cnt[sid]
        before = len(rows)
        rows = [r for r in rows if r["task"] != "single" or r["id"].rsplit("-", 1)[0] in keep_s]
        stats["drop_single_downsample_to_keep_mix"] = before - len(rows)
    # Render check: every row, byte for byte; the first N are saved as examples.
    bad, examples = 0, []
    for r in rows:
        p, full = render_row(tok, r)
        ok = (full == r["_fmt"] + "\n")
        bad += not ok
        if len(examples) < a.check:
            examples.append({"id": r["id"], "match": ok, "rendered": full})
    for r in rows:
        del r["_fmt"]
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summ = {"rows": len(rows), "records_kept": stats["records_kept"], "by_task": Counter(r["task"] for r in rows),
            "by_step": Counter(r["step"] for r in rows), "by_lang": Counter(r["lang"] for r in rows),
            "by_teacher": Counter(r["teacher"] for r in rows), "stats": stats, "render_check": {"tokenizer": TOKENIZER,
            "rows_checked": len(rows), "mismatches": bad}}
    base = re.sub(r"\.jsonl$", "", a.out)
    json.dump(summ, open(base + "-stats.json", "w"), indent=1, default=dict)
    json.dump(examples, open(base + "-render-check.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(summ, indent=1, default=dict))


if __name__ == "__main__":
    main()
