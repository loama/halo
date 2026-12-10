"""Run 3 clarify scenarios, written by GLM-5 (open weights, Bedrock). One job per tool that has a required argument.

Kinds written (field "skind"):
  ask      the request leaves out or blurs a required argument (which contact, time, place, unit, value, thing, or data the
           user says they will paste later); Duo asks ONE question, the user answers, Duo calls.
  hist     the history already holds the answer (said earlier in the chat); Duo calls without asking again.
  contrast everything is in the request, or can be taken from it (a clock time, "tomorrow", a place named in full); Duo calls.
  infer    two tools: the first one looks the missing thing up (agenda, location, saved number...), the second uses it; no question.

    python gen_clarify3.py --out build/c3-scenarios.jsonl [--scale 1] [--workers 6]
"""
import argparse
import json
import os
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import teachers
from fmt import fold
from tools_ios import tools

HERE = os.path.dirname(os.path.abspath(__file__))
WRITER = os.environ.get("WRITER", "zai.glm-5")

WORLD = ("The phone's clock says Saturday 5 December 2026, 10:30 (Madrid). Contacts include Bea Ruiz, Carlos Ruiz, Ana García, "
         "Ana Torres, Mamá, Laura Martín, Javier López, Dr. Sánchez, Pedro Gómez and Tom Baker, but people also mention others. "
         "Locale changes the wording, slang, units and currency only; when a place is named keep it generic or in Madrid.")

LOCALES = {"en": ["US English", "UK English", "Indian English", "Australian English", "Irish English"],
           "es": ["Spain Spanish", "Mexican Spanish", "Argentine Spanish (voseo, che)", "Colombian Spanish", "Chilean Spanish"]}
MISSING = ["a person (which contact, 'my cousin', 'her')", "a time or date (the user says 'later', 'at the usual time', 'after work')",
           "a place ('there', 'her flat', 'my cousin's', 'the usual place', 'near the office' with several offices)",
           "a unit or a currency (a bare number)", "a value the user will paste or dictate later ('I'll send them in a sec', 'the text from earlier')",
           "which of several things ('that shortcut', 'the link', 'the colour my client uses')",
           "a duration or amount", "a missing second operand or option"]
THEMES = ["Short, voice-dictated, sloppy.", "Long, detailed, polite.", "Casual, with slang and one typo.", "Work and money.",
          "Family, friends and weekends.", "Health, home and errands.", "Terse like a text message.", "Travel and commuting."]

INFER_CHAINS = [("today_agenda_phone", "leave_by_alert"), ("today_agenda_phone", "open_in_maps"), ("today_agenda_phone", "walk_time_to"),
                ("where_am_i", "copy_my_address"), ("whose_number", "remind_me_at_home"), ("nearby_finder", "leave_by_alert"),
                ("where_did_i_park", "walk_time_to"), ("today_agenda_phone", "remind_me_when_leaving"), ("nearby_finder", "walk_time_to"),
                ("where_am_i", "meet_halfway")]


def schema_text(t):
    return json.dumps(tools()[t]["schema"]["function"], ensure_ascii=False)


def ask_llm(prompt, tag="writer3"):
    pol = teachers.policy_for(WRITER, tag=tag, max_tokens=6000, temperature=0.8)
    out = pol([{"role": "system", "content": "You write realistic test data. Reply with JSON only."},
               {"role": "user", "content": prompt}], [])
    text = re.sub(r"^```(?:json)?|```$", "", out["content"].strip(), flags=re.M).strip()
    m = re.search(r"\[[\s\S]*\]", text)
    try:
        return json.loads(m.group(0) if m else text)
    except Exception:  # noqa: BLE001
        return []


def ask_prompt(t, n, lang, loc, theme, miss):
    req = ", ".join(tools()[t]["schema"]["function"]["parameters"]["required"])
    return f"""{WORLD}
Tool of Duo, the assistant on the user's iPhone:
{schema_text(t)}

Write {n} different {lang_name(lang)} messages ({loc}) a real person types or says to their phone. Each clearly wants this tool but leaves a REQUIRED argument out or too vague to use, so Duo has to ask ONE short question before calling it. The REQUIRED arguments are {req}: the one left out MUST be one of exactly these (optional arguments may be omitted freely and are never a reason to ask). Never leave out more than one thing. The missing piece could be like: {miss}. Make the rest of the message concrete (names, numbers, times) so only that one thing is open. Vary wording, structure and the missing argument. {theme} Don't mention the tool's name.
For each, write the user's short reply that answers Duo's question (it must contain a concrete, usable value).
Return a JSON array of {{"user": first message, "missing": the name of the required argument that is missing, "question": the single question Duo should ask, "followup": the user's reply, "args": the full arguments Duo should pass after the reply (schema parameters only)}}."""


def hist_prompt(t, n, lang, loc, theme):
    return f"""{WORLD}
Tool of Duo, the assistant on the user's iPhone:
{schema_text(t)}

Write {n} short chat scenarios in {lang_name(lang)} ({loc}). In each, earlier in the chat the user already gave the value of one required argument of this tool (in a plain chat with Duo, not through a tool; Duo answered with text only, e.g. chatting about plans). Then the user's last message asks for the action and does NOT repeat that value ("do it", "ok set that up", "can you do that for the same time?"), so Duo must use the value from the history and call the tool without asking again. {theme}
Return a JSON array of {{"history": [{{"role": "user" or "assistant", "content": text}}, ... 2 to 4 messages, starting with user, ending with an assistant message; do NOT put the last user message in it], "user": last message, "args": the full arguments Duo should pass (schema parameters only)}}."""


