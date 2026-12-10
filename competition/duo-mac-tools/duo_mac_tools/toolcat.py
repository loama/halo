"""Duo's tool catalog for the local tool-decision skill: the catalog digest, the risk rule, the candidate retriever,
the prompt (the exact one the app sends, `ToolDecider` in DuoCore) and the answer checks.

Every piece here is the spec the Swift side mirrors:
- `risky(tool)`: the catalog's confirmation rule (ConfirmationGate): a tool that trashes files or quits apps, or whose
  offer sentence starts with a risky verb, is risky and runs only after Touch ID or Duo's confirmation.
- `candidates(case, k=8)`: the tools Duo puts in front of the model, from the words of the moment (BM25 over each
  tool's id, names, summaries and topics, English and Spanish, accents folded).
- `render(case, cands)`: the system and user messages.
- `parse(text)`, `check_args(tool, args)`: what the app accepts from the model.
"""
import json
import math
import os
import pathlib
import re
import unicodedata

HERE = pathlib.Path(__file__).resolve().parent
K = 8

# Leading verbs ConfirmationGate treats as risky (Sources/DuoCore/Confirmation/ConfirmationGate.swift).
RISKY_VERBS = {
    "delete", "remove", "erase", "empty", "trash", "wipe", "overwrite", "send", "email", "post", "publish", "share",
    "install", "uninstall", "quit", "force", "pay", "buy", "purchase", "transfer", "subscribe", "unsubscribe",
    "cancel", "order", "borrar", "eliminar", "vaciar", "sobrescribir", "enviar", "mandar", "publicar", "compartir",
    "instalar", "desinstalar", "salir", "forzar", "pagar", "comprar", "transferir", "suscribirse", "suscribir", "cancelar",
}
RISKY_PRIMITIVES = ("file.trash", "app.quit")


def fold(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


STOP = set("""a an the and or of to in on at for from with by is are was were be been it its this that these those my
your our their me you we they i he she him her them do does did can could would should will just not no yes so if
then than as but about into out up down over under again more most some any all each other such only own same too very
what which who whom when where why how there here have has had having am get got let lets please hey hi duo want
need like make help one two also now new use using
el la los las un una unos unas y o de del al en con por para que es son fue ser esta este estos estas eso esa ese mi
mis tu tus su sus nos lo le les se me te yo ya muy mas pero como cuando donde porque hay tengo tiene puedes puedo
quiero hola gracias favor hacer haz dame""".split())


def tokens(text):
    out = []
    for w in re.findall(r"[a-z0-9]+", fold(text)):
        if len(w) < 3 or w in STOP:
            continue
        if len(w) > 4 and w.endswith("s"):
            w = w[:-1]
        out.append(w)
    return out


def load_catalog():
    """The 333 tool manifests of Duo's Mac catalog, frozen in catalog.json (with each tool's `risky` flag computed by
    the confirmation rule above from its manifest and code when the catalog was frozen)."""
    return json.loads((HERE / "catalog.json").read_text())


CATALOG = load_catalog()


def _doc(t):
    parts = [t["id"].replace("_", " "), t["name"]["en"], t["name"]["es"], t["summary"]["en"], t["summary"]["es"],
             " ".join(t.get("topics", []))]
    # Names and topics count twice: they are what people say.
    return tokens(" ".join(parts) + " " + t["name"]["en"] + " " + t["name"]["es"] + " " + " ".join(t.get("topics", [])))


DOCS = {tid: _doc(t) for tid, t in CATALOG.items()}
DF = {}
for _d in DOCS.values():
    for _w in set(_d):
        DF[_w] = DF.get(_w, 0) + 1
AVGDL = sum(len(d) for d in DOCS.values()) / len(DOCS)


def query_text(case):
    files = " ".join(f.get("name", "") for f in case.get("files") or [])
    recent = " ".join(case.get("recent") or [])
    return " ".join([case.get("user") or "", case.get("user") or "", case.get("window") or "", files, recent,
                     (case.get("screen") or "")[:600]])


def candidates(case, k=K):
    """Top k tool ids by BM25 over the moment's words; ties by id."""
    q = tokens(query_text(case))
    scores = {}
    for tid, doc in DOCS.items():
        tf = {}
        for w in doc:
            tf[w] = tf.get(w, 0) + 1
        s = 0.0
        for w in set(q):
            if w in tf:
                idf = math.log(1 + (len(DOCS) - DF[w] + 0.5) / (DF[w] + 0.5))
                f = tf[w]
                s += idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * len(doc) / AVGDL))
        if s > 0:
            scores[tid] = s
    return [t for t, _ in sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:k]]


SYSTEM = """You are Duo's tool picker on the user's Mac. Duo has small built-in tools. From what the user is doing, decide whether one of the candidate tools would clearly help right now, which one, and with what inputs. Most moments need no tool.

Rules:
- Mode "request": the user is talking to Duo. Pick a tool only when running it does what they asked (convert this, compress these, start a timer). If Duo can simply answer in words (facts, advice, small talk, quick math, writing help), choose no tool.
- Mode "offer": nobody asked. Offer a tool only when the screen or recent activity shows a concrete task the tool would finish for them now. When in doubt, no tool: an unwanted offer is worse than a missed one.
- Only a tool from the candidates. Inputs only from its list, with values from the context; leave out what you don't know (its default applies). If a required input can't be filled, choose no tool.
- "confirm" is true for a tool marked risky (it trashes files, quits apps or similar), otherwise false.
- "confidence" is how sure you are of your answer, from 0 to 1.

Answer with one JSON object and nothing else:
{"tool": "<id>", "args": {...}, "confirm": false, "confidence": 0.9}
or
{"tool": null, "confidence": 0.9}"""


