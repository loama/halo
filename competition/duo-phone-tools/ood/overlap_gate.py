"""Counts-only overlap gate of a training file against an OOD eval set (EVAL ONLY).

    python3 ood/overlap_gate.py <train.jsonl> [--set v2|v3|v1[,...]] [--ood <file.jsonl>]

--set picks data/ood-<set>.jsonl next to this script (default v2; a comma list gates against each set in turn, e.g.
--set v1,v2,v3); --ood gives a file directly. For a data worker who must not see the OOD set: it prints only counts, never a text, an id or a row number. Same rule as
overlap2 and the OOD build: every user turn of every training row (chat "messages" rows or eval rows with
"history"/"user") is folded (lowercase, no accents, words only) and compared with every user turn of the OOD set:
  exact  same folded text
  near   word-trigram Jaccard >= 0.5 or difflib ratio >= 0.85 (against the best-Jaccard OOD turn); turns of 3 words
         or fewer are checked for exact matches only
Exit code 0 when there is no hit, 1 when any training row hits any set, 2 on a usage error.
"""
import collections
import difflib
import hashlib
import json
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "data")
SETS = {"v1": "ood-v1.jsonl", "v2": "ood-v2.jsonl", "v3": "ood-v3.jsonl"}


def fold(s):
    s = unicodedata.normalize("NFKD", s.lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.findall(r"\w+", s))


def grams(f):
    w = f.split()
    return {" ".join(w[i:i + 3]) for i in range(max(1, len(w) - 2))}


def user_turns(row):
    ms = row["messages"] if "messages" in row else row.get("history", []) + [{"role": "user", "content": row.get("user", "")}]
    out = []
    for m in ms:
        if m.get("role") != "user":
            continue
        c = m.get("content")
        if isinstance(c, list):  # content parts
            c = " ".join(p.get("text", "") for p in c if isinstance(p, dict))
        if isinstance(c, str) and c.strip():
            out.append(c)
    return out


def gate(train, ood, label):
    if not os.path.exists(ood):
        print(f"{label} file not found: {ood}")
        sys.exit(2)
    raw = open(ood, "rb").read()
    texts = sorted({fold(t) for line in raw.decode().splitlines() if line.strip() for t in user_turns(json.loads(line))} - {""})
    exact_set = set(texts)
    tg = [grams(t) for t in texts]
    inv = collections.defaultdict(list)
    for i, g in enumerate(tg):
        for x in g:
            inv[x].append(i)

    def hit(t):
        f = fold(t)
        if not f:
            return None
        if f in exact_set:
            return "exact"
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
        if best[0] >= 0.5 or difflib.SequenceMatcher(None, f, texts[best[1]]).ratio() >= 0.85:
            return "near"
        return None

    rows = turns = bad_rows = 0
    turn_hits = collections.Counter()
    row_hits = collections.Counter()
    for line in open(train):
        if not line.strip():
            continue
        rows += 1
        kinds = set()
        for t in user_turns(json.loads(line)):
            turns += 1
            h = hit(t)
            if h:
                turn_hits[h] += 1
                kinds.add(h)
        if kinds:
            bad_rows += 1
            row_hits["exact" if "exact" in kinds else "near"] += 1
    print(f"[{label}] ood file sha256 {hashlib.sha256(raw).hexdigest()[:16]}  ({len(texts)} distinct {label} user turns)")
    print(f"[{label}] train rows {rows}, user turns {turns}")
    print(f"[{label}] rows hitting {label}: {bad_rows} (exact {row_hits['exact']}, near only {row_hits['near']})")
    print(f"[{label}] user turns hitting {label}: exact {turn_hits['exact']}, near {turn_hits['near']}")
    print(f"[{label}] " + ("PASS" if bad_rows == 0 else f"FAIL: some training rows are too close to {label}; ask the {label} owner, do not look"))
    return bad_rows


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        print(__doc__.strip().splitlines()[2].strip())
        sys.exit(2)
    train = args[0]
    if "--ood" in args:
        targets = [(args[args.index("--ood") + 1], "OOD")]
    else:
        names = args[args.index("--set") + 1].split(",") if "--set" in args else ["v2"]
        if any(n not in SETS for n in names):
            print(f"unknown set in {names}; use {', '.join(SETS)}")
            sys.exit(2)
        targets = [(os.path.join(DATA, SETS[n]), "OOD" + n[1:]) for n in names]
    bad = sum(gate(train, ood, label) for ood, label in targets)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
