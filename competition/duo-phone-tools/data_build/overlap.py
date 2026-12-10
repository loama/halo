"""Overlap filter: training user turns against the eval items (exact and near duplicates) and against fresh items.

Reference texts: every user turn of the eval (EVAL_FILE, default ../eval/tool_eval.jsonl, 153 items), the user
requests in eval_items.py, and, when FRESH_FILE points at a jsonl made by gen_fresh.py (items with a "user" and an
optional "history"), those too.
  exact : same text after folding case, accents and spacing
  near  : word-trigram Jaccard >= 0.5, or (for short texts) difflib ratio >= 0.85 on the folded text
Bare confirmations ("yes", "sí", ...) are skipped: they carry no request.

    python overlap.py scenarios build/scenarios.jsonl [--filter out.jsonl]   # scenarios
    python overlap.py rows build/halo_rows.jsonl                              # final rows: every user message
Writes the report next to the input as <name>-overlap.json.
"""
import argparse
import difflib
import json
import os
import re
import sys

from fmt import fold

HERE = os.path.dirname(os.path.abspath(__file__))
EVAL = os.environ.get("EVAL_FILE", os.path.join(HERE, "..", "eval", "tool_eval.jsonl"))
FRESH = os.environ.get("FRESH_FILE", "")
CONFIRM = {"yes", "si", "vale", "sure", "ok", "go ahead", "yes please", "yep do it", "do it", "confirmed", "dale", "venga", "adelante",
           "no wait", "actually no don t", "cancel that", "no thanks", "no espera", "mejor no", "cancela eso", "no dejalo", "si adelante",
           "si hazlo", "si porfa", "correcto si", "ok si", "ok send it", "sounds good go"}


def words(s):
    return re.findall(r"\w+", fold(s))


def grams(s):
    w = words(s)
    return {" ".join(w[i:i + 3]) for i in range(max(1, len(w) - 2))}


def reference():
    refs = []
    for l in open(EVAL):
        e = json.loads(l)
        refs.append(("eval", e["user"]))
        refs += [("eval", h["content"]) for h in e.get("history", []) if h["role"] == "user"]
    try:
        from eval_items import ITEMS
        refs += [("eval_items", i["user"]) for i in ITEMS if isinstance(i.get("user"), str)]
    except Exception:  # noqa: BLE001
        pass
    if FRESH and os.path.exists(FRESH):
        for l in open(FRESH):
            e = json.loads(l)
            refs.append(("fresh", e["user"]))
            refs += [("fresh", h["content"]) for h in e.get("history", []) if h.get("role") == "user"]
    seen, out = set(), []
    for src, t in refs:
        f = fold(t)
        if f and f not in seen:
            seen.add(f)
            out.append((src, t, f, grams(t)))
    return out


class Checker:
    def __init__(self):
        self.ref = reference()
        self.exact = {f: (s, t) for s, t, f, _ in self.ref}

    def check(self, text):
        """-> None, or ("exact"|"near", source, ref text, score)."""
        f = fold(text)
        if not f or f in CONFIRM or len(words(text)) <= 1:
            return None
        if f in self.exact:
            s, t = self.exact[f]
            return ("exact", s, t, 1.0)
        g = grams(text)
        best = None
        for s, t, rf, rg in self.ref:
            j = len(g & rg) / max(1, len(g | rg))
            if j >= 0.5:
                return ("near", s, t, round(j, 3))
            if len(f) < 60 and len(rf) < 60:
                r = difflib.SequenceMatcher(None, f, rf).ratio()
                if r >= 0.85 and (best is None or r > best[3]):
                    best = ("near", s, t, round(r, 3))
        return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["scenarios", "rows"])
    ap.add_argument("path")
    ap.add_argument("--filter")
    a = ap.parse_args()
    ck = Checker()
    hits, n, kept = [], 0, []
    for line in open(a.path):
        r = json.loads(line)
        if a.mode == "scenarios":
            texts = [r["user"]] + ([r["followup"]] if r.get("followup") else [])
        else:
            texts = [m["content"] for m in r["messages"] if m["role"] == "user"]
        n += 1
        bad = None
        for t in texts:
            c = ck.check(t)
            if c:
                bad = (t,) + c
                break
        if bad:
            hits.append({"id": r.get("sid") or r.get("id"), "text": bad[0], "kind": bad[1], "ref_source": bad[2], "ref": bad[3], "score": bad[4]})
        else:
            kept.append(line)
    rep = {"checked": n, "reference_texts": len(ck.ref), "fresh_file": FRESH or None,
           "exact": sum(h["kind"] == "exact" for h in hits), "near": sum(h["kind"] == "near" for h in hits), "hits": hits}
    out = re.sub(r"\.jsonl$", "", a.path) + "-overlap.json"
    json.dump(rep, open(out, "w"), indent=1, ensure_ascii=False)
    if a.filter:
        open(a.filter, "w").writelines(kept)
    print(f"{n} checked against {len(ck.ref)} reference texts: {rep['exact']} exact, {rep['near']} near -> {out}")


if __name__ == "__main__":
    sys.exit(main())
