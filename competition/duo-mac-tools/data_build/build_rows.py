"""Build the SFT rows for Halo from the open-weight teachers' cases. No Claude output goes in.

    python3 data_build/build_rows.py --out build/train.jsonl [--smol 300] [--no-verify]

Inputs (build/, see README-data.md):
  raw-glm5.jsonl      1,259 cases by z-ai/glm-5 (OpenRouter), written for Duo's w3 run with the same recipe
  raw-deepseek.jsonl  cases by deepseek.v3.2 (AWS Bedrock), gen_rows.py
  raw-kimi.jsonl      cases by moonshotai.kimi-k2.5 (AWS Bedrock), gen_rows.py
  verify-*.jsonl      a second opinion on every case by openai.gpt-oss-120b (AWS Bedrock), verify.py

Steps, each counted in build/train-stats.json:
  1. schema and catalog checks again (check_cases.problems);
  2. confidence repair: a no-tool gold whose confidence is under 0.5 was written as p(tool); it becomes 1 - c;
  3. grounding: every file, files and folder argument must appear in the moment (files, screen, window, recent, user);
  4. duplicates (same user words and screen start) dropped;
  5. overlap with every held-out set dropped: the 240, the 76 and the fresh seeds used for scoring (same user words,
     or token Jaccard of 0.5 or more on user words, screen start and window), as in Duo's w3 build;
  6. second opinion: a case is dropped when the writer's gold wants a tool and the verifier answers no tool, or both
     want a tool and they differ. A no-tool gold is kept whatever the verifier says (it over-offers: 6 unwanted
     offers on the 76-case check slice);
  7. render: system + user = toolcat.render(case, cands_for(case)), the exact prompt the eval sends; the assistant
     turn is the gold answer as one JSON object (toolcat.dump_answer).
Optionally --smol N general instruction rows from HuggingFaceTB/smoltalk (smol-constraints, answers by
Qwen2.5-72B-Instruct), to keep instruction following, as in the first entry.
"""
import argparse
import json
import pathlib
import random
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from duo_mac_tools import check_cases, gen_fresh  # noqa: E402
from duo_mac_tools import toolcat as tc  # noqa: E402

TEACHERS = {"glm5": "raw-glm5.jsonl", "deepseek": "raw-deepseek.jsonl", "kimi": "raw-kimi.jsonl"}
FRESH_SEEDS = (101, 102, 103)


def sig(c):
    return set(tc.tokens((c.get("user") or "") + " " + (c.get("screen") or "")[:300] + " " + (c.get("window") or "")))


def held_out():
    held = []
    for n in ("eval-240-cases.jsonl", "check-76-cases.jsonl"):
        held += [json.loads(l) for l in open(ROOT / "data" / n)]
    for s in FRESH_SEEDS:
        held += gen_fresh.generate(s, 100)
    return held


