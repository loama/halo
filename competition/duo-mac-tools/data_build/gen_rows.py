"""Training cases for the tool-decision skill, written by open-weight models on AWS Bedrock (no Claude, no closed model).

    python3 data_build/gen_rows.py --teacher deepseek.v3.2 --cases 700 --seed 23 --out build/raw-deepseek.jsonl
    python3 data_build/gen_rows.py --teacher moonshotai.kimi-k2.5 --cases 700 --seed 29 --out build/raw-kimi.jsonl

Same recipe as the GLM-5 rows (z-ai/glm-5, written for Duo's w3 run): each call gets a slice of about a dozen catalog
tools (every tool comes up in turn), a language and a mix of kinds, and writes 12 cases in the case format of
EVAL-BRIEF.md (the rules only; no held-out case is ever shown). The teacher writes the whole case: the moment
(app, window, screen, recent, files, user words) and the gold answer. A case is kept only if it passes the schema
and catalog checks (check_cases.problems: tool ids, input names and types, required inputs). Every call's tokens are
priced at list prices and added to SPEND_FILE; past CAP the run stops.
"""
import argparse
import json
import os
import pathlib
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from duo_mac_tools import check_cases  # noqa: E402
from duo_mac_tools import toolcat as tc  # noqa: E402

SPEND_FILE = pathlib.Path(os.environ.get("TEACHER_SPEND", HERE / "build" / "spend.json"))
CAP = float(os.environ.get("TEACHER_CAP", "4.5"))
PRICE = {  # (input, output) USD per million tokens, rounded up from Bedrock list prices
    "zai.glm-5": (1.00, 3.20),
    "moonshotai.kimi-k2.5": (0.60, 3.00),
    "deepseek.v3.2": (0.62, 1.85),
    "openai.gpt-oss-120b-1:0": (0.15, 0.60),
    "qwen.qwen3-next-80b-a3b": (0.15, 1.20),
}

RULES = (HERE / "EVAL-BRIEF.md").read_text().split("## Case format")[0].replace(
    "You write **held-out test cases**. They are never used for training.", "You write **training cases**.").replace(
    "(`research/local-tools/data/catalog-digest.txt`: one line per tool\nwith its id, `[risky]` mark, summary and inputs)",
    "(the ones you need are listed in the request)")
FORMAT = """## Case format: one JSON object per line, nothing else (no prose, no code fences)

{"id": "x", "mode": "request|offer", "lang": "en|es", "kind": "clear|offer|none|nearmiss|lookalike|risky",
 "time": "Wed 2026-11-18 16:40", "app": "...", "window": "...", "screen": "accessibility-style text, up to ~700 chars",
 "recent": ["short activity line", "..."], "files": [{"name": "...", "size": "..."}], "user": "their words, or empty in offer mode",
 "gold": {"tool": "<id or null>", "args": {...}, "confidence": 0.9}, "note": "why, one line"}

- gold.args: only that tool's inputs, values taken from the context, every required input, optional ones only when
  the moment states them. Numbers as numbers, booleans as booleans, `files` as a list of names.
- gold.confidence: how clear the right answer is, 0.5 to 0.99 (an obvious request 0.95, a borderline quiet moment 0.7).
- Kinds: clear (a tool is clearly wanted), offer (offer mode, a tool clearly worth offering), none (no tool),
  nearmiss (looks like a tool's topic, no tool wanted), lookalike (a tool wanted where similar tools exist),
  risky (a [risky] tool is clearly wanted, or tempting but wrong).
- Use only tool ids and input names from the tools listed. Fields you don't need can be left out."""

KIND_MIXES = [
    {"clear": 4, "none": 3, "nearmiss": 2, "lookalike": 1, "offer": 2},
    {"clear": 3, "none": 3, "nearmiss": 2, "offer": 3, "lookalike": 1},
    {"clear": 3, "none": 4, "nearmiss": 2, "offer": 2, "lookalike": 1},
]

_lock = threading.Lock()
_bedrock = None


def bedrock():
    global _bedrock
    if _bedrock is None:
        import boto3
        from botocore.config import Config
        _bedrock = boto3.client("bedrock-runtime", region_name="us-east-1",
                                config=Config(read_timeout=600, retries={"max_attempts": 8, "mode": "adaptive"}))
    return _bedrock


class _FileLock:
    """Several runs (teachers, verifiers) share SPEND_FILE: every read and write holds an flock on a side file."""

    def __enter__(self):
        import fcntl
        SPEND_FILE.parent.mkdir(parents=True, exist_ok=True)
        self.f = open(str(SPEND_FILE) + ".lock", "w")
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a):
        import fcntl
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def spent():
    with _lock, _FileLock():
        return sum(v["usd"] for v in json.load(open(SPEND_FILE)).values()) if SPEND_FILE.exists() else 0.0


def add_spend(model, tag, tin, tout):
    pi, po = PRICE[model]
    usd = (tin * pi + tout * po) / 1e6
    with _lock, _FileLock():
        s = json.load(open(SPEND_FILE)) if SPEND_FILE.exists() else {}
        t = s.setdefault(f"{model}:{tag}", {"calls": 0, "in": 0, "out": 0, "usd": 0.0})
        t["calls"] += 1
        t["in"] += tin
        t["out"] += tout
        t["usd"] = round(t["usd"] + usd, 5)
        tmp = SPEND_FILE.with_suffix(f".{os.getpid()}.tmp")
        json.dump(s, open(tmp, "w"), indent=1)
        os.replace(tmp, SPEND_FILE)
    return usd


