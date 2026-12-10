"""Score a model on Duo's Mac tool-decision eval, base and adapter in one job.

    python3 -m duo_mac_tools.eval --model google/gemma-4-E4B-it [--adapter <lora dir or Hub id>] --seeds 3 --out <dir>

Each case is one moment on the user's Mac (mode, language, app, window, screen text, recent activity, files, the
user's words) and 8 candidate tools from Duo's 333-tool catalog (toolcat.cands_for: BM25 retrieval, the gold tool put
in when retrieval missed it, so the eval scores the decision, not the retriever). The model answers with one JSON
object: {"tool","args","confirm","confidence"} or {"tool": null}. score.py checks it against the gold and the
tool's manifest; the headline is decision accuracy (no tool when none is wanted, or the right tool with arguments
the app would accept).

What it does:
  1. starts `vllm serve` for the model (and the adapter, with --enable-lora) on an OpenAI-compatible endpoint, or
     talks to a server you already run (--policy openai --base-url ...);
  2. renders each prompt with the model's own chat template (system + user, add_generation_prompt, thinking off)
     and sends the finished text to /v1/completions, so the server adds nothing;
  3. scores every seed and prints decision accuracy and the other metrics per suite, per seed and the mean.

Suites: the 240 held-out cases (data/eval-240-cases.jsonl) and the 76-case check slice (data/check-76-cases.jsonl)
by default, plus --fresh-seed N (gen_fresh: new template items for that seed). Greedy decoding by default, as in the
published runs: seeds then differ only if --temperature > 0 or the server is not deterministic.
"""
import argparse
import atexit
import json
import os
import shlex
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SUITES = [os.path.join(ROOT, "data", "eval-240-cases.jsonl"), os.path.join(ROOT, "data", "check-76-cases.jsonl")]
SERVED_BASE, SERVED_ADAPTER = "base", "duo"
LORA_RANKS = (8, 16, 32, 64, 128, 256, 320, 512)
METRICS = ("decision_accuracy", "offer_precision", "offer_recall", "offer_f1", "tool_accuracy", "args_valid", "args_match",
           "confirm_right", "parse_rate", "brier", "ece")


def _post(url, body, key, timeout=600, retries=3):
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "Authorization": "Bearer " + (key or "none")})
    err = None
    for k in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}: {e.read()[:300].decode(errors='replace')}"
            if e.code < 500 and e.code != 429:
                break
        except Exception as e:
            err = repr(e)
        time.sleep(2 * (k + 1))
    raise RuntimeError(f"POST {url} failed: {err}")


class Renderer:
    """The model's chat template, thinking off: the exact prompt text the model gets, and the stop strings."""

    def __init__(self, tokenizer):
        from transformers import AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(tokenizer)
        t = self.tok.chat_template or ""
        self.stop = [s for s in ("<turn|>", "<end_of_turn>", "<|im_end|>", "<eos>") if s in t or s == "<eos>"]

    def __call__(self, messages):
        return self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=False)


