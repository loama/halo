"""Shared code for the OOD eval set (EVAL ONLY: never put these items, or anything made from them, in a training file).

- load_batch(path): a writer's batch file -> list of (I spec, meta)
- build(spec, iid): the same builder as the 153 items (build_eval.build_row): gold calls run on the mock phone
- Overlap: the overlap2 approach (fold, exact, word-trigram Jaccard >= 0.5, difflib >= 0.85 against the best-Jaccard
  match; turns of 3 words or fewer: exact only) against every user turn of train-run2.jsonl, tool_eval.jsonl and
  fresh seeds 1-4 (OOD2: also ood-v1; OOD3, use_v3(): train-run3.jsonl instead of train-run2, plus ood-v1 and ood-v2).
- Template distance: a pool of gen_fresh family outputs (every family, many draws, en and es). An item is a template
  hit when some family produces the same signature (category, kind, gold tool chain or forbidden tools, fixture keys)
  AND a number-masked user text with difflib >= 0.75. Signature-only matches are reported too.
"""
import collections
import difflib
import functools
import importlib.util
import json
import os
import random
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PKG = os.path.join(ROOT, "duo_phone_tools")
sys.path.insert(0, ROOT)
sys.path.insert(0, PKG)

from build_eval import build_row  # noqa: E402
from eval_items import I, S  # noqa: E402,F401

SCRATCH = "/Volumes/SSD 2TB/duo-training-scratch"
CORPUS = {
    "train-run2": os.path.join(SCRATCH, "w-halo-data2/hfds/train-run2.jsonl"),
    "eval153": os.path.join(ROOT, "data/tool_eval.jsonl"),
    "fresh1": os.path.join(ROOT, "data/fresh-seed1.jsonl"),
    "fresh2": os.path.join(ROOT, "data/fresh-seed2.jsonl"),
    "fresh3": os.path.join(ROOT, "data/fresh-seed3.jsonl"),
    "fresh4": os.path.join(SCRATCH, "fresh4/fresh-seed4.jsonl"),
}
# OOD2 (ood/v2/) is also checked against OOD1. Writers run in a copy without data/ood-v1.jsonl, so fall back to the
# checkout's file; a match against OOD1 is reported without its text (writers must not read OOD1 items).
OOD1_PATHS = [os.path.join(ROOT, "data/ood-v1.jsonl"),
              os.path.join(SCRATCH, "w-ood2/competition/duo-phone-tools/data/ood-v1.jsonl")]
# OOD3 (ood/v3/) is checked against train-run3 (instead of train-run2), OOD1 and OOD2. Writers run in a copy without
# either OOD file, so fall back to the w-ood3 checkout; matches are reported without their text.
W3 = os.path.join(SCRATCH, "w-ood3")
OOD_PATHS = {
    "ood-v1": [os.path.join(ROOT, "data/ood-v1.jsonl"), os.path.join(W3, "competition/duo-phone-tools/data/ood-v1.jsonl")] + OOD1_PATHS[1:],
    "ood-v2": [os.path.join(ROOT, "data/ood-v2.jsonl"), os.path.join(W3, "competition/duo-phone-tools/data/ood-v2.jsonl")],
}
TRAIN_RUN3 = [os.path.join(W3, ".local/train-run3.jsonl"), os.path.join(SCRATCH, "w-halo-data3/hfcheck/train-run3.jsonl")]
HIDDEN = {"ood-v1", "ood-v2"}


def _add_ood(name):
    p = next((x for x in OOD_PATHS[name] if os.path.exists(x)), None)
    if p is None:
        raise SystemExit(f"{name}.jsonl not found for the overlap check")
    if CORPUS.get(name) != p:
        CORPUS[name] = p
        corpus.cache_clear()


def use_ood1():
    """Add ood-v1 to the overlap corpus (for building OOD2)."""
    _add_ood("ood-v1")


def use_v3():
    """OOD3: overlap corpus is train-run3 (replacing train-run2), tool_eval, fresh seeds 1-4, ood-v1 and ood-v2."""
    p = next((x for x in TRAIN_RUN3 if os.path.exists(x)), None)
    if p is None:
        raise SystemExit("train-run3.jsonl not found for the OOD3 overlap check")
    CORPUS.pop("train-run2", None)
    CORPUS["train-run3"] = p
    corpus.cache_clear()
    _add_ood("ood-v1")
    _add_ood("ood-v2")


def fold(s):  # overlap2's fold
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", s))


def grams(f):
    w = f.split()
    return {" ".join(w[i:i + 3]) for i in range(max(1, len(w) - 2))}


def user_turns(row):
    ms = row["messages"] if "messages" in row else row.get("history", []) + [{"role": "user", "content": row["user"]}]
    return [m["content"] for m in ms if m.get("role") == "user" and isinstance(m.get("content"), str)]


@functools.lru_cache(None)
def corpus():
    """{folded user turn: set of source names}, trigram sets and an inverted trigram index."""
    src = collections.defaultdict(set)
    for name, p in CORPUS.items():
        for line in open(p):
            if line.strip():
                for t in user_turns(json.loads(line)):
                    f = fold(t)
                    if f:
                        src[f].add(name)
    texts = list(src)
    tg = [grams(t) for t in texts]
    inv = collections.defaultdict(list)
    for i, g in enumerate(tg):
        for x in g:
            inv[x].append(i)
    return src, texts, tg, inv


def shown(t, sources):
    h = sorted(sources & HIDDEN)
    return f"<hidden: an {'/'.join(x.replace('ood-v', 'OOD') for x in h)} item>" if h else t