class OverBudget(Exception):
    pass


def call(model, system, user, tag, max_tokens=8000, temperature=0.7):
    if spent() >= CAP:
        raise OverBudget(f"teacher spend reached {CAP} USD")
    t0 = time.time()
    r = bedrock().converse(modelId=model, system=[{"text": system}], messages=[{"role": "user", "content": [{"text": user}]}],
                           inferenceConfig={"maxTokens": max_tokens, "temperature": temperature})
    text = "".join(b.get("text", "") for b in r["output"]["message"]["content"])
    u = r.get("usage", {})
    usd = add_spend(model, tag, u.get("inputTokens", 0), u.get("outputTokens", 0))
    return text, {"cost": usd, "in": u.get("inputTokens", 0), "out": u.get("outputTokens", 0), "seconds": round(time.time() - t0, 1)}


def slices(n_calls, seed):
    rnd = random.Random(seed)
    ids = list(tc.CATALOG)
    order = []
    while len(order) < n_calls * 12:
        rnd.shuffle(ids)
        order += ids
    risky = [t for t in tc.CATALOG if tc.CATALOG[t]["risky"]]
    out = []
    for i in range(n_calls):
        tools = order[i * 12:(i + 1) * 12]
        mix = dict(KIND_MIXES[i % len(KIND_MIXES)])
        if i % 5 == 0:
            tools = tools[:11] + [risky[(i // 5) % len(risky)]]
            mix["risky"] = 2
            mix["none"] -= 1
            mix["clear"] -= 1
        lang = "es" if rnd.random() < 0.38 else "en"
        out.append({"i": i, "tools": list(dict.fromkeys(tools)), "mix": mix, "lang": lang})
    return out


def ask(model, s):
    tools = "\n".join(tc.tool_line(tc.CATALOG[t]) for t in s["tools"])
    lang = "Spanish (lang \"es\", natural Spanish from Spain or Latin America; screen text in Spanish where realistic)" \
        if s["lang"] == "es" else "English (lang \"en\")"
    mix = ", ".join(f"{n} {k}" for k, n in s["mix"].items() if n > 0)
    user = (f"Write 12 cases in {lang}: {mix}. Mix request and offer modes (offer mode has no user words).\n"
            f"Build the tool cases around these catalog tools, one tool per case, and use them as tempting lookalikes "
            f"in the no-tool cases:\n{tools}\n\nOne JSON object per line, nothing else.")
    text, info = call(model, RULES + "\n" + FORMAT, user, "data")
    rows = []
    for line in text.splitlines():
        line = line.strip().strip(",")
        if line.startswith("{"):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows, info


def clean(c, short, model, call_i, j):
    c["id"] = f"tr-{short}-{call_i:04d}-{j:02d}"
    c["teacher"], c["model"] = short, model
    g = c.get("gold") or {}
    if g.get("tool") in ("null", "", "none"):
        g["tool"] = None
    if not g.get("tool"):
        g.pop("args", None)
    c["gold"] = g
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--teacher", required=True, choices=list(PRICE))
    ap.add_argument("--cases", type=int, default=700)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=23)
    ap.add_argument("--calls", type=int, default=0, help="stop after this many calls (smoke test)")
    a = ap.parse_args()
    short = a.teacher.split(".", 1)[1].split(":")[0].split("-1")[0]
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done_calls, kept = set(), 0
    if out.exists():
        for l in open(out):
            done_calls.add(int(json.loads(l)["id"].split("-")[-2]))
            kept += 1
    n_calls = (a.cases + 9) // 10
    todo = [s for s in slices(n_calls, a.seed) if s["i"] not in done_calls]
    if a.calls:
        todo = todo[: a.calls]
    stats = {"rows": 0, "kept": kept, "bad": 0, "cost": 0.0}

    def work(s):
        if stats["kept"] >= a.cases:
            return
        try:
            rows, info = ask(a.teacher, s)
        except OverBudget as e:
            print("STOP", e, flush=True)
            return
        except Exception as e:  # one failed call is skipped, the rest go on
            print(f"call {s['i']}: error {e!r:.200}", flush=True)
            return
        good = []
        for j, c in enumerate(rows):
            c = clean(c, short, a.teacher, s["i"], j)
            p = check_cases.problems(c)
            if c["gold"].get("tool") and c["gold"]["tool"] not in s["tools"]:
                p.append("tool outside the slice")
            if p:
                stats["bad"] += 1
                continue
            good.append(c)
        with _lock:
            stats["rows"] += len(rows)
            stats["kept"] += len(good)
            stats["cost"] += info["cost"]
            with open(out, "a") as f:
                for c in good:
                    f.write(json.dumps(c, ensure_ascii=False) + "\n")
        print(f"call {s['i']}: {len(good)}/{len(rows)} kept, ${info['cost']:.4f} ({info['in']} in / {info['out']} out, "
              f"{info['seconds']} s); total kept {stats['kept']}, spend ${spent():.2f}", flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, todo))
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