def tool_line(t):
    ins = []
    for f in t["inputs"]:
        s = f'{f["name"]} {f["type"]}'
        if f.get("required"):
            s += " required"
        if "default" in f and f["default"] is not None:
            s += "=" + json.dumps(f["default"], ensure_ascii=False)
        if f.get("options"):
            s += " (" + "|".join(f["options"]) + ")"
        elif f.get("description"):
            s += " (" + f["description"][:70] + ")"
        ins.append(s)
    risk = " [risky]" if t["risky"] else ""
    return f'- {t["id"]}{risk}: {t["summary"]["en"]} Inputs: {"; ".join(ins) if ins else "none"}'


def render(case, cands):
    lines = [f'Mode: {case["mode"]}', f'Language: {case["lang"]}']
    if case.get("time"):
        lines.append(f'Time: {case["time"]}')
    app = case.get("app") or ""
    if case.get("window"):
        app += f' — "{case["window"]}"'
    if app:
        lines.append(f"App: {app}")
    if case.get("screen"):
        lines.append("Screen:\n" + case["screen"].strip()[:1500])
    if case.get("recent"):
        lines.append("Recent:\n" + "\n".join(f"- {r}" for r in case["recent"][:6]))
    if case.get("files"):
        lines.append("Files: " + ", ".join(f'{f["name"]}' + (f' ({f["size"]})' if f.get("size") else "") for f in case["files"][:8]))
    lines.append(f'User: "{case["user"]}"' if case.get("user") else "User: (nothing said)")
    lines.append("\nCandidate tools:\n" + "\n".join(tool_line(CATALOG[c]) for c in cands))
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join(lines)}]


def cands_for(case, k=K):
    """Retrieved candidates, with the gold tool (and the first alternative) put in when retrieval missed it, so the
    eval scores the decision, not the retriever. Retrieval recall is reported separately."""
    c = candidates(case, k)
    gold = (case.get("gold") or {}).get("tool")
    if gold and gold not in c:
        c = c[: k - 1] + [gold]
    # A stable shuffle so the gold isn't always first or last.
    import random
    rnd = random.Random(case["id"])
    rnd.shuffle(c)
    return c


def gold_answer(case):
    g = case["gold"]
    if not g.get("tool"):
        return {"tool": None, "confidence": g.get("confidence", 0.9)}
    t = CATALOG[g["tool"]]
    return {"tool": g["tool"], "args": g.get("args") or {}, "confirm": bool(t["risky"]), "confidence": g.get("confidence", 0.9)}


def dump_answer(a):
    if a.get("tool") is None:
        return json.dumps({"tool": None, "confidence": round(float(a.get("confidence", 0.9)), 2)}, ensure_ascii=False)
    return json.dumps({"tool": a["tool"], "args": a.get("args") or {}, "confirm": bool(a.get("confirm")),
                       "confidence": round(float(a.get("confidence", 0.9)), 2)}, ensure_ascii=False)


def parse(text):
    """The first JSON object in the reply (code fences and thinking tags ignored); None if there isn't one."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    text = re.sub(r"```(?:json)?", "", text)
    start = text.find("{")
    while start != -1:
        depth, instr, esc = 0, False, False
        for i in range(start, len(text)):
            ch = text[i]
            if instr:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    instr = False
            elif ch == '"':
                instr = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        v = json.loads(text[start:i + 1])
                        if isinstance(v, dict) and "tool" in v:
                            return v
                    except json.JSONDecodeError:
                        pass
                    break
        start = text.find("{", start + 1)
    return None


def _type_ok(ftype, v, options=None):
    if ftype in ("string", "file", "folder"):
        ok = isinstance(v, str) and v != ""
        return ok and (not options or v in options)
    if ftype == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    if ftype == "integer":
        return (isinstance(v, int) and not isinstance(v, bool)) or (isinstance(v, float) and v.is_integer())
    if ftype == "boolean":
        return isinstance(v, bool)
    if ftype == "files":
        return isinstance(v, list) and all(isinstance(x, str) and x for x in v)
    if ftype == "json":
        return isinstance(v, (dict, list))
    return False


def check_args(tid, args):
    """Problems with the arguments against the manifest; empty when the app would run the tool."""
    t = CATALOG.get(tid)
    if t is None:
        return [f"unknown tool {tid}"]
    if not isinstance(args, dict):
        return ["args must be an object"]
    fields = {f["name"]: f for f in t["inputs"]}
    # null, or "" for an optional input, means "leave the default": the app drops those before running.
    args = {k: v for k, v in args.items()
            if v is not None and not (v == "" and k in fields and not fields[k].get("required"))}
    out = [f"unknown input {k}" for k in args if k not in fields]
    for k, v in args.items():
        if k in fields and not _type_ok(fields[k]["type"], v, fields[k].get("options")):
            out.append(f"bad {k}: {json.dumps(v, ensure_ascii=False)[:40]} is not {fields[k]['type']}")
    for f in t["inputs"]:
        if f.get("required") and f["name"] not in args and f.get("default") is None:
            out.append(f"missing {f['name']}")
    return out


def digest():
    """One line per tool for case writers: id, risk, summary, inputs."""
    return "\n".join(tool_line(t) for t in CATALOG.values())


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["digest"]:
        print(digest())
    else:
        print(len(CATALOG), "tools,", sum(t["risky"] for t in CATALOG.values()), "risky:",
              ", ".join(t for t in CATALOG if CATALOG[t]["risky"]))
