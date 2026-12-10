"""Run 4 scenarios (GLM-5 on Bedrock) aimed at run3's weak spots on OOD1/OOD2: multi-step chains, no-tool contrast with the
related tool offered, plain single-tool asks (new phrasings, mostly English), tool-error handling. Clarify and risky are not touched.
Writes build/r4-scenarios.jsonl (sid r4-NNNN) and drops scenarios whose user text is a duplicate of, or too close to, any
user turn already in train-run3 or in the earlier scenario files (fold exact, trigram Jaccard >= 0.5).

    python gen_run4.py --out build/r4-scenarios.jsonl [--scale 1.0]
"""
import argparse, json, os, random, re, sys
from concurrent.futures import ThreadPoolExecutor
import teachers
from fmt import fold
from tools_ios import tools
from gen_scenarios import WORLD, schema_text, single_prompt, ERRORS, CHAINS, grams
import gen_multi2 as m2

HERE = os.path.dirname(os.path.abspath(__file__))
WRITER = "zai.glm-5"
THEMES = ["Lean to terse, voice-dictated asks, no punctuation.", "Lean to polite, full-sentence English asks.",
          "Lean to casual texting style, lowercase, abbreviations.", "Lean to asks that give a bit of context first (why they need it).",
          "Lean to asks from someone in a hurry on the street.", "Lean to asks at home, in the evening, relaxed.",
          "Lean to work and study situations.", "Lean to travel and trips."]


def ask(p, temp=0.9):
    pol = teachers.policy_for(WRITER, tag="r4-writer", max_tokens=6000, temperature=temp)
    out = pol([{"role": "system", "content": "You write realistic test data. Reply with JSON only."}, {"role": "user", "content": p}], [])
    text = re.sub(r"^```(?:json)?|```$", "", out["content"].strip(), flags=re.M).strip()
    m = re.search(r"\[[\s\S]*\]", text)
    try:
        return json.loads(m.group(0) if m else text)
    except Exception:  # noqa: BLE001
        return []