def overlap(text):
    """None, or (reason, jaccard, difflib, matched corpus text, sources) for one user turn."""
    src, texts, tg, inv = corpus()
    f = fold(text)
    if not f:
        return None
    if f in src:
        return ("exact", 1.0, 1.0, shown(f, src[f]), sorted(src[f]))
    if len(f.split()) <= 3:
        return None
    g = grams(f)
    cand = collections.Counter(i for x in g for i in inv.get(x, ()))
    best = (0.0, None)
    for i, inter in cand.items():
        j = inter / len(g | tg[i])
        if j > best[0]:
            best = (j, i)
    if best[1] is None:
        return None
    t = texts[best[1]]
    r = difflib.SequenceMatcher(None, f, t).ratio()
    if best[0] >= 0.5 or r >= 0.85:
        return ("jaccard" if best[0] >= 0.5 else "difflib", round(best[0], 2), round(r, 2), shown(t, src[t]), sorted(src[t]))
    return None


def item_overlaps(row):
    out = []
    for t in user_turns(row):
        o = overlap(t)
        if o:
            out.append((t,) + o)
    return out


# ------------------------------------------------------------------------------------------------ template distance
def mask(text):
    return re.sub(r"\d+([.,:]\d+)*", "#", fold(text))


def signature(spec_or_row):
    """(cat, kind, tool chain or forbidden tools, fixture keys) from an I spec or a built row."""
    x = spec_or_row
    if "expect" in x:  # built row
        e = x["expect"]
        kind = e["kind"]
        chain = tuple(s["tool"][0] for s in e.get("steps", []))
        forbid = e.get("forbid") or []
        fx = x.get("fixtures") or {}
        hist = tuple(c["name"] for m in x.get("history", []) for c in (m.get("tool_calls") or []))
    else:
        kind = x["kind"]
        chain = tuple(s["tool"][0] for s in x["steps"])
        forbid = x["forbid"] or []
        fx = x["fixtures"] or {}
        hist = tuple(h[1] for h in x["history"] if h[0] == "call")
    fb = tuple(sorted(f if isinstance(f, str) else f["tool"] for f in forbid))
    fxk = tuple(sorted(k.split(".")[0] if k.startswith("@search") else k for k in fx))
    return (x["cat"], kind, chain, fb, fxk, hist)


@functools.lru_cache(None)
def template_pool(draws=150):
    """{signature: [masked user texts]} over every gen_fresh family, `draws` draws per family and language."""
    cache = os.path.join(HERE, "cache", f"template_pool_{draws}.json")
    if os.path.exists(cache):
        d = json.load(open(cache))
        return {tuple(tuple(x) if isinstance(x, list) else x for x in json.loads(k)): v for k, v in d.items()}
    import gen_fresh
    pool = collections.defaultdict(set)
    fams = []
    for _, _, families, fixed in gen_fresh.SHARES:
        for fam in dict.fromkeys(families):
            fams.append((fam, fixed))
    for fam, fixed in fams:
        for lang in ([fixed] if fixed else ["en", "es"]):
            for k in range(draws):
                r = random.Random(f"tpl-{fam.__name__}-{lang}-{k}")
                try:
                    it = fam(r, lang)
                except Exception:
                    continue
                sig = signature(it)
                pool[sig].add(mask(it["user"]))
                for h in it["history"]:
                    if h[0] == "user":
                        pool[("hist",) + sig].add(mask(h[1]))
    pool = {k: sorted(v) for k, v in pool.items()}
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    json.dump({json.dumps(k): v for k, v in pool.items()}, open(cache, "w"), ensure_ascii=False)
    return pool


@functools.lru_cache(None)
def template_texts():
    pool = template_pool()
    return sorted({t for k, v in pool.items() for t in v})


def template_check(row):
    """{"sig": signature matched by some family, "text": best masked-text ratio vs that signature's outputs,
    "any_text": best masked-text ratio vs any family output, "hit": sig and text >= 0.75}"""
    pool = template_pool()
    sig = signature(row)
    m = mask(row["user"])
    same = pool.get(sig, [])
    best = max((difflib.SequenceMatcher(None, m, t).ratio() for t in same), default=0.0)
    anyb = 0.0
    for t in template_texts():
        sm = difflib.SequenceMatcher(None, m, t)
        if sm.real_quick_ratio() > anyb and sm.quick_ratio() > anyb:
            anyb = max(anyb, sm.ratio())
    return {"sig": bool(same), "text": round(best, 2), "any_text": round(anyb, 2), "hit": bool(same) and best >= 0.75}


# ------------------------------------------------------------------------------------------------ batches
META_KEYS = {"variant", "style", "family", "note"}


def O(spec, variant, style, family, note=""):
    """One OOD item: an I(...) spec plus metadata. variant: en, es-ES, es-MX, es-AR, es-CO, es-CL, es-PE, es-US...;
    style: list of tags (indirect, chatty, typos, code-switching, long-context, formal, slang...); family: a short
    label of the task family; note: what makes it out of distribution (optional)."""
    return {"spec": spec, "meta": {"variant": variant, "style": list(style), "family": family, "note": note}}


def load_batch(path):
    spec = importlib.util.spec_from_file_location("batch_" + os.path.basename(path).replace(".py", ""), path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    out = []
    for x in mod.ITEMS:
        if "spec" not in x:
            raise SystemExit(f"{path}: every entry must be O(I(...), variant, style, family)")
        out.append((x["spec"], dict(x["meta"], writer=getattr(mod, "WRITER", None), written=getattr(mod, "DATE", None),
                                    batch=os.path.basename(path))))
    return out


def build(spec, iid):
    return build_row(spec, iid)
