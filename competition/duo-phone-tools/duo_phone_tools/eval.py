"""One command to score a model on Duo's iPhone tool eval, on Linux or macOS.

    python -m duo_phone_tools.eval --model <hf id or local path> [--adapter <lora dir>] --seeds 3 --out <dir>

What it does:
  1. starts `vllm serve` for the model (and the adapter, with --enable-lora) on an OpenAI-compatible endpoint
     (--policy vllm, the default); or talks to any OpenAI-compatible server you already run (--policy openai
     --base-url http://host:port/v1);
  2. runs every item through loop.run_item: the model answers, each tool call it makes runs on the mock phone (the
     real tool scripts in node, tools/packages), the result goes back as a tool message, up to 4 model turns;
  3. scores each transcript with scorer.score and prints the pass rate per category, per seed and the mean.

Prompts are rendered exactly like fmt.py (the app's contract): Qwen3.5's own chat template with `tools=` (8 offered
tools per item), enable_thinking=False, tool calls in Qwen's XML function format. With --policy vllm that happens
here, with the model's tokenizer, and the finished prompt goes to /v1/completions, so the server adds nothing. With
--policy openai the server renders the template from messages and `tools` (--render local sends our rendered
prompt to /v1/completions instead, needs --tokenizer).

Greedy decoding (temperature 0) is the default, as in the published runs; --seeds N then re-runs with seeds
1..N (they differ only if --temperature > 0, or if the server is not deterministic). --dry-run prints the exact
commands and does nothing.
"""
import argparse
import atexit
import json
import os
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

MAIN_ITEMS = os.path.join(ROOT, "data", "tool_eval.jsonl")
STOP = ["<|im_end|>"]
SERVED_BASE, SERVED_ADAPTER = "base", "duo"
LORA_RANKS = (8, 16, 32, 64, 128, 256, 320, 512)  # what vLLM takes for --max-lora-rank


# ----------------------------------------------------------------------------------------------- node
def ensure_node(install=True):
    """Tool scripts run in node: see mock_exec.find_node (DUO_NODE, PATH, or a pip-installed wheel)."""
    import mock_exec
    if not install:
        os.environ["DUO_NO_INSTALL_NODE"] = "1"
    return mock_exec.find_node(install)


# ----------------------------------------------------------------------------------------------- HTTP policy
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
        except Exception as e:  # connection reset, timeout
            err = repr(e)
        time.sleep(2 * (k + 1))
    raise RuntimeError(f"POST {url} failed: {err}")