def grounded(c):
    g = c["gold"]
    if not g.get("tool"):
        return True
    ctx = tc.fold(" ".join([json.dumps(c.get("files") or [], ensure_ascii=False), c.get("screen") or "", c.get("window") or "",
                            " ".join(c.get("recent") or []), c.get("user") or ""]))
    fields = {f["name"]: f for f in tc.CATALOG[g["tool"]]["inputs"]}
    for k, v in (g.get("args") or {}).items():
        t = fields.get(k, {}).get("type")
        if t not in ("file", "files", "folder"):
            continue
        for x in (v if isinstance(v, list) else [v]):
            if not isinstance(x, str):
                return False
            name = tc.fold(x.rstrip("/").split("/")[-1])
            if t == "folder" and x.startswith("~"):
                continue
            if name and name not in ctx:
                return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", default=str(HERE / "build"))
    ap.add_argument("--out", default=str(HERE / "build" / "train.jsonl"))
    ap.add_argument("--smol", type=int, default=300)
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    b = pathlib.Path(a.build)
    held = held_out()
    held_users = {tc.fold(c["user"]).strip() for c in held if c.get("user")}
    held_sigs = [sig(c) for c in held]
    stats, rows, seen = {}, [], set()
    for teacher, fn in TEACHERS.items():
        st = Counter()
        cases = [json.loads(l) for l in open(b / fn)] if (b / fn).exists() else []
        ver = {}
        vf = b / f"verify-{teacher}.jsonl"
        if vf.exists():
            ver = {v["id"]: v for v in map(json.loads, open(vf))}
        st["raw"] = len(cases)
        for c in cases:
            if check_cases.problems(c):
                st["drop_schema"] += 1
                continue
            g = c["gold"]
            try:
                conf = float(g.get("confidence", 0.9))
            except (TypeError, ValueError):
                conf = 0.9
            if not g.get("tool") and conf < 0.5:
                conf = 1 - conf
                st["confidence_repaired"] += 1
            g["confidence"] = round(min(0.99, max(0.5, conf)), 2)
            if not grounded(c):
                st["drop_ungrounded"] += 1
                continue
            key = tc.fold((c.get("user") or "") + (c.get("screen") or "")[:200])
            if key in seen:
                st["drop_duplicate"] += 1
                continue
            seen.add(key)
            if c.get("user") and tc.fold(c["user"]).strip() in held_users:
                st["drop_heldout_overlap"] += 1
                continue
            s = sig(c)
            if len(s) >= 4 and any(h and len(s & h) / len(s | h) >= 0.5 for h in held_sigs):
                st["drop_heldout_overlap"] += 1
                continue
            if not a.no_verify:
                v = ver.get(c["id"])
                if v is None:
                    st["drop_unverified"] += 1
                    continue
                vt = v.get("tool") if isinstance(v.get("tool"), str) and v.get("tool") not in ("", "null", "none") else None
                if g.get("tool") and vt != g["tool"]:
                    st["drop_verifier_disagrees"] += 1
                    continue
            cands = tc.cands_for(c)
            msgs = tc.render(c, cands) + [{"role": "assistant", "content": tc.dump_answer(tc.gold_answer(c))}]
            rows.append({"id": c["id"], "task": "tool", "teacher": c.get("model") or teacher, "kind": c["kind"], "lang": c["lang"],
                         "mode": c["mode"], "wants_tool": bool(g.get("tool")), "messages": msgs})
            st["kept"] += 1
            st["kept_tool" if g.get("tool") else "kept_none"] += 1
        stats[teacher] = dict(st)
        print(teacher, dict(st))
    if a.smol:
        from datasets import load_dataset
        ds = load_dataset("HuggingFaceTB/smoltalk", "smol-constraints", split="train").shuffle(seed=a.seed).select(range(a.smol))
        for i, r in enumerate(ds):
            msgs = [{"role": m["role"], "content": m["content"]} for m in r["messages"]]
            if msgs[-1]["role"] != "assistant":
                continue
            rows.append({"id": f"smol-{i:04d}", "task": "general", "teacher": "HuggingFaceTB/smoltalk smol-constraints (Qwen2.5-72B-Instruct)",
                         "kind": "general", "lang": "en", "mode": "chat", "wants_tool": False, "messages": msgs})
        stats["smoltalk"] = {"kept": a.smol}
    random.Random(a.seed).shuffle(rows)
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tool_rows = [r for r in rows if r["task"] == "tool"]
    stats["total"] = {"rows": len(rows), "tool_rows": len(tool_rows), "want_tool": sum(r["wants_tool"] for r in tool_rows),
                      "es": sum(r["lang"] == "es" for r in tool_rows), "offer_mode": sum(r["mode"] == "offer" for r in tool_rows),
                      "kinds": dict(Counter(r["kind"] for r in tool_rows))}
    json.dump(stats, open(pathlib.Path(a.out).with_name(pathlib.Path(a.out).stem + "-stats.json"), "w"), indent=1)
    print(json.dumps(stats["total"]))


if __name__ == "__main__":
    main()
