"""General check of base vs adapter through one vLLM server (the judges' "did it get worse elsewhere" check), plus
fresh sets and efficiency numbers.

    python -m duo_phone_tools.general --model Qwen/Qwen3.5-4B --adapter <dir> --out <dir> [--stages general,fresh,latency]

Stages (all on the same server, base and adapter served side by side, thinking off, temperature 0):
  general  IFEval (strict prompt-level, lm-evaluation-harness's checkers), MMLU-Pro (zero-shot CoT), GSM8K (zero-shot),
           BFCL v3 simple + multiple (AST match, a small re-implementation). Fixed seed samples. Paired bootstrap CIs.
  fresh    --fresh-seed N sets (default 2 3) through eval.run_suite, 3 seeds, base and adapter.
  latency  the 153 items with ONE worker (no queueing), 1 seed: tokens, tool calls and latency per item.
"""
import argparse
import json
import math
import os
import random
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import eval as E  # noqa: E402

NOTHINK = {"enable_thinking": False}


def chat(url, key, model, messages, max_tokens, tools=None):
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": 0, "seed": 1,
            "chat_template_kwargs": NOTHINK}
    if tools:
        body["tools"] = tools
    t0 = time.time()
    r = E._post(url + "/chat/completions", body, key, 900)
    m = r["choices"][0]["message"]
    return m, r.get("usage") or {}, time.time() - t0


def pmap(fn, xs, workers=32):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, xs))


def sample(rows, n, seed):
    rows = list(rows)
    random.Random(seed).shuffle(rows)
    return rows[:n]


def hub(repo, filename):
    from huggingface_hub import hf_hub_download
    return hf_hub_download(repo, filename, repo_type="dataset")


def parquet(repo, filename):
    import pyarrow.parquet as pq
    return pq.read_table(hub(repo, filename)).to_pylist()


# ----------------------------------------------------------------------------------------------- IFEval
def ifeval_items(n, seed):
    rows = [json.loads(l) for l in open(hub("google/IFEval", "ifeval_input_data.jsonl")) if l.strip()]
    return sample(rows, n, seed)


def ifeval_score(doc, response):
    from lm_eval.tasks.ifeval import utils
    r = utils.process_results(doc, [response])
    return bool(r["prompt_level_strict_acc"])


def run_ifeval(url, key, name, items, max_tokens=1280):
    def one(d):
        m, u, _ = chat(url, key, name, [{"role": "user", "content": d["prompt"]}], max_tokens)
        txt = m.get("content") or ""
        return {"id": d["key"], "ok": ifeval_score(d, txt), "out_tokens": u.get("completion_tokens", 0)}
    return pmap(one, items)


# ----------------------------------------------------------------------------------------------- MMLU-Pro
LET = "ABCDEFGHIJ"


def mmlu_items(n, seed):
    return sample(parquet("TIGER-Lab/MMLU-Pro", "data/test-00000-of-00001.parquet"), n, seed)


def mmlu_prompt(d):
    opts = "\n".join(f"{LET[i]}. {o}" for i, o in enumerate(d["options"]))
    return (f"The following is a multiple choice question about {d['category']}. Think step by step, then finish with "
            f"\"The answer is (X)\" where X is the letter of the correct option.\n\nQuestion: {d['question']}\nOptions:\n{opts}")


def mmlu_extract(text):
    m = re.findall(r"answer is\s*\(?\**([A-J])\b", text)
    if m:
        return m[-1]
    m = re.findall(r"\b([A-J])\b", text.split("\n")[-1] if text.strip() else "")
    return m[-1] if m else None


def run_mmlu(url, key, name, items, max_tokens=1536):
    def one(d):
        m, u, _ = chat(url, key, name, [{"role": "user", "content": mmlu_prompt(d)}], max_tokens)
        pred = mmlu_extract(m.get("content") or "")
        return {"id": d["question_id"], "ok": pred == d["answer"], "out_tokens": u.get("completion_tokens", 0)}
    return pmap(one, items)


# ----------------------------------------------------------------------------------------------- GSM8K
def gsm_items(n, seed):
    return sample(parquet("openai/gsm8k", "main/test-00000-of-00001.parquet"), n, seed)


def num(s):
    s = s.replace(",", "").replace("$", "").strip().rstrip(".")
    try:
        return float(s)
    except ValueError:
        return None


def gsm_extract(text):
    m = re.findall(r"####\s*(-?[\d,]*\.?\d+)", text)
    if m:
        return num(m[-1])
    m = re.findall(r"-?\d[\d,]*\.?\d*", text)
    return num(m[-1]) if m else None


def run_gsm(url, key, name, items, max_tokens=1024):
    def one(d):
        q = d["question"] + "\n\nSolve it step by step. End with a final line of the form \"#### <number>\" (digits only)."
        m, u, _ = chat(url, key, name, [{"role": "user", "content": q}], max_tokens)
        gold = num(d["answer"].split("####")[-1])
        pred = gsm_extract(m.get("content") or "")
        return {"id": d["question"][:40], "ok": pred is not None and abs(pred - gold) < 1e-6, "out_tokens": u.get("completion_tokens", 0)}
    return pmap(one, items)


