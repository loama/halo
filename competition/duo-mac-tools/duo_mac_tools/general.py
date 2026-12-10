"""General check of base vs adapter through one vLLM server (did it get worse elsewhere), plus fresh sets.

    python -m duo_mac_tools.general --model google/gemma-4-E4B-it --adapter <dir> --out <dir> [--stages general,fresh]

Stages (one server, base and adapter served side by side, thinking off, temperature 0, prompts rendered with the
model's own chat template and sent to /v1/completions, as in eval.py):
  general  IFEval (strict prompt-level, lm-evaluation-harness's checkers), MMLU-Pro (zero-shot CoT), GSM8K (zero-shot),
           BFCL v3 simple + multiple (AST match; the tools go in through the chat template's `tools`, and the call is
           read from Gemma's own <|tool_call>call:name{...}<tool_call|> syntax). Fixed seed samples, paired bootstrap CIs.
           The benchmark code is the first entry's (duo_phone_tools/general.py), unchanged.
  fresh    --fresh-seed N sets (default 102 103) through eval.run_suite, 3 seeds, base and adapter.
"""
import argparse
import json
import os
import random
import re
import statistics
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor

from . import eval as E

R = None  # eval.Renderer, set in main


def chat(url, key, model, messages, max_tokens, tools=None):
    prompt = R.tok.apply_chat_template(messages, tools=tools, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    body = {"model": model, "prompt": prompt, "max_tokens": max_tokens, "temperature": 0, "seed": 1,
            "stop": R.stop + (["<|tool_response>"] if tools else []),
            # keep Gemma's <|tool_call> markers in the text (vLLM drops special tokens by default)
            "skip_special_tokens": False}
    t0 = time.time()
    r = E._post(url + "/completions", body, key, 900)
    return {"content": r["choices"][0]["text"]}, r.get("usage") or {}, time.time() - t0


def _gemma_value(s, i):
    """One value of Gemma's call syntax at s[i]: <|"|>string<|"|>, {k:v,...}, [v,...], or a bare number/bool/null."""
    Q = '<|"|>'
    if s.startswith(Q, i):
        j = s.index(Q, i + len(Q))
        return s[i + len(Q):j], j + len(Q)
    if s[i] == "{":
        out, i = {}, i + 1
        while s[i] != "}":
            k = re.match(r"\s*(?:<\|\"\|>)?([^:<]+?)(?:<\|\"\|>)?\s*:", s[i:])
            key = k.group(1).strip()
            out[key], i = _gemma_value(s, i + k.end())
            if s[i] == ",":
                i += 1
        return out, i + 1
    if s[i] == "[":
        out, i = [], i + 1
        while s[i] != "]":
            v, i = _gemma_value(s, i)
            out.append(v)
            if s[i] == ",":
                i += 1
        return out, i + 1
    m = re.match(r"[^,}\]]+", s[i:])
    tok = m.group(0).strip()
    try:
        v = json.loads(tok)
    except ValueError:
        v = tok
    return v, i + m.end()


def gemma_calls(text):
    calls = []
    for m in re.finditer(r"<\|tool_call>call:([\w.\-]+)(\{.*?\})(?:<tool_call\|>|$)", text, re.S):
        try:
            args, _ = _gemma_value(m.group(2), 0)
        except Exception:
            args = {}
        calls.append({"name": m.group(1), "arguments": args if isinstance(args, dict) else {}})
    return calls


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
        return {"id": d["key"], "ok": ifeval_score(d, txt), "out_tokens": u.get("completion_tokens", 0), "raw": txt[:1500]}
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
        calls = gemma_calls(m.get("content") or "")
        raw = m.get("content") or ""
        return {"id": d["id"], "ok": bfcl_ok(calls, d["gt"]), "out_tokens": u.get("completion_tokens", 0), "calls": calls, "raw": raw[:600]}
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
    global R
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="google/gemma-4-E4B-it")
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--stages", default="general,fresh")
    ap.add_argument("--fresh-seed", type=int, action="append", default=[])
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--n-ifeval", type=int, default=200)
    ap.add_argument("--n-mmlu", type=int, default=500)
    ap.add_argument("--n-gsm", type=int, default=300)
    ap.add_argument("--n-bfcl", type=int, default=100, help="per kind (simple and multiple)")
    ap.add_argument("--sample-seed", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0, help="smoke test: first N of everything")
    ap.add_argument("--port", type=int, default=8123)
    ap.add_argument("--benchmarks", default="IFEval,MMLU-Pro,GSM8K,BFCL", help="comma list, first word of each benchmark name")
    a = ap.parse_args(argv)
    stages = a.stages.split(",")
    a.fresh_seed = a.fresh_seed or [102, 103]
    os.makedirs(a.out, exist_ok=True)
    va = E.parser().parse_args(["--model", a.model, "--adapter", E.resolve_adapter(a.adapter), "--out", a.out,
                                "--port", str(a.port), "--max-model-len", "8192"])
    R = E.Renderer(a.model)
    url = f"http://127.0.0.1:{a.port}/v1"
    cmd = E.vllm_command(va)
    print("starting:", " ".join(cmd), flush=True)
    server = E.Server(cmd, os.path.join(a.out, "vllm.log"), url, 1800)
    key = "none"
    res = {}
    try:
        from . import toolcat as tc
        probe = [tc.render(c, tc.cands_for(c)) for c in E.load(E.SUITES[0])]
        E.probe_adapter(url, key, R, probe)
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
                if sname.split()[0] not in a.benchmarks.split(","):
                    continue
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
            from . import gen_fresh
            for s in a.fresh_seed:
                cases = gen_fresh.generate(s, 100)[: a.limit or 100]
                prompts = [tc.render(c, tc.cands_for(c)) for c in cases]
                text = []
                for label, name in (("base", E.SERVED_BASE), ("adapter", E.SERVED_ADAPTER)):
                    per_seed = []
                    for sd in range(1, a.seeds + 1):
                        pol = E.Policy(url, name, key, R, 300, 0.0, sd, {}, 600)
                        per_seed.append(E.run_suite(cases, prompts, pol, 32, os.path.join(a.out, label, f"fresh-seed{s}", f"seed{sd}"), f"{label}/fresh-seed{s}/seed{sd}"))
                    t = E.table(f"[{label}] fresh-seed{s}", len(cases), per_seed)
                    print("\n" + t + "\n", flush=True)
                    text.append(t)
                    res[f"fresh-seed{s}/{label}"] = round(100 * statistics.mean(p["all"]["decision_accuracy"] for p in per_seed), 1)
                open(os.path.join(a.out, f"fresh-seed{s}.txt"), "w").write("\n\n".join(text) + "\n")
    finally:
        server.stop()
    json.dump(res, open(os.path.join(a.out, "general.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
