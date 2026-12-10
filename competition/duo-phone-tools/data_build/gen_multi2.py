"""Run 2 multi-step scenarios, written by GLM-5 (open weights, Bedrock). Chains are fixed here (tool ids), the writer only
writes what users say. Kinds (field `sub`):
  plain2 / plain3  2 or 3 tools in order, each step needs the previous result
  cond_true / cond_false  a conditional second step; fixtures make the condition true (run it) or false (stop and say so)
  fail_first / fail_second  a permission is off for tool 1 (stop, do not call tool 2) or for tool 2 (call it, report it failed)
  risky_last  the last tool sends/shares/calls: run the lookups, then ask, then call after "yes"
Writes scenarios with sid m2-NNNN. python gen_multi2.py --out build/m2-scenarios.jsonl
"""
import argparse, json, os, random, re, sys
from concurrent.futures import ThreadPoolExecutor
import teachers
from tools_ios import tools
from gen_scenarios import WORLD, schema_text, CHAINS

HERE = os.path.dirname(os.path.abspath(__file__))
WRITER = "zai.glm-5"

NEW2 = [("today_agenda_phone", "commute_time"), ("meet_halfway", "open_in_maps"), ("meet_halfway", "walk_time_to"),
        ("commute_time", "leave_by_alert"), ("commute_time", "timer"), ("trip_local_time", "timezone_convert"),
        ("trip_local_time", "add_event_quick"), ("color_convert", "contrast_check"), ("base64_codec", "word_count"),
        ("number_to_words", "case_convert"), ("roman_numerals", "number_to_words"), ("loan_calculator", "percentage_calc"),
        ("unit_convert", "percentage_calc"), ("percentage_calc", "tip_split"), ("url_clean", "open_deep_link"),
        ("photo_text_extract", "translate_text"), ("scan_to_text", "translate_text"), ("random_pick", "walk_time_to"),
        ("random_pick", "open_in_maps"), ("visit_timeline", "open_in_maps"), ("resting_heart_trend", "move_reminder"),
        ("weekly_activity", "move_reminder"), ("smart_home_hubs", "home_servers"), ("word_count", "number_to_words"),
        ("json_format", "word_count"), ("translate_text", "case_convert"), ("elevation_here", "where_am_i"),
        ("where_am_i", "open_in_maps"), ("sleep_summary", "move_reminder"), ("nearby_finder", "leave_by_alert")]
TRIPLES = [("today_agenda_phone", "walk_time_to", "leave_by_alert"), ("nearby_finder", "walk_time_to", "open_in_maps"),
           ("nearby_finder", "walk_time_to", "remind_me_at_place"), ("currency_convert", "tip_split", "number_to_words"),
           ("where_am_i", "nearby_finder", "walk_time_to"), ("where_did_i_park", "walk_time_to", "open_in_maps"),
           ("today_agenda_phone", "timezone_convert", "add_event_quick"), ("translate_text", "case_convert", "read_aloud"),
           ("step_summary", "weekly_activity", "move_reminder"), ("sleep_summary", "resting_heart_trend", "move_reminder"),
           ("date_diff", "timezone_convert", "add_event_quick"), ("unit_convert", "calculator_steps", "number_to_words"),
           ("network_check_iphone", "home_servers", "find_printer"), ("commute_time", "leave_by_alert", "timer"),
           ("meet_halfway", "walk_time_to", "open_in_maps"), ("today_agenda_phone", "commute_time", "leave_by_alert"),
           ("scan_to_text", "translate_text", "read_aloud"), ("loan_calculator", "percentage_calc", "tip_split"),
           ("random_pick", "walk_time_to", "open_in_maps"), ("whose_number", "remind_me_at_home", "timer"),
           ("battery_health", "device_status", "iphone_storage_check"), ("currency_convert", "percentage_calc", "tip_split"),
           ("where_am_i", "walk_time_to", "leave_by_alert"), ("trip_local_time", "timezone_convert", "add_event_quick"),
           ("nearby_finder", "open_in_maps", "timer"), ("today_agenda_phone", "meet_halfway", "open_in_maps"),
           ("url_clean", "word_count", "case_convert"), ("weekly_activity", "step_summary", "move_reminder"),
           ("where_did_i_park", "walk_time_to", "leave_by_alert"), ("sleep_summary", "weekly_activity", "step_summary")]
# conditional: (tool1, tool2, condition text hint, fixtures when true, fixtures when false)
COND = [("battery_health", "low_power_shortcut", "the battery is below 30%", {"@battery": "12 unplugged"}, {"@battery": "78 unplugged"}),
        ("battery_health", "charge_before_you_go", "the battery is below 40%", {"@battery": "21 unplugged"}, {"@battery": "85 unplugged"}),
        ("step_summary", "move_reminder", "I am behind my 10000 steps goal", {"@steps": "6000,5000,4000,5000,6000,4000,3000"}, {"@steps": "9000,9000,9000,9000,9000,9000,12500"})]