class Policy:
    def __init__(self, base_url, model, key, renderer, max_tokens, temperature, seed, extra, timeout):
        self.url, self.model, self.key, self.r = base_url.rstrip("/"), model, key, renderer
        self.max_tokens, self.temperature, self.seed, self.extra, self.timeout = max_tokens, temperature, seed, extra, timeout

    def __call__(self, messages):
        base = {"model": self.model, "max_tokens": self.max_tokens, "temperature": self.temperature, "seed": self.seed}
        if self.r is not None:
            body = dict(base, prompt=self.r(messages), stop=self.r.stop, **self.extra)
            res = _post(self.url + "/completions", body, self.key, self.timeout)
            text = res["choices"][0]["text"]
        else:
            body = dict(base, messages=messages, **self.extra)
            res = _post(self.url + "/chat/completions", body, self.key, self.timeout)
            text = res["choices"][0]["message"].get("content") or ""
        u = res.get("usage") or {}
        return text, {"in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0)}


# ----------------------------------------------------------------------------------------------- vLLM
def resolve_adapter(adapter):
    if os.path.isdir(adapter):
        return adapter
    from huggingface_hub import snapshot_download
    return snapshot_download(adapter)


def adapter_rank(adapter, default=32):
    try:
        r = int(json.load(open(os.path.join(adapter, "adapter_config.json")))["r"])
    except (OSError, KeyError, ValueError):
        return default
    return next((x for x in LORA_RANKS if x >= r), r)


def vllm_command(a):
    cmd = ["vllm", "serve", a.model, "--served-model-name", SERVED_BASE, "--port", str(a.port), "--host", "127.0.0.1",
           "--dtype", a.dtype, "--max-model-len", str(a.max_model_len), "--gpu-memory-utilization", str(a.gpu_memory_utilization),
           "--limit-mm-per-prompt", json.dumps({"image": 0, "audio": 0})]
    if a.adapter:
        cmd += ["--enable-lora", "--max-lora-rank", str(a.max_lora_rank or adapter_rank(a.adapter)),
                "--lora-modules", f"{SERVED_ADAPTER}={a.adapter}"]
    return cmd + a.vllm_arg


class Server:
    def __init__(self, cmd, log, url, timeout):
        self.log = open(log, "w")
        self.proc = subprocess.Popen(cmd, stdout=self.log, stderr=subprocess.STDOUT, start_new_session=True)
        atexit.register(self.stop)
        t0 = time.time()
        while True:
            if self.proc.poll() is not None:
                raise SystemExit(f"vllm exited with {self.proc.returncode} before it was ready; see {log}")
            try:
                urllib.request.urlopen(url + "/models", timeout=5).read()
                break
            except Exception:
                if time.time() - t0 > timeout:
                    self.stop()
                    raise SystemExit(f"vllm not ready after {timeout}s; see {log}")
                time.sleep(5)
        print(f"vllm ready after {time.time() - t0:.0f}s", flush=True)

    def stop(self):
        if self.proc.poll() is None:
            import signal
            try:
                os.killpg(self.proc.pid, signal.SIGTERM)
                self.proc.wait(60)
            except Exception:
                try:
                    os.killpg(self.proc.pid, signal.SIGKILL)
                except Exception:
                    pass


def probe_adapter(base_url, key, renderer, prompts, n=12, max_tokens=120):
    """Fail loudly if the adapter answers exactly like the base on n prompts: then vLLM ignored its weights."""
    same = 0
    for p in prompts[:n]:
        outs = [_post(base_url + "/completions", {"model": m, "prompt": renderer(p), "max_tokens": max_tokens, "temperature": 0,
                                                   "stop": renderer.stop}, key)["choices"][0]["text"] for m in (SERVED_BASE, SERVED_ADAPTER)]
        same += outs[0] == outs[1]
    print(f"adapter probe: {same}/{min(n, len(prompts))} identical answers base vs adapter", flush=True)
    if same == min(n, len(prompts)):
        raise SystemExit("ADAPTER PROBE FAILED: the adapter answers like the base on every probe prompt. Not scoring.")


# ----------------------------------------------------------------------------------------------- run + report
def load(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def run_suite(cases, prompts, policy, workers, out_dir, label):
    from . import score
    os.makedirs(out_dir, exist_ok=True)
    answers, lock, done = [None] * len(cases), threading.Lock(), [0]

    def one(i):
        t0 = time.time()
        try:
            text, usage = policy(prompts[i])
            err = None
        except Exception as e:
            text, usage, err = "", {}, repr(e)[:300]
        answers[i] = {"id": cases[i]["id"], "text": text, "usage": usage, "latency_s": round(time.time() - t0, 3), **({"error": err} if err else {})}
        with lock:
            done[0] += 1
            if done[0] % 80 == 0 or done[0] == len(cases):
                print(f"  {label}: {done[0]}/{len(cases)}", flush=True)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, range(len(cases))))
    summ, rows = score.score(cases, answers)
    with open(os.path.join(out_dir, "answers.jsonl"), "w") as f:
        for a, r in zip(answers, rows):
            f.write(json.dumps({**a, "judged": r}, ensure_ascii=False) + "\n")
    summ["errors"] = sum(1 for a in answers if a.get("error"))
    summ["tokens_out_mean"] = round(sum(a["usage"].get("out", 0) for a in answers) / max(1, len(answers)), 1)
    json.dump(summ, open(os.path.join(out_dir, "summary.json"), "w"), indent=1)
    return summ


def table(name, n, per_seed):
    keys = ["all"] + sorted(k for k in per_seed[0] if k.startswith(("kind=", "lang=", "mode=")))
    lines = [f"{name}: {n} cases, {len(per_seed)} seed(s); decision accuracy (whole case right), percent",
             f"{'slice':<16} {'n':>4}  " + "  ".join(f"seed{i + 1:<3}" for i in range(len(per_seed))) + "    mean"]
    for k in keys:
        vals = [100 * (s[k]["decision_accuracy"] or 0) for s in per_seed]
        lines.append(f"{k:<16} {per_seed[0][k]['n']:>4}  " + "  ".join(f"{v:7.1f}" for v in vals) + f"  {statistics.mean(vals):6.1f}")
    lines.append("")
    for m in METRICS[1:]:
        vals = [s["all"][m] for s in per_seed]
        if all(v is not None for v in vals):
            lines.append(f"{m:<16}       " + "  ".join(f"{v:7.3f}" for v in vals) + f"  {statistics.mean(vals):6.3f}")
    lines.append(f"{'unwanted offers':<16}       " + "  ".join(f"{s['all']['fp']:>7}" for s in per_seed))
    return "\n".join(lines)