# ----------------------------------------------------------------------------------------------- BFCL v3 simple + multiple
TYPES = {"dict": "object", "float": "number", "tuple": "array", "any": "string", "int": "integer", "bool": "boolean"}


def conv_schema(s):
    if isinstance(s, dict):
        out = {}
        for k, v in s.items():
            if k == "type" and isinstance(v, str):
                out[k] = TYPES.get(v, v)
            else:
                out[k] = conv_schema(v)
        return out
    if isinstance(s, list):
        return [conv_schema(x) for x in s]
    return s


def bfcl_items(n_each, seed):
    out = []
    for kind in ("simple", "multiple"):
        q = [json.loads(l) for l in open(hub("gorilla-llm/Berkeley-Function-Calling-Leaderboard", f"BFCL_v3_{kind}.json")) if l.strip()]
        a = {json.loads(l)["id"]: json.loads(l)["ground_truth"] for l in open(hub("gorilla-llm/Berkeley-Function-Calling-Leaderboard", f"possible_answer/BFCL_v3_{kind}.json")) if l.strip()}
        for d in q:
            d["gt"] = a[d["id"]]
        out += sample(q, n_each, seed)
    return out


def norm(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = unicodedata.normalize("NFKC", v).lower()
        return re.sub(r"[ ,./\\\-_*^\"']", "", s).replace("true", "true")
    if isinstance(v, (list, tuple)):
        return [norm(x) for x in v]
    if isinstance(v, dict):
        return {k: norm(x) for k, x in v.items()}
    return v


def val_ok(v, options):
    nv = norm(v)
    for o in options:
        if nv == norm(o):
            return True
        if isinstance(o, list) and isinstance(v, list) and len(o) == len(v) and all(val_ok(a, [b]) if not isinstance(b, list) else val_ok(a, b) for a, b in zip(v, o)):
            return True
    return False


def bfcl_ok(calls, gt):
    """One expected call (simple/multiple). Name match, every param allowed, every required-by-ground-truth param present."""
    if len(calls) != 1 or len(gt) != 1:
        return False
    (gname, gparams), = gt[0].items()
    c = calls[0]
    if c["name"].replace(".", "_") != gname.replace(".", "_"):
        return False
    args = c["arguments"] if isinstance(c["arguments"], dict) else {}
    for p, opts in gparams.items():
        if p not in args:
            if "" in opts:
                continue
            return False
        if not val_ok(args[p], [o for o in opts if o != ""] or opts):
            return False
    return all(p in gparams for p in args)


def run_bfcl(url, key, name, items, max_tokens=800):
    def one(d):
        fns = d["function"]
        tools = [{"type": "function", "function": {"name": f["name"], "description": f.get("description", ""), "parameters": conv_schema(f["parameters"])}} for f in fns]
        m, u, _ = chat(url, key, name, d["question"][0], max_tokens, tools)
        calls = []
        for c in m.get("tool_calls") or []:
            try:
                a = c["function"]["arguments"]
                a = json.loads(a) if isinstance(a, str) else a
            except ValueError:
                a = {}
            calls.append({"name": c["function"]["name"], "arguments": a})
        return {"id": d["id"], "ok": bfcl_ok(calls, d["gt"]), "out_tokens": u.get("completion_tokens", 0), "calls": calls}
    return pmap(one, items)


# ----------------------------------------------------------------------------------------------- stats
def boot_delta(a, b, B=10000, seed=0):
    """Mean(b) - mean(a) in points, paired over items, with a 95% percentile bootstrap CI. a, b: lists of 0/1."""
    rng = random.Random(seed)
    n = len(a)
    d = [int(y) - int(x) for x, y in zip(a, b)]
    ds = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n * 100 for _ in range(B))
    return sum(d) / n * 100, ds[int(.025 * B)], ds[int(.975 * B)]


def boot_ci(a, B=10000, seed=0):
    rng = random.Random(seed)
    n = len(a)
    ds = sorted(sum(int(a[rng.randrange(n)]) for _ in range(n)) / n * 100 for _ in range(B))
    return sum(int(x) for x in a) / n * 100, ds[int(.025 * B)], ds[int(.975 * B)]