RISKY2 = [("today_agenda_phone", "text_contact"), ("where_am_i", "share_text"), ("where_am_i", "text_contact"), ("walk_time_to", "share_my_eta"),
          ("commute_time", "text_contact"), ("commute_time", "share_my_eta"), ("battery_health", "text_contact"), ("translate_text", "share_text"),
          ("currency_convert", "share_text"), ("step_summary", "share_text"), ("sleep_summary", "text_contact"), ("whose_number", "call_contact"),
          ("whose_number", "text_contact"), ("nearby_finder", "share_text"), ("nearby_finder", "text_contact"), ("where_did_i_park", "share_text"),
          ("where_did_i_park", "text_contact"), ("unit_convert", "share_text"), ("today_agenda_phone", "share_text"), ("timezone_convert", "text_contact"),
          ("date_diff", "text_contact"), ("password_generator", "share_text"), ("meet_halfway", "share_my_eta"), ("meet_halfway", "text_contact"),
          ("weekly_activity", "share_text"), ("device_status", "text_contact"), ("random_pick", "text_contact"), ("tip_split", "share_text")]
RISKY3 = [("nearby_finder", "walk_time_to", "share_my_eta"), ("where_am_i", "nearby_finder", "text_contact"), ("today_agenda_phone", "commute_time", "share_my_eta"),
          ("currency_convert", "tip_split", "text_contact"), ("translate_text", "word_count", "share_text"), ("where_did_i_park", "walk_time_to", "share_my_eta"),
          ("step_summary", "weekly_activity", "share_text"), ("meet_halfway", "walk_time_to", "text_contact")]
DENY = {"location": "location", "motion": "motion", "health": "health", "calendar": "calendar", "contacts": "contacts", "reminders": "reminders",
        "camera": "camera", "nfc": "nfc", "local.network": "localNetwork"}


def deny_key(t):
    for p in tools()[t]["permissions"]:
        if p in DENY:
            return DENY[p]
    return None


def fixture_fail(t, rng):
    k = deny_key(t)
    return {"@deny": k} if k else None


def prompt(chain, sub, n, theme):
    sch = "\n".join(schema_text(t) for t in chain)
    order = " then ".join(chain)
    base = f"""{WORLD}
Tools of Duo, the assistant on the user's iPhone:
{sch}

Write {n} messages (about half English, half Spanish (Spain)) where the user asks for something that needs these tools IN THIS ORDER: {order}. The message must clearly ask for ALL {len(chain)} steps (one per tool, nothing left out, no extra tools), e.g. {len(chain)} requests chained with 'and then'. """
    extra = {
        "plain": "Each later step must clearly depend on the result of the step before (a time, place, number, name or text the user cannot know yet), so the user does not state it. The user asks for the whole thing in one message and wants it done, not suggestions. Mix phrasings: one sentence with 'and', 'then', 'and then', or two short sentences. Rules: no conditions ('if ...'); the message is self-contained, so when a tool needs text, numbers, a name or a place from the user (a text to count or convert, an amount, a person, a destination), put it LITERALLY in the message (never 'the draft I wrote', 'that discount', 'the text above'); the assistant must be able to do every step with the tools and the phone's own data (calendar, location, contacts, battery, steps), never anything it cannot see.",
        "cond": "",
        "fail": "The user asks for the whole thing in one message and wants it done, no conditions. The later step depends on the result of the step before (the user does not state it). When a tool needs text, numbers, a name or a place from the user, put it LITERALLY in the message.",
        "risky": "The last tool sends, shares or calls someone: the user clearly wants that to happen at the end, using what the earlier steps return (so the user does not state it), and names who or where when needed (a contact like Bea Ruiz, Carlos Ruiz, Ana García, Mamá, Laura Martín, Javier López). The user asks for the whole thing in one message, no conditions. When a tool needs text, numbers or a place from the user, put it LITERALLY in the message. Do not mention WhatsApp, email or any app: just 'send', 'text', 'share' or 'call'.",
    }[sub]
    tail = f" {theme}" if theme else ""
    return base + extra + tail + """
Vary wording, length, tone (casual, terse, polite, voice-dictated, the odd typo) and the values. Don't mention tool names.
Return a JSON array of {"lang": "en" or "es", "user": message, "key_values": [the literal values the user stated that must show up in tool arguments (e.g. an amount, a currency code, a person's name, a place, a duration); short strings; [] if none]}."""


