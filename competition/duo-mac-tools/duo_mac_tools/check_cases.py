"""Checks a cases file (JSON lines) against the case schema and the catalog; prints problems, exits 1 if any.

    python3 check_cases.py cases.jsonl
"""
import json
import sys

from . import toolcat as tc

KINDS = {"clear", "offer", "none", "nearmiss", "lookalike", "risky"}


def problems(c):
    out = []
    for k in ("id", "mode", "lang", "gold", "kind"):
        if k not in c:
            out.append(f"no {k}")
    if out:
        return out
    if c["mode"] not in ("request", "offer"):
        out.append("mode must be request or offer")
    if c["lang"] not in ("en", "es"):
        out.append("lang must be en or es")
    if c["kind"] not in KINDS:
        out.append(f"kind must be one of {sorted(KINDS)}")
    if c["mode"] == "request" and not c.get("user"):
        out.append("a request needs the user's words")
    if c["mode"] == "offer" and not (c.get("screen") or c.get("recent") or c.get("files")):
        out.append("an offer needs screen, recent or files")
    for k in ("recent",):
        if k in c and not (isinstance(c[k], list) and all(isinstance(x, str) for x in c[k])):
            out.append(f"{k} must be a list of strings")
    if "files" in c and not (isinstance(c["files"], list) and all(isinstance(f, dict) and "name" in f for f in c["files"])):
        out.append("files must be a list of {name, size}")
    g = c["gold"]
    tool = g.get("tool")
    if tool is not None:
        if tool not in tc.CATALOG:
            out.append(f"unknown tool {tool}")
        else:
            out += [f"gold args: {p}" for p in tc.check_args(tool, g.get("args") or {})]
        for a in g.get("alt") or []:
            if a not in tc.CATALOG:
                out.append(f"unknown alt tool {a}")
    elif g.get("args"):
        out.append("no tool but args")
    return out


def main(path):
    rows = [json.loads(l) for l in open(path) if l.strip()]
    bad, ids, hit, need = 0, set(), 0, 0
    for c in rows:
        p = problems(c)
        if c.get("id") in ids:
            p.append("duplicate id")
        ids.add(c.get("id"))
        if p:
            bad += 1
            print(c.get("id"), "; ".join(p))
        elif c["gold"].get("tool"):
            need += 1
            hit += c["gold"]["tool"] in tc.candidates(c)
    print(f"{len(rows)} cases, {bad} with problems, {sum(1 for c in rows if (c.get('gold') or {}).get('tool'))} want a tool; "
          f"retriever found the gold tool in the top {tc.K} for {hit}/{need}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