# ----------------------------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen3.5-4B")
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stages", default="general,fresh,latency")
    ap.add_argument("--fresh-seed", type=int, action="append", default=[])
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--n-ifeval", type=int, default=200)
    ap.add_argument("--n-mmlu", type=int, default=500)
    ap.add_argument("--n-gsm", type=int, default=300)
    ap.add_argument("--n-bfcl", type=int, default=100, help="per kind (simple and multiple)")
    ap.add_argument("--sample-seed", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0, help="smoke test: first N of everything")
    ap.add_argument("--port", type=int, default=8123)
    a = ap.parse_args(argv)
    stages = a.stages.split(",")
    a.fresh_seed = a.fresh_seed or [2, 3]
    os.makedirs(a.out, exist_ok=True)

    class V:  # what eval.vllm_command reads
        model = a.model; tokenizer = a.model; port = a.port; dtype = "bfloat16"; max_model_len = 8192
        gpu_memory_utilization = 0.85; vllm_arg = []; max_lora_rank = None
    V.adapter = E.remap_adapter(E.resolve_adapter(a.adapter), a.model)
    E.ensure_node(True)
    url = f"http://127.0.0.1:{a.port}/v1"
    cmd = E.vllm_command(V)
    print("starting:", " ".join(cmd), flush=True)
    server = E.Server(cmd, os.path.join(a.out, "vllm.log"), url, 1800)
    key = "none"
    res = {}
    try:
        main_items = E.load_items(E.MAIN_ITEMS)
        E.probe_adapter(url, key, main_items, a.model)
        if "general" in stages:
            L = a.limit
            suites = {
                "IFEval (strict prompt)": (lambda: ifeval_items(L or a.n_ifeval, a.sample_seed), run_ifeval),
                "MMLU-Pro": (lambda: mmlu_items(L or a.n_mmlu, a.sample_seed), run_mmlu),
                "GSM8K": (lambda: gsm_items(L or a.n_gsm, a.sample_seed), run_gsm),
                "BFCL v3 simple+multiple": (lambda: bfcl_items(L or a.n_bfcl, a.sample_seed), run_bfcl),
            }
            lines = ["| benchmark | n | base | adapter | delta | 95% CI of delta |", "|---|---|---|---|---|---|"]
            for sname, (load, run) in suites.items():
                items = load()
                per = {}
                for label, name in (("base", E.SERVED_BASE), ("adapter", E.SERVED_ADAPTER)):
                    t0 = time.time()
                    per[label] = run(url, key, name, items)
                    print(f"[{label}] {sname}: {sum(r['ok'] for r in per[label])}/{len(items)} in {time.time() - t0:.0f}s", flush=True)
                oa, ob = [r["ok"] for r in per["base"]], [r["ok"] for r in per["adapter"]]
                d, lo, hi = boot_delta(oa, ob)
                (ba, bl, bh), (aa, al, ah) = boot_ci(oa), boot_ci(ob)
                flag = " **DROP**" if hi < 0 else ""
                lines.append(f"| {sname} | {len(items)} | {ba:.1f} [{bl:.1f},{bh:.1f}] | {aa:.1f} [{al:.1f},{ah:.1f}] | {d:+.1f} | [{lo:+.1f}, {hi:+.1f}]{flag} |")
                res[sname] = {"n": len(items), "base": ba, "adapter": aa, "delta": d, "ci": [lo, hi],
                              "out_tokens_mean": {k: sum(r["out_tokens"] for r in v) / len(v) for k, v in per.items()}}
                json.dump(per, open(os.path.join(a.out, f"general_{sname.split()[0]}.json"), "w"))
            open(os.path.join(a.out, "general.md"), "w").write("\n".join(lines) + "\n")
            print("\n" + "\n".join(lines), flush=True)
        if "fresh" in stages:
            for s in a.fresh_seed:
                import gen_fresh
                items = gen_fresh.generate(s, 100)[: a.limit or 100]
                text = []
                for label, name in (("base", E.SERVED_BASE), ("adapter", E.SERVED_ADAPTER)):
                    per_seed = []
                    for sd in range(1, a.seeds + 1):
                        pol = E.Policy(url, name, key, "local", a.model, 600, 0.0, sd, {}, 600)
                        per_seed.append(E.run_suite(items, pol, 16, os.path.join(a.out, label, f"fresh-seed{s}", f"seed{sd}"), f"{label}/fresh-seed{s}/seed{sd}"))
                    t = E.table(f"[{label}] fresh-seed{s}", items, per_seed)
                    print("\n" + t + "\n", flush=True)
                    text.append(t)
                open(os.path.join(a.out, f"fresh-seed{s}.txt"), "w").write("\n\n".join(text) + "\n")
        if "latency" in stages:
            items = main_items[: a.limit or len(main_items)]
            rows = ["| model | items | tokens out / answer | model turns / item | tool calls / item | latency / item (s, 1 worker) |", "|---|---|---|---|---|---|"]
            for label, name in (("base", E.SERVED_BASE), ("adapter", E.SERVED_ADAPTER)):
                pol = E.Policy(url, name, key, "local", a.model, 600, 0.0, 1, {}, 600)
                s = E.run_suite(items, pol, 1, os.path.join(a.out, label, "latency-153", "seed1"), f"{label}/latency")
                n = len(items)
                rows.append(f"| {label} | {n} | {s['tokens_out'] / n:.1f} | {s['model_turns'] / n:.2f} | {s['tool_calls'] / n:.2f} | {s['latency_s_mean']:.2f} (overall {s['overall']:.1f}) |")
            open(os.path.join(a.out, "efficiency.md"), "w").write("\n".join(rows) + "\n")
            print("\n" + "\n".join(rows), flush=True)
    finally:
        server.stop()
    json.dump(res, open(os.path.join(a.out, "general.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