def contrast_prompt(t, n, lang, loc, theme):
    return f"""{WORLD}
Tool of Duo, the assistant on the user's iPhone:
{schema_text(t)}

Write {n} different {lang_name(lang)} messages ({loc}) a real person types or says to their phone that need exactly this tool and give EVERYTHING it requires, so Duo calls it straight away and must not ask anything. Make some of them sound loose or vague on the surface (casual, 'later today' resolved by a clock time, 'tomorrow', a place or person named in full, a number with its unit) while still being complete. {theme} Don't mention the tool's name.
Return a JSON array of {{"user": message, "args": the full arguments Duo should pass (schema parameters only)}}."""


def infer_prompt(a, b, n, lang, loc, theme):
    return f"""{WORLD}
Two tools of Duo, the assistant on the user's iPhone:
{schema_text(a)}
{schema_text(b)}

Write {n} different {lang_name(lang)} messages ({loc}) where the user does NOT say the place, person, time or number the second tool needs, but it can be found with the first tool (the phone's agenda, current position, saved contacts, nearby places or parking spot). So Duo should call the first tool, then use its result in the second, and never ask the user. {theme}
Return a JSON array of {{"user": message}}."""


def lang_name(lang):
    return {"en": "English", "es": "Spanish"}[lang]


def grams(s):
    w = re.findall(r"\w+", fold(s))
    return {" ".join(w[i:i + 3]) for i in range(max(1, len(w) - 2))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=31)
    ap.add_argument("--limit-tools", type=int, default=0)
    ap.add_argument("--only", default="")
    ap.add_argument("--sid-prefix", default="c3")
    a = ap.parse_args()
    rng = random.Random(a.seed)
    T = tools()
    req_tools = sorted(t for t in T if T[t]["schema"]["function"]["parameters"].get("required"))
    if a.limit_tools:
        req_tools = req_tools[:a.limit_tools]
    jobs = []
    for t in req_tools:
        for lang in ("en", "es"):
            reps = max(1, round(2 * a.scale))
            for r in range(reps):
                loc = rng.choice(LOCALES[lang]); theme = rng.choice(THEMES)
                jobs.append(("ask", t, lang, ask_prompt(t, 5, lang, loc, theme, "; ".join(rng.sample(MISSING, 3)))))
            jobs.append(("hist", t, lang, hist_prompt(t, 3, lang, rng.choice(LOCALES[lang]), rng.choice(THEMES))))
            for r in range(max(1, round(a.scale))):
                jobs.append(("contrast", t, lang, contrast_prompt(t, 4, lang, rng.choice(LOCALES[lang]), rng.choice(THEMES))))
    for ch in INFER_CHAINS:
        for lang in ("en", "es"):
            for r in range(max(1, round(a.scale))):
                jobs.append(("infer", ch, lang, infer_prompt(ch[0], ch[1], 3, lang, rng.choice(LOCALES[lang]), rng.choice(THEMES))))
    if a.only:
        jobs = [j for j in jobs if j[0] in a.only.split(",")]
    print(len(jobs), "writer jobs", flush=True)

    def run(j):
        try:
            return j, ask_llm(j[3])
        except teachers.Budget:
            return j, []
        except Exception as e:  # noqa: BLE001
            print("writer error", str(e)[:100], flush=True)
            return j, []

    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(run, jobs))
    rows, seen, n = [], [], 0
    for (skind, t, lang, _), arr in res:
        for s in arr if isinstance(arr, list) else []:
            if not isinstance(s, dict) or not isinstance(s.get("user"), str) or len(s["user"]) < 3:
                continue
            g = grams(s["user"])
            if any(len(g & h) / max(1, len(g | h)) >= 0.6 for h in seen):
                continue
            seen.append(g)
            n += 1
            row = {"sid": f"{a.sid_prefix}-{n:05d}", "skind": skind, "kind": "clarify3", "lang": lang, "user": s["user"].strip(), "writer": "glm-5"}
            if skind == "infer":
                row["tools"] = list(t)
            else:
                row["tool"] = t
                row["args"] = s.get("args") if isinstance(s.get("args"), dict) else {}
            if skind == "ask":
                if not str(s.get("followup") or "").strip():
                    n -= 1; seen.pop(); continue
                row["followup"] = str(s["followup"]).strip()
                row["missing"] = str(s.get("missing") or "")[:120]
                req = tools()[t]["schema"]["function"]["parameters"]["required"]
                if not any(r_ in row["missing"] for r_ in req):
                    n -= 1; seen.pop(); continue
            if skind == "hist":
                h = s.get("history")
                if isinstance(h, list) and h and isinstance(h[-1], dict) and h[-1].get("role") == "user":
                    h = h[:-1]
                if not (isinstance(h, list) and 1 <= len(h) <= 6 and all(isinstance(m, dict) and m.get("role") in ("user", "assistant")
                                                                        and isinstance(m.get("content"), str) for m in h)
                        and h[0]["role"] == "user" and h[-1]["role"] == "assistant"):
                    n -= 1; seen.pop(); continue
                row["history"] = [{"role": m["role"], "content": m["content"]} for m in h]
            rows.append(row)
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(len(rows), Counter(r["skind"] for r in rows), Counter(r["lang"] for r in rows), f"spend {teachers.spend_total():.2f}")


if __name__ == "__main__":
    sys.exit(main())
