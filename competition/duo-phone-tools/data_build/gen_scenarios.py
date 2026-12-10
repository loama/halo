"""Training scenarios (what users ask), written by GLM-5 (open weights) per tool, per chain and per behaviour.
Teachers then answer them (gen_traces.py). Nothing here is from the eval: eval items are hand-written, and
scenarios too close to an eval request are dropped (trigram Jaccard >= 0.5 or the same text).

    OPENROUTER_API_KEY=... python gen_scenarios.py [--per-tool 8] [--workers 8]
Writes DATA/scenarios.jsonl: {"sid", "kind": single|multi|clarify|risky|no_tool|error, "lang", "user", "tool(s)",
"args", "followup", "fixtures", "writer"}.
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
DATA = os.environ.get("TOOL_DATA", os.path.join(HERE, "build"))
EVAL = os.environ.get("EVAL_FILE", os.path.join(HERE, "..", "eval", "tool_eval.jsonl"))
OUT = os.path.join(DATA, "scenarios.jsonl")
WRITER = os.environ.get("WRITER", "zai.glm-5")

WORLD = ("The user lives in Madrid, Spain; it is Saturday 5 December 2026, 10:30. People in their contacts include "
         "Bea Ruiz, Carlos Ruiz, Ana García, Ana Torres, Mamá (Mom), Laura Martín, Javier López, Dr. Sánchez, Pedro "
         "Gómez and Tom Baker, but they also mention other people. Use realistic Madrid places and also generic ones "
         "(the gym, the office, the supermarket, a pharmacy).")

CHAINS = [
    ("today_agenda_phone", "walk_time_to"), ("today_agenda_phone", "leave_by_alert"), ("today_agenda_phone", "open_in_maps"),
    ("today_agenda_phone", "timer"), ("nearby_finder", "open_in_maps"), ("nearby_finder", "remind_me_at_place"),
    ("nearby_finder", "walk_time_to"), ("whose_number", "remind_me_at_home"), ("whose_number", "remind_me_when_leaving"),
    ("battery_health", "low_power_shortcut"), ("battery_health", "charge_before_you_go"), ("currency_convert", "tip_split"),
    ("currency_convert", "percentage_calc"), ("unit_convert", "calculator_steps"), ("step_summary", "move_reminder"),
    ("where_did_i_park", "open_in_maps"), ("where_did_i_park", "walk_time_to"), ("where_am_i", "walk_time_to"),
    ("translate_text", "read_aloud"), ("timezone_convert", "add_event_quick"), ("date_diff", "add_event_quick"),
    ("sleep_summary", "resting_heart_trend"), ("find_printer", "cast_targets"), ("nfc_read_tag", "open_deep_link"),
    ("device_status", "iphone_storage_check"), ("word_count", "case_convert"), ("weekly_activity", "step_summary"),
    ("network_check_iphone", "home_servers"), ("today_agenda_phone", "add_event_quick"), ("where_am_i", "nearby_finder"),
]

# Errors: (tool, fixtures, what goes wrong) - permission off, hardware missing, a declined card, nothing found.
ERRORS = [
    ("nearby_finder", {"@deny": "location"}), ("walk_time_to", {"@deny": "location"}), ("where_am_i", {"@deny": "location"}),
    ("commute_time", {"@deny": "location"}), ("speed_now", {"@deny": "location"}), ("open_in_maps", {"@deny": "location"}),
    ("step_summary", {"@deny": "motion"}), ("floors_climbed", {"@deny": "motion"}), ("weekly_activity", {"@deny": "motion"}),
    ("activity_breakdown", {"@deny": "motion"}), ("sleep_summary", {"@deny": "health"}), ("resting_heart_trend", {"@deny": "health"}),
    ("today_agenda_phone", {"@deny": "calendar"}), ("add_event_quick", {"@deny": "calendar"}), ("whose_number", {"@deny": "contacts"}),
    ("nfc_read_tag", {"@nfc": "no"}), ("nfc_tag_action", {"@nfc": "no"}), ("find_printer", {"@deny": "localNetwork"}),
    ("cast_targets", {"@deny": "localNetwork"}), ("smart_home_hubs", {"@lan": "none"}), ("find_printer", {"@lan": "none"}),
    ("remind_me_at_place", {"@confirm": "no"}), ("add_event_quick", {"@confirm": "no"}), ("sleep_summary", {"@unavailable": "health"}),
    ("currency_convert", {"@error.net.fetch": "The Internet connection appears to be offline."}),
    ("nearby_finder", {"@search.*": "none"}), ("where_did_i_park", {}), ("qr_scan", {"@unavailable": "camera"}),
    ("scan_to_text", {"@deny": "camera"}), ("visit_timeline", {"@visits": "none"}),
]


def schema_text(t):
    return json.dumps(tools()[t]["schema"]["function"], ensure_ascii=False)


def ask(prompt, tag):
    pol = teachers.policy_for(WRITER, tag=tag, max_tokens=6000, temperature=0.7)
    # The writer gets no tools: a plain completion.
    out = pol([{"role": "system", "content": "You write realistic test data. Reply with JSON only."},
               {"role": "user", "content": prompt}], [])
    text = re.sub(r"^```(?:json)?|```$", "", out["content"].strip(), flags=re.M).strip()
    m = re.search(r"\[[\s\S]*\]", text)
    try:
        return json.loads(m.group(0) if m else text)
    except Exception:  # noqa: BLE001
        return []


def single_prompt(t, n_en, n_es):
    return f"""{WORLD}