def cond_prompt(a, b, hint, n, theme):
    return f"""{WORLD}
Tools of Duo, the assistant on the user's iPhone:
{schema_text(a)}
{schema_text(b)}

Write {n} messages (about half English, half Spanish (Spain)) where the user asks to check something and ONLY IF {hint}, also do a second thing with the other tool. The user states the condition in the message (like "if ... then ..." / "si ... entonces ..."). {theme}
Vary wording, length, tone and values. Don't mention tool names.
Return a JSON array of {{"lang": "en" or "es", "user": message, "key_values": []}}."""


def ask(p, tag="writer"):
    pol = teachers.policy_for(WRITER, tag=tag, max_tokens=6000, temperature=0.8)
    out = pol([{"role": "system", "content": "You write realistic test data. Reply with JSON only."}, {"role": "user", "content": p}], [])
    text = re.sub(r"^```(?:json)?|```$", "", out["content"].strip(), flags=re.M).strip()
    m = re.search(r"\[[\s\S]*\]", text)
    try:
        return json.loads(m.group(0) if m else text)
    except Exception:  # noqa: BLE001
        return []


THEMES = ["Lean to everyday errands and family.", "Lean to work, meetings and money.", "Lean to travel, commuting and weekends.",
          "Lean to health, sport and the home.", "Lean to very short, voice-dictated or sloppy messages.", "Lean to long, detailed, polite messages."]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="build/m2-scenarios.jsonl")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--subs", default="", help="comma list of subs to write (default all)")
    a = ap.parse_args()
    rng = random.Random(21)
    T = tools()
    pairs = list(dict.fromkeys(CHAINS + NEW2))
    jobs = []  # (sub, chain, fixtures, prompt)
    th = lambda i: THEMES[i % len(THEMES)]
    n = lambda k: max(1, round(k * a.scale))
    for i, c in enumerate(pairs):
        jobs.append(("plain2", c, {}, prompt(c, "plain", n(6), th(i))))
        jobs.append(("plain2", c, {}, prompt(c, "plain", n(4), th(i + 3))))
    for i, c in enumerate(TRIPLES):
        jobs.append(("plain3", c, {}, prompt(c, "plain", n(6), th(i))))
        jobs.append(("plain3", c, {}, prompt(c, "plain", n(4), th(i + 2))))
    for i, (x, y, hint, ft, ff) in enumerate(COND):
        for sub, fx in (("cond_true", ft), ("cond_false", ff)):
            for k in range(3):
                jobs.append((sub, (x, y), fx, cond_prompt(x, y, hint, n(5), th(i + k))))
    for i, c in enumerate(pairs):
        k1, k2 = deny_key(c[0]), deny_key(c[1])
        if k2 and k2 != k1:
            jobs.append(("fail_second", c, {"@deny": k2}, prompt(c, "fail", n(3), th(i))))
        if k1 and k1 != k2 and (k2 or True):
            jobs.append(("fail_first", c, {"@deny": k1}, prompt(c, "fail", n(3), th(i + 1))))
    for i, c in enumerate(TRIPLES):
        ks = [deny_key(t) for t in c]
        if ks[2] and ks[2] not in ks[:2]:
            jobs.append(("fail_second", c, {"@deny": ks[2]}, prompt(c, "fail", n(3), th(i))))
        if ks[1] and ks[1] not in (ks[0], ks[2]):
            jobs.append(("fail_second", c, {"@deny": ks[1]}, prompt(c, "fail", n(3), th(i + 4))))
    for i, c in enumerate(RISKY2 + RISKY3):
        for k in range(2 if len(c) == 2 else 3):
            jobs.append(("risky_last", c, {}, prompt(c, "risky", n(5), th(i + k))))
    if a.subs:
        jobs = [j for j in jobs if j[0] in a.subs.split(",")]
    print(f"{len(jobs)} writer jobs", flush=True)

    def run(j):
        try:
            return ask(j[3])
        except teachers.Budget:
            return []
    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(run, jobs))
    rows, seen = [], set()
    from fmt import fold
    for (sub, chain, fx, _), arr in zip(jobs, res):
        for s in arr if isinstance(arr, list) else []:
            if not isinstance(s, dict) or not isinstance(s.get("user"), str) or len(s["user"]) < 8:
                continue
            f = fold(s["user"])
            if f in seen:
                continue
            seen.add(f)
            kv = [str(x) for x in (s.get("key_values") or []) if isinstance(x, (str, int, float)) and str(x).strip()]
            rows.append({"sid": f"m2-{len(rows) + 1:04d}", "kind": "multi", "sub": sub, "lang": "es" if s.get("lang") == "es" else "en",
                         "user": s["user"].strip(), "tools": list(chain), "key_values": kv[:5], "fixtures": fx, "writer": "glm-5"})
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(len(rows), Counter(r["sub"] for r in rows), Counter(r["lang"] for r in rows), f"spend {teachers.spend_total():.2f}")


if __name__ == "__main__":
    sys.exit(main())