def to_openai_messages(messages):
    """Our transcript (assistant {"content","tool_calls":[{"name","arguments"}]}, tool {"content","name"}) ->
    OpenAI chat messages with call ids and JSON-string arguments."""
    out, pending, n = [], [], 0
    for m in messages:
        if m["role"] == "assistant" and m.get("tool_calls"):
            calls = []
            for c in m["tool_calls"]:
                n += 1
                calls.append({"id": f"call_{n}", "type": "function", "function": {"name": c["name"], "arguments": json.dumps(c["arguments"], ensure_ascii=False)}})
            pending = [c["id"] for c in calls]
            out.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": calls})
        elif m["role"] == "tool":
            out.append({"role": "tool", "tool_call_id": pending.pop(0) if pending else f"call_{n}", "content": m["content"]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out


def _args(v):
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            return {}
    return v if isinstance(v, dict) else {}


class Policy:
    """policy(messages, tool_ids) -> {"content", "tool_calls", "raw", "usage"} for loop.run_item."""

    def __init__(self, base_url, model, key, render, tokenizer, max_tokens, temperature, seed, extra_body, timeout):
        self.url, self.model, self.key = base_url.rstrip("/"), model, key
        self.render, self.max_tokens, self.temperature, self.seed = render, max_tokens, temperature, seed
        self.extra, self.timeout = extra_body or {}, timeout
        self.tok = None
        if render == "local":
            from transformers import AutoTokenizer
            self.tok = AutoTokenizer.from_pretrained(tokenizer)

    def __call__(self, messages, tool_ids):
        import fmt
        from tools_ios import schemas
        base = {"model": self.model, "max_tokens": self.max_tokens, "temperature": self.temperature, "seed": self.seed}
        if self.render == "local":
            body = dict(base, prompt=fmt.render(self.tok, messages, tool_ids), stop=STOP, **self.extra)
            r = _post(self.url + "/completions", body, self.key, self.timeout)
            text = r["choices"][0]["text"].split("<|im_end|>")[0]
            visible, calls = fmt.parse(text)
            raw = text
        else:
            body = dict(base, messages=to_openai_messages(messages), tools=schemas(tool_ids), **self.extra)
            r = _post(self.url + "/chat/completions", body, self.key, self.timeout)
            msg = r["choices"][0]["message"]
            raw = msg.get("content") or ""
            visible, calls = fmt.parse(raw)  # a server without a tool parser leaves the XML in the content
            if msg.get("tool_calls"):
                calls = [{"name": c["function"]["name"], "arguments": _args(c["function"].get("arguments"))} for c in msg["tool_calls"]]
                visible = fmt.parse(raw)[0] if "<tool_call>" in raw else raw.strip()
        u = r.get("usage") or {}
        return {"content": visible, "tool_calls": calls, "raw": raw, "usage": {"in": u.get("prompt_tokens", 0), "out": u.get("completion_tokens", 0)}}


# ----------------------------------------------------------------------------------------------- vLLM
def resolve_adapter(adapter):
    """A local adapter dir as is; a Hub id is downloaded first (vLLM is given a path)."""
    if os.path.isdir(adapter):
        return adapter
    from huggingface_hub import snapshot_download
    return snapshot_download(adapter)


def _read_header(path):
    import struct
    with open(path, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        return json.loads(f.read(n)), 8 + n


def remap_adapter(adapter, base_model, tmp_root=None):
    """Halo saves Qwen3.5 LoRA keys as `base_model.model.model.layers.N...`; vLLM with --language-model-only expects
    `base_model.model.model.language_model.layers.N...` and silently ignores keys that don't match, so the adapter
    would score as the base. For a qwen3_5 base whose adapter uses `model.layers.`, write a copy (config + safetensors)
    in a temp dir with only the safetensors header rewritten (bf16 has no numpy dtype, so tensors are copied as bytes)
    and return its path. Anything else is returned unchanged."""
    import struct
    st = os.path.join(adapter, "adapter_model.safetensors")
    if not os.path.exists(st):
        return adapter
    try:
        mt = json.load(open(os.path.join(adapter, "adapter_config.json"))).get("base_model_name_or_path", "") or ""
    except (OSError, ValueError):
        mt = ""
    is_q35 = any("qwen3.5" in x.lower() or "qwen3_5" in x.lower() for x in (base_model or "", mt))
    header, off = _read_header(st)
    old, new = ".model.layers.", ".model.language_model.layers."
    keys = [k for k in header if k != "__metadata__"]
    if not is_q35 or not any(".model.layers." in k and ".language_model." not in k for k in keys):
        return adapter
    new_header = {}
    for k, v in header.items():
        new_header[k.replace(old, new) if k != "__metadata__" and ".language_model." not in k else k] = v
    hb = json.dumps(new_header, separators=(",", ":")).encode()
    hb += b" " * (-len(hb) % 8)
    out = tempfile.mkdtemp(prefix="duo-adapter-", dir=tmp_root)
    for fn in os.listdir(adapter):
        if fn != "adapter_model.safetensors" and os.path.isfile(os.path.join(adapter, fn)):
            shutil.copy(os.path.join(adapter, fn), out)
    with open(st, "rb") as src, open(os.path.join(out, "adapter_model.safetensors"), "wb") as dst:
        dst.write(struct.pack("<Q", len(hb)) + hb)
        src.seek(off)
        shutil.copyfileobj(src, dst, 16 << 20)
    n = sum(1 for k in new_header if k != "__metadata__" and k not in header)
    print(f"adapter keys remapped for vLLM (model.layers. -> model.language_model.layers.): {n} keys, copy at {out}", flush=True)
    return out


def probe_adapter(base_url, key, items, tokenizer, n=10, max_tokens=200):
    """Fail loudly if the adapter gives the same answers as the base on n prompts (greedy): then vLLM ignored it."""
    import fmt
    from transformers import AutoTokenizer
    from loop import start
    tok = AutoTokenizer.from_pretrained(tokenizer)
    same = 0
    for it in items[:n]:
        prompt = fmt.render(tok, start(it), it["tools"])
        outs = []
        for name in (SERVED_BASE, SERVED_ADAPTER):
            r = _post(base_url + "/completions", {"model": name, "prompt": prompt, "max_tokens": max_tokens, "temperature": 0, "stop": STOP}, key)
            outs.append(r["choices"][0]["text"])
        same += outs[0] == outs[1]
    print(f"adapter probe: {same}/{min(n, len(items))} identical answers base vs adapter", flush=True)
    if same == min(n, len(items)):
        raise SystemExit("ADAPTER PROBE FAILED: the adapter gives the same answers as the base on every probe item. "
                         "vLLM probably ignored its weights (key names?). Not scoring.")
    return same


def adapter_rank(adapter, default=32):
    """--max-lora-rank for this adapter: its `r` from adapter_config.json, rounded up to a rank vLLM takes."""
    try:
        r = int(json.load(open(os.path.join(adapter, "adapter_config.json")))["r"])
    except (OSError, KeyError, ValueError):
        return default
    return next((x for x in LORA_RANKS if x >= r), r)


def vllm_command(a):
    cmd = ["vllm", "serve", a.model, "--served-model-name", SERVED_BASE, "--port", str(a.port), "--host", "127.0.0.1",
           "--dtype", a.dtype, "--max-model-len", str(a.max_model_len), "--gpu-memory-utilization", str(a.gpu_memory_utilization),
           # verified on HF Jobs (halo:vllm-0.32.0-1.3.1): Qwen3.5 needs the text-only flag; the two tool flags make
           # /v1/chat/completions accept `tools` (unused with --render local, which sends a finished prompt).
           "--language-model-only", "--enable-auto-tool-choice", "--tool-call-parser", "qwen3_coder"]
    if a.tokenizer and a.tokenizer != a.model:
        cmd += ["--tokenizer", a.tokenizer]
    if a.adapter:
        rank = a.max_lora_rank or adapter_rank(a.adapter)
        cmd += ["--enable-lora", "--max-lora-rank", str(rank), "--lora-modules", f"{SERVED_ADAPTER}={a.adapter}"]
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


# ----------------------------------------------------------------------------------------------- run + report
def load_items(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def run_suite(items, policy, workers, out_dir, label):
    from loop import run_item
    from scorer import score
    os.makedirs(out_dir, exist_ok=True)
    rows, lock, done = [None] * len(items), threading.Lock(), [0]

    def one(i):
        it = items[i]
        t0 = time.time()
        try:
            tr, usage = run_item(it, policy)
            err = None
        except Exception as e:  # a server failure counts as a failed item, and is listed
            tr, usage, err = [{"role": "assistant", "content": "", "tool_calls": []}], [], repr(e)[:300]
        r = score(it, tr)
        rows[i] = {"id": it["id"], "cat": it["cat"], "score": r, "transcript": tr, "usage": usage, "latency_s": round(time.time() - t0, 3), **({"error": err} if err else {})}
        with lock:
            done[0] += 1
            if done[0] % 25 == 0 or done[0] == len(items):
                print(f"  {label}: {done[0]}/{len(items)}", flush=True)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, range(len(items))))
    with open(os.path.join(out_dir, "transcripts.jsonl"), "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from scorer import summarize
    summ = summarize(items, [r["score"] for r in rows])
    summ["errors"] = sum(1 for r in rows if r.get("error"))
    summ["tokens_in"] = sum(u.get("in", 0) for r in rows for u in r["usage"])
    summ["tokens_out"] = sum(u.get("out", 0) for r in rows for u in r["usage"])
    summ["latency_s_mean"] = round(sum(r["latency_s"] for r in rows) / max(1, len(rows)), 3)
    summ["tool_calls"] = sum(len(m.get("tool_calls") or []) for r in rows for m in r["transcript"] if m["role"] == "assistant")
    summ["model_turns"] = sum(len(r["usage"]) for r in rows)
    json.dump(summ, open(os.path.join(out_dir, "summary.json"), "w"), indent=1)
    return summ


def table(name, items, per_seed):
    cats = sorted({it["cat"] for it in items})
    count = {c: sum(1 for it in items if it["cat"] == c) for c in cats}
    rows = [("overall", len(items), [s["overall"] for s in per_seed])] + [(c, count[c], [s["by_cat"][c] for s in per_seed]) for c in cats]
    extra = [(k, [s[k] for s in per_seed]) for k in ("tool_choice", "args_ok", "schema_valid", "grounded", "confirm_rate", "no_tool_recall", "no_tool_precision")]
    w = max(len(r[0]) for r in rows + [(k, 0, 0) for k, _ in extra])
    lines = [f"{name}: {len(items)} items, {len(per_seed)} seed(s)",
             f"{'category':<{w}}  {'n':>4}  " + "  ".join(f"seed{i + 1:<3}" for i in range(len(per_seed))) + "    mean    std"]

    def fmt_row(label, n, vals):
        sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
        return f"{label:<{w}}  {n:>4}  " + "  ".join(f"{v:7.1f}" for v in vals) + f"  {statistics.mean(vals):6.1f}  {sd:5.1f}"
    lines += [fmt_row(*r) for r in rows] + [""] + [fmt_row(k, "", v) for k, v in extra]
    return "\n".join(lines)


def parser():
    ap = argparse.ArgumentParser(prog="python -m duo_phone_tools.eval", description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", help="HF id or local path (served by vllm); with --policy openai, the model name the server expects")
    ap.add_argument("--adapter", help="LoRA adapter dir or HF id; served beside the base with --enable-lora")
    ap.add_argument("--tokenizer", help="tokenizer for local prompt rendering (default: --model)")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--items", nargs="+", default=[MAIN_ITEMS], help="eval files (default: the 153 hand-written items)")
    ap.add_argument("--fresh-seed", type=int, action="append", default=[], help="also score gen_fresh items for this seed (repeatable)")
    ap.add_argument("--fresh-n", type=int, default=100)
    ap.add_argument("--limit", type=int, default=0, help="first N items of each file (smoke test)")
    ap.add_argument("--policy", choices=["vllm", "openai"], default="vllm")
    ap.add_argument("--base-url", help="--policy openai: the server's /v1 URL, for example http://localhost:11434/v1")
    ap.add_argument("--api-key", default=os.environ.get("OPENAI_API_KEY", "none"))
    ap.add_argument("--render", choices=["local", "server"], help="local: render with the HF template and call /v1/completions (default for vllm); server: chat/completions with tools=")
    ap.add_argument("--extra-body", default="", help='JSON merged into every request, for example \'{"reasoning_effort":"none"}\'')
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=600)
    ap.add_argument("--workers", type=int, help="parallel items (default 16 for vllm, 1 for openai)")
    ap.add_argument("--request-timeout", type=int, default=600)
    ap.add_argument("--port", type=int, default=8123)
    ap.add_argument("--dtype", default="bfloat16")
    ap.add_argument("--max-model-len", type=int, default=8192)
    ap.add_argument("--gpu-memory-utilization", type=float, default=0.85)
    ap.add_argument("--max-lora-rank", type=int, help="default: the adapter's r (adapter_config.json), rounded up to 8/16/32/64/...")
    ap.add_argument("--vllm-arg", action="append", default=[], help="extra argument for `vllm serve` (repeatable)")
    ap.add_argument("--server-timeout", type=int, default=1800)
    ap.add_argument("--skip-base", action="store_true", help="with --adapter, score only the adapter (the base is scored too by default)")
    ap.add_argument("--no-probe", action="store_true", help="skip the base-vs-adapter sanity probe (10 items must differ)")
    ap.add_argument("--no-install-node", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print the commands and do nothing")
    return ap


def main(argv=None):
    ap = parser()
    a = ap.parse_args(argv)
    if not a.model:
        ap.error("--model is required")
    if a.policy == "openai" and not a.base_url and not a.dry_run:
        ap.error("--policy openai needs --base-url")
    a.render = a.render or ("local" if a.policy == "vllm" else "server")
    a.tokenizer = a.tokenizer or a.model
    if a.adapter and not a.dry_run:
        a.adapter = remap_adapter(resolve_adapter(a.adapter), a.model)
    a.workers = a.workers or (16 if a.policy == "vllm" else 1)
    extra = json.loads(a.extra_body) if a.extra_body else {}
    if a.render == "server":
        extra.setdefault("chat_template_kwargs", {"enable_thinking": False})
    base_url = a.base_url or f"http://127.0.0.1:{a.port}/v1"
    models = ([] if a.adapter and a.skip_base else [(SERVED_BASE, "base")]) + ([(SERVED_ADAPTER, "adapter")] if a.adapter else [])
    if a.policy == "openai":
        models = [(a.model, a.model)]
    files = list(a.items)

    if a.dry_run:
        me = f"python3 -m duo_phone_tools.eval"
        print("# 1. node for the tool scripts (the Halo image has none): done automatically, or by hand")
        print("python3 -m pip install -q nodejs-wheel-binaries   # or: apt-get install -y nodejs")
        if a.policy == "vllm":
            print("# 2. the server (OpenAI-compatible endpoint, started and stopped by the eval itself)")
            print(shlex.join(vllm_command(a)))
            print(f"# wait until GET {base_url}/models answers (up to {a.server_timeout}s)")
        print(f"# 3. the eval: {a.seeds} seed(s), {len(files)} file(s), policy {a.policy}, render {a.render}, temperature {a.temperature}")
        for name, label in models:
            print(f"#    model name sent to the server: {name!r} ({label})")
        print(f"#    request: POST {base_url}/{'completions' if a.render == 'local' else 'chat/completions'} "
              + json.dumps({"model": models[-1][0], "max_tokens": a.max_tokens, "temperature": a.temperature, "seed": "<seed>", **({"stop": STOP} if a.render == "local" else {"tools": "<8 schemas>"}), **extra}))
        print(shlex.join(["python3", "-m", "duo_phone_tools.eval"] + [x for x in (argv if argv is not None else sys.argv[1:]) if x != "--dry-run"]))
        return 0

    node = ensure_node(not a.no_install_node)
    print("node:", node, flush=True)
    os.makedirs(a.out, exist_ok=True)
    suites = [(os.path.basename(f).replace(".jsonl", ""), load_items(f)) for f in files]
    for s in a.fresh_seed:
        import gen_fresh
        items = gen_fresh.generate(s, a.fresh_n)
        suites.append((f"fresh-seed{s}", items))
    if a.limit:
        suites = [(n, i[: a.limit]) for n, i in suites]

    server = None
    if a.policy == "vllm":
        cmd = vllm_command(a)
        print("starting:", shlex.join(cmd), flush=True)
        server = Server(cmd, os.path.join(a.out, "vllm.log"), base_url, a.server_timeout)
    if a.adapter and a.policy == "vllm" and not a.no_probe:
        try:
            probe_adapter(base_url, a.api_key, suites[0][1], a.tokenizer)
        except BaseException:
            server.stop()
            raise
    report = {"args": {k: v for k, v in vars(a).items() if k != "api_key"}, "models": {}}
    text = []
    try:
        for name, label in models:
            report["models"][label] = {}
            for sname, items in suites:
                per_seed = []
                for s in range(1, a.seeds + 1):
                    print(f"[{label}] {sname} seed {s}/{a.seeds}", flush=True)
                    pol = Policy(base_url, name, a.api_key, a.render, a.tokenizer, a.max_tokens, a.temperature, s, extra, a.request_timeout)
                    per_seed.append(run_suite(items, pol, a.workers, os.path.join(a.out, label, sname, f"seed{s}"), f"{label}/{sname}/seed{s}"))
                t = table(f"[{label}] {sname}", items, per_seed)
                print("\n" + t + "\n", flush=True)
                text.append(t)
                report["models"][label][sname] = {"per_seed": per_seed, "mean_overall": round(statistics.mean(p["overall"] for p in per_seed), 1)}
    finally:
        if server:
            server.stop()
    json.dump(report, open(os.path.join(a.out, "summary.json"), "w"), indent=1, ensure_ascii=False)
    open(os.path.join(a.out, "report.txt"), "w").write("\n\n".join(text) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
