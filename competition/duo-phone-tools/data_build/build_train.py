"""Verified traces + the tutor-r1 mix -> one training file of pre-rendered rows (prompt, completion), the exact text
the app's MLX path renders (Qwen3.5 template, tools, thinking off). Loss is on the completion only.

    python build_train.py <out.jsonl> [--traces traces.jsonl,...] [--teachers opus,glm] [--tutor path] [--no-tutor]

A trace turn becomes one row per assistant message (the call, then the answer after the result). Rows keep
"teacher" and "writer", and "source" (tool / tutor). Eval overlap is checked again here.
"""
import argparse
import json
import os
import re
from collections import Counter

from transformers import AutoTokenizer

import fmt

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get("TOOL_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"))
TOK = "/Volumes/SSD 2TB/duo-night-2026-12-04/mobile-model/weights/tutor-r1-4bit"
TUTOR = "/Volumes/SSD 2TB/duo-night-2026-12-04/mobile-model/ft/data/train.jsonl"


def clean(m):
    """Keep what the template renders. A call turn's text is dropped: teachers write notes to themselves there
    ("default 60 is fine, call it") or ask and call at once; the student should just call."""
    m = {k: v for k, v in m.items() if k in ("role", "content", "tool_calls", "name")}
    if m["role"] == "assistant" and m.get("tool_calls"):
        m["content"] = ""
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--traces", default="traces.jsonl")
    ap.add_argument("--teachers", default="")
    ap.add_argument("--tutor", default=TUTOR)
    ap.add_argument("--no-tutor", action="store_true")
    a = ap.parse_args()
    tok = AutoTokenizer.from_pretrained(TOK)
    keep = set(a.teachers.split(",")) if a.teachers else None
    evals = [json.loads(l) for l in open(os.path.join(HERE, "eval", "tool_eval.jsonl"))]
    eval_users = {fmt.fold(e["user"]) for e in evals}
    rows, seen, stats = [], set(), Counter()
    used = set()  # one teacher per scenario: the first file (in --traces order) with a fully verified record wins
    for path in a.traces.split(","):
        for line in open(os.path.join(DATA, path)):
            rec = json.loads(line)
            if keep and rec["teacher"] not in keep:
                continue
            if rec["sid"] in used or not rec["turns"] or not all(t["score"]["pass"] for t in rec["turns"]):
                stats["record_failed_or_used"] += 1
                continue
            used.add(rec["sid"])
            for turn in rec["turns"]:
                if not turn["score"]["pass"]:
                    stats["turn_failed"] += 1
                    break
                it = turn["item"]
                if fmt.fold(it["user"]) in eval_users and it["user"].lower() not in ("yes", "sí", "si", "vale"):
                    stats["eval_overlap"] += 1
                    break
                base = [{"role": "system", "content": fmt.SYSTEM}] + [clean(m) for m in it["history"]] + [{"role": "user", "content": it["user"]}]
                tr = [clean(m) for m in turn["transcript"]]
                for k, m in enumerate(tr):
                    if m["role"] != "assistant":
                        continue
                    msgs = base + tr[: k + 1]
                    prompt, comp = fmt.assistant_completion(tok, msgs, it["tools"])
                    key = (prompt[-400:], comp)
                    if key in seen:
                        continue
                    seen.add(key)
                    kind = "call" if m.get("tool_calls") else "text"
                    rows.append({"id": f"{rec['sid']}-{len(rows)}", "source": "tool", "task": rec["kind"], "step": kind,
                                 "teacher": rec["teacher"], "writer": rec["writer"], "lang": rec["lang"],
                                 "prompt": prompt, "completion": comp})
                    stats[f"rows_{rec['kind']}_{rec['teacher']}"] += 1
    n_tool = len(rows)
    if not a.no_tutor:
        for line in open(a.tutor):
            r = json.loads(line)
            prompt = tok.apply_chat_template(r["messages"], tokenize=False, add_generation_prompt=True, enable_thinking=False)
            rows.append({"id": r["id"], "source": "tutor", "task": r["task"], "step": "text", "teacher": r["teacher"],
                         "writer": r.get("teacher"), "lang": "en", "prompt": prompt, "completion": r["completion"] + "<|im_end|>"})
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    s = {"rows": len(rows), "tool_rows": n_tool, "tutor_rows": len(rows) - n_tool,
         "by_teacher": Counter(r["teacher"] for r in rows), "tool_by_task": Counter(r["task"] for r in rows if r["source"] == "tool"),
         "tool_by_step": Counter(r["step"] for r in rows if r["source"] == "tool"), "tool_by_lang": Counter(r["lang"] for r in rows if r["source"] == "tool"),
         "stats": stats}
    json.dump(s, open(re.sub(r"\.jsonl$", "", a.out) + "-stats.json", "w"), indent=1, default=dict)
    print(json.dumps(s, indent=1, default=dict))


if __name__ == "__main__":
    main()