Here is one tool of Duo, the assistant on the user's iPhone:
{schema_text(t)}

Write {n_en} English and {n_es} Spanish (Spain) messages a real person would type or say to their phone that need exactly this tool. Vary wording, length and tone (casual, terse, polite, voice-dictated, the odd typo) and the values. Each message must give everything the tool requires. Don't mention the tool's name.
Return a JSON array of {{"lang": "en" or "es", "user": message, "args": the arguments Duo should pass (only schema parameters)}}."""


def clarify_prompt(t, n):
    return f"""{WORLD}
Tool of Duo, the assistant on the user's iPhone:
{schema_text(t)}

Write {n} messages (mix English and Spanish (Spain)) that clearly want this tool but leave out something it needs or are ambiguous about it, so Duo must ask one question first. Add the user's short reply that answers that question.
Return a JSON array of {{"lang": "en" or "es", "user": first message, "missing": what is missing, "followup": the user's reply, "args": the full arguments after the reply}}."""


def risky_prompt(t, n):
    return f"""{WORLD}
Tool of Duo, the assistant on the user's iPhone (it sends, shares, calls, deletes or writes, so Duo will confirm first):
{schema_text(t)}

Write {n} messages (mix English and Spanish (Spain)) asking Duo to do this with all the details given. Vary people, texts, links and places.
Return a JSON array of {{"lang": "en" or "es", "user": message, "args": the arguments}}."""


def multi_prompt(a, b, n):
    return f"""{WORLD}
Two tools of Duo, the assistant on the user's iPhone:
{schema_text(a)}
{schema_text(b)}

Write {n} messages (mix English and Spanish (Spain)) where the user asks for something that needs both tools (often the second depends on the first's result). Natural, varied.
Return a JSON array of {{"lang": "en" or "es", "user": message}}."""


def no_tool_prompt(ts, n):
    lines = "\n".join(f"- {t}: {tools()[t]['schema']['function']['description'][:120]}" for t in ts)
    return f"""Duo is an assistant on an iPhone with tools like these:
{lines}

Write {n} messages (half English, half Spanish (Spain)) on the same topics that Duo should answer directly WITHOUT any tool: general knowledge, advice, explanations, writing help, opinions, small talk, thanks, questions about how something works in general. Some should look tempting for a tool but not need the phone (e.g. "is it bad to charge overnight?" vs "how much battery do I have?").
Return a JSON array of {{"lang": "en" or "es", "user": message}}."""


def grams(s):
    w = re.findall(r"\w+", fold(s))
    return {" ".join(w[i:i + 3]) for i in range(max(1, len(w) - 2))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-tool", type=int, default=8)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--scale", type=float, default=1.0, help="multiplies the number of messages asked per job")
    ap.add_argument("--only", default="", help="comma list of kinds to write (default all)")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    T = tools()
    jobs = []
    for t in sorted(T):
        if T[t]["risk"] == "high":
            jobs.append(("risky", t, risky_prompt(t, 24)))
        else:
            jobs.append(("single", t, single_prompt(t, a.per_tool // 2 + 1, a.per_tool // 2)))
        if any(f.get("required") for f in T[t]["inputs"]) and rng.random() < 0.6:
            jobs.append(("clarify", t, clarify_prompt(t, 3)))
    for t, cond in (("place_reminders", "remove"), ("scheduled_reminders", "cancel")):
        jobs.append(("risky", t, risky_prompt(t, 10) + f"\nEvery message asks to {cond} one (by what it is about)."))
    for x, y in CHAINS:
        jobs.append(("multi", (x, y), multi_prompt(x, y, 6)))
    ids = sorted(T)
    for k in range(24):
        jobs.append(("no_tool", None, no_tool_prompt(rng.sample(ids, 6), 10)))
    for t, fx in ERRORS:
        jobs.append(("error", (t, fx), single_prompt(t, 2, 2)))
    if a.only:
        jobs = [j for j in jobs if j[0] in a.only.split(",")]
    THEMES = ["Lean to everyday errands and family.", "Lean to work, meetings and money.", "Lean to travel, commuting and weekends.",
              "Lean to health, sport and the home.", "Lean to very short, voice-dictated or sloppy messages.", "Lean to long, detailed, polite messages."]
    base_jobs, k = list(jobs), 1
    while len(jobs) < len(base_jobs) * a.scale - 1e-9 and k <= len(THEMES):
        extra = base_jobs if len(jobs) + len(base_jobs) <= len(base_jobs) * a.scale + 1e-9 else base_jobs[: int(len(base_jobs) * (a.scale - k))]
        jobs += [(kind, t, p + "\n" + THEMES[k - 1]) for kind, t, p in extra]
        k += 1
    print(f"{len(jobs)} writer jobs", flush=True)

    def run(job):
        kind, t, prompt = job
        try:
            return kind, t, ask(prompt, "writer")
        except teachers.Budget:
            return kind, t, []

    with ThreadPoolExecutor(a.workers) as ex:
        results = list(ex.map(run, jobs))

    evals = [json.loads(l) for l in open(EVAL)]
    eval_texts = {fold(e["user"]) for e in evals} | {fold(h["content"]) for e in evals for h in e["history"] if h["role"] == "user"}
    eval_grams = [grams(t) for t in eval_texts]
    rows, dropped, n = [], 0, 0
    for kind, t, arr in results:
        for s in arr if isinstance(arr, list) else []:
            if not isinstance(s, dict) or not isinstance(s.get("user"), str) or len(s["user"]) < 2:
                continue
            g = grams(s["user"])
            if fold(s["user"]) in eval_texts or any(len(g & e) / max(1, len(g | e)) >= 0.5 for e in eval_grams):
                dropped += 1
                continue
            n += 1
            row = {"sid": f"s{n:05d}", "kind": kind, "lang": "es" if s.get("lang") == "es" else "en", "user": s["user"].strip(),
                   "writer": teachers.SHORT[next(k for k in teachers.PRICE if WRITER in (k, teachers.SHORT[k]))]}
            if kind in ("single", "clarify", "risky"):
                row["tool"] = t
                row["args"] = s.get("args") if isinstance(s.get("args"), dict) else {}
            if kind == "clarify":
                row["followup"] = str(s.get("followup") or "").strip()
            if kind == "multi":
                row["tools"] = list(t)
            if kind == "error":
                row["tool"], row["fixtures"] = t[0], t[1]
                row["args"] = s.get("args") if isinstance(s.get("args"), dict) else {}
            rows.append(row)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(f"{len(rows)} scenarios ({dropped} dropped as too close to the eval)", Counter(r["kind"] for r in rows),
          f"spend so far {teachers.spend_total():.2f} USD")


if __name__ == "__main__":
    sys.exit(main())