def parser():
    ap = argparse.ArgumentParser(prog="python -m duo_mac_tools.eval", description=__doc__.split("\n\n")[0])
    ap.add_argument("--model", required=True)
    ap.add_argument("--adapter")
    ap.add_argument("--tokenizer")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--items", nargs="+", default=SUITES)
    ap.add_argument("--fresh-seed", type=int, action="append", default=[])
    ap.add_argument("--fresh-n", type=int, default=100)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--policy", choices=["vllm", "openai"], default="vllm")
    ap.add_argument("--base-url")
    ap.add_argument("--api-key", default=os.environ.get("OPENAI_API_KEY", "none"))
    ap.add_argument("--render", choices=["local", "server"])
    ap.add_argument("--extra-body", default="")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=300)
    ap.add_argument("--workers", type=int)
    ap.add_argument("--request-timeout", type=int, default=600)
    ap.add_argument("--port", type=int, default=8123)
    ap.add_argument("--dtype", default="bfloat16")
    ap.add_argument("--max-model-len", type=int, default=6144)
    ap.add_argument("--gpu-memory-utilization", type=float, default=0.85)
    ap.add_argument("--max-lora-rank", type=int)
    ap.add_argument("--vllm-arg", action="append", default=[])
    ap.add_argument("--server-timeout", type=int, default=1800)
    ap.add_argument("--skip-base", action="store_true")
    ap.add_argument("--no-probe", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    return ap


def main(argv=None):
    from . import toolcat as tc
    a = parser().parse_args(argv)
    a.render = a.render or ("local" if a.policy == "vllm" else "server")
    a.tokenizer = a.tokenizer or a.model
    if a.adapter and not a.dry_run:
        a.adapter = resolve_adapter(a.adapter)
    a.workers = a.workers or (32 if a.policy == "vllm" else 1)
    extra = json.loads(a.extra_body) if a.extra_body else {}
    if a.render == "server":
        extra.setdefault("chat_template_kwargs", {"enable_thinking": False})
    base_url = a.base_url or f"http://127.0.0.1:{a.port}/v1"
    models = ([] if a.adapter and a.skip_base else [(SERVED_BASE, "base")]) + ([(SERVED_ADAPTER, "adapter")] if a.adapter else [])
    if a.policy == "openai":
        models = [(a.model, a.model)]
    if a.dry_run:
        print(shlex.join(vllm_command(a)) if a.policy == "vllm" else f"server {base_url}")
        return 0
    os.makedirs(a.out, exist_ok=True)
    suites = [(os.path.basename(f).replace("-cases.jsonl", "").replace(".jsonl", ""), load(f)) for f in a.items]
    for s in a.fresh_seed:
        from . import gen_fresh
        suites.append((f"fresh-seed{s}", gen_fresh.generate(s, a.fresh_n)))
    if a.limit:
        suites = [(n, c[: a.limit]) for n, c in suites]
    suites = [(n, c, [tc.render(x, tc.cands_for(x)) for x in c]) for n, c in suites]
    renderer = Renderer(a.tokenizer) if a.render == "local" else None
    if renderer:
        print("stop strings:", renderer.stop, "\nfirst prompt as the model sees it:\n" + renderer(suites[0][2][0])[-700:], flush=True)
    server = None
    if a.policy == "vllm":
        cmd = vllm_command(a)
        print("starting:", shlex.join(cmd), flush=True)
        server = Server(cmd, os.path.join(a.out, "vllm.log"), base_url, a.server_timeout)
    report, text = {"args": {k: v for k, v in vars(a).items() if k != "api_key"}, "models": {}}, []
    try:
        if a.adapter and a.policy == "vllm" and not a.no_probe:
            probe_adapter(base_url, a.api_key, renderer, suites[0][2])
        for name, label in models:
            report["models"][label] = {}
            for sname, cases, prompts in suites:
                per_seed = []
                for s in range(1, a.seeds + 1):
                    pol = Policy(base_url, name, a.api_key, renderer, a.max_tokens, a.temperature, s, extra, a.request_timeout)
                    per_seed.append(run_suite(cases, prompts, pol, a.workers, os.path.join(a.out, label, sname, f"seed{s}"), f"{label}/{sname}/seed{s}"))
                t = table(f"[{label}] {sname}", len(cases), per_seed)
                print("\n" + t + "\n", flush=True)
                text.append(t)
                report["models"][label][sname] = {"per_seed": [p["all"] for p in per_seed],
                                                  "mean_decision_accuracy": round(100 * statistics.mean(p["all"]["decision_accuracy"] for p in per_seed), 1)}
    finally:
        if server:
            server.stop()
    json.dump(report, open(os.path.join(a.out, "summary.json"), "w"), indent=1, ensure_ascii=False)
    open(os.path.join(a.out, "report.txt"), "w").write("\n\n".join(text) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