def no_tool_prompt(t, n, theme):
    d = tools()[t]["schema"]["function"]
    return f"""Duo is an assistant on the user's iPhone. One of its tools:
{json.dumps(d, ensure_ascii=False)}

Write {n} messages (about 60% English, 40% Spanish (Spain)) on the SAME topic as this tool that Duo must answer directly, WITHOUT calling any tool, because nothing has to be read from or done on the phone. Mix these cases:
 a) general knowledge, advice or "how does X work" questions on the tool's subject (no live phone data needed);
 b) the user pastes a short text, number or fact INSIDE the message and wants it rewritten, explained, checked or reasoned about in words (all the information is in the message);
 c) opinions, tips, comparisons, small talk, thanks;
 d) questions that sound like the tool but ask about the concept, not the user's own device or data.
They must look tempting for the tool but not need it. Never ask for the user's own live data (battery level, location, steps, calendar, contacts). Vary length, tone (casual, terse, polite, voice-dictated) and the odd typo. {theme}
Return a JSON array of {{"lang": "en" or "es", "user": message}}."""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="build/r4-scenarios.jsonl")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    T = tools()
    rng = random.Random(44)
    n = lambda k: max(1, round(k * a.scale))
    jobs = []  # (kind, meta, prompt)
    th = lambda i: THEMES[i % len(THEMES)]
    # multi-step: plain chains of 2 and 3 (new themes), a few conditionals and failures
    pairs = list(dict.fromkeys(CHAINS + m2.NEW2))
    for i, c in enumerate(pairs):
        jobs.append(("multi", ("plain2", c, {}), m2.prompt(c, "plain", n(3), th(i))))
    for i, c in enumerate(m2.TRIPLES):
        jobs.append(("multi", ("plain3", c, {}), m2.prompt(c, "plain", n(3), th(i + 1))))
    for i, (x, y, hint, ft, ff) in enumerate(m2.COND):
        for sub, fx in (("cond_true", ft), ("cond_false", ff)):
            jobs.append(("multi", (sub, (x, y), fx), m2.cond_prompt(x, y, hint, n(3), th(i))))
    for i, c in enumerate(pairs):
        k2 = m2.deny_key(c[1])
        if k2 and k2 != m2.deny_key(c[0]) and i % 2 == 0:
            jobs.append(("multi", ("fail_second", c, {"@deny": k2}), m2.prompt(c, "fail", n(2), th(i))))
    # no_tool contrast: one job per tool, the tool (and same-category tools) are offered
    for i, t in enumerate(sorted(T)):
        jobs.append(("no_tool", t, no_tool_prompt(t, n(5), th(i))))
    # single: new phrasings, English heavy
    for i, t in enumerate(sorted(T)):
        if T[t]["risk"] == "high":
            continue
        jobs.append(("single", t, single_prompt(t, n(4), n(1)) + "\n" + th(i + 2)))
    # errors: each failing setup, 3 en + 3 es
    for i, (t, fx) in enumerate(ERRORS):
        jobs.append(("error", (t, fx), single_prompt(t, n(3), n(2)) + "\n" + th(i)))
    if a.only:
        jobs = [j for j in jobs if j[0] in a.only.split(",")]
    print(len(jobs), "writer jobs", flush=True)

    def run(j):
        try:
            return ask(j[2])
        except teachers.Budget:
            return []
    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(run, jobs))

    # reference: every user turn in train-run3, earlier scenario files, eval items (FRESH_FILE/EVAL_FILE via overlap.Checker later)
    ref = []
    for p in ["build/train-run3.jsonl"]:
        for l in open(os.path.join(HERE, p)):
            for m in json.loads(l)["messages"]:
                if m["role"] == "user":
                    ref.append(m["content"])
    for f in os.listdir(os.path.join(HERE, "build")):
        if f.endswith("scenarios.jsonl") or f.startswith("c3") and f.endswith("clean.jsonl"):
            for l in open(os.path.join(HERE, "build", f)):
                try:
                    ref.append(json.loads(l)["user"])
                except Exception:  # noqa: BLE001
                    pass
    seen = {fold(t) for t in ref}
    rg = [grams(t) for t in seen]
    rows, dropped = [], 0
    for (kind, meta, _), arr in zip(jobs, res):
        for s in arr if isinstance(arr, list) else []:
            if not isinstance(s, dict) or not isinstance(s.get("user"), str) or len(s["user"]) < 6:
                continue
            f = fold(s["user"])
            g = grams(s["user"])
            if f in seen or any(len(g & e) / max(1, len(g | e)) >= 0.5 for e in rg):
                dropped += 1
                continue
            seen.add(f); rg.append(g)
            r = {"sid": f"r4-{len(rows) + 1:04d}", "kind": kind, "lang": "es" if s.get("lang") == "es" else "en", "user": s["user"].strip(), "writer": "glm-5"}
            if kind == "multi":
                sub, chain, fx = meta
                kv = [str(x) for x in (s.get("key_values") or []) if isinstance(x, (str, int, float)) and str(x).strip()]
                r.update(sub=sub, tools=list(chain), fixtures=fx, key_values=kv[:5])
            elif kind in ("no_tool", "single"):
                r["tool"] = meta
                if kind == "single":
                    r["args"] = s.get("args") if isinstance(s.get("args"), dict) else {}
            else:
                r["tool"], r["fixtures"] = meta[0], meta[1]
                r["args"] = s.get("args") if isinstance(s.get("args"), dict) else {}
            rows.append(r)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(len(rows), "scenarios,", dropped, "dropped as duplicates/near-duplicates of train-run3 or earlier scenarios", Counter(r["kind"] for r in rows),
          Counter(r["lang"] for r in rows), f"spend {teachers.spend_total():.2f}")


if __name__ == "__main__":
    sys.exit(main())
