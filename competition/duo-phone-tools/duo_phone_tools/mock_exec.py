"""Mock executor for Duo's iPhone tools: runs the REAL tool scripts (tools/packages/<id>/main.js, copied from
ToolCatalog/packages on duo-claude main) in node (default, any OS; macOS `jsc` kept for the parity check) with the app's prelude (`duo.call`, `duo.t`, `duo.language`) and a fake
iPhone (phone_shim.js, data in world.json) answering every primitive the 96 iOS tools call, the way
ToolPrimitivesPhone.swift / ToolPrimitivesPortable.swift / ToolPrimitivesPersonal.swift do over the tests'
FakePhoneServices and FakePersonalStores. Fixed clock: Saturday 2026-12-05 10:30 Europe/Madrid.

    run_tool(tool_id, args, lang="en", fixtures=None) -> {"ok", "text", "english", "data", "error", "effects"}

- Inputs are checked and filled like ToolRuntime.validated (defaults, required, types, options); a bad input
  comes back ok False with the runtime's message made plain (PhoneToolRunner.plain).
- A script that throws comes back ok False with the app's text: "The tool failed: Error: <message>". A tool that
  catches a refusal returns its own sentence (ok True), as on the phone.
- A primitive the manifest didn't ask for, or a per-run cap, fails the whole run ("X needs Y, which Z didn't ask
  for"), like `ToolRunContext.denial`.
- Fixtures (FakePhoneServices' "@" keys): @deny / @unavailable (locationWhenInUse, locationAlways, location,
  motion, health, camera, notifications, photosAdd, contacts, calendar, reminders, nfc, localNetwork), @battery
  "15 charging lowpower hot", @faceID no, @confirm no, @nfc no, @tag a|b, @scan receipt/card/flight/wifi/plain,
  @pick, @codes a|b, @network "cellular lowdata"/none, @here "lat,lon", @lan none, @visits none, @clipboard,
  @steps "a,b,...", @store.<tool> JSON; plus @error.<primitive> "message", @contacts JSON list, @events JSON list,
  @search.<word> JSON place list or "none", @fences JSON, @notifications JSON, @scanCancel/@pickCancel/@nfcCancel yes.

    python mock_exec.py <tool> '<json args>' [es] ['<json fixtures>']
    python mock_exec.py --examples        # every manifest example of the 96 iOS tools
    python mock_exec.py --smoke           # every tool once with plausible args, en and es
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zoneinfo
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PACKAGES = os.environ.get("DUO_PACKAGES") or os.path.join(ROOT, "tools", "packages")
# JS engine: DUO_JS=node (default) or jsc (macOS only, for the parity gate); DUO_SHIM picks another shim file.
ENGINE = os.environ.get("DUO_JS", "node")
JSC = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/A/Helpers/jsc"
_NODE = None


def find_node(install=True):
    """node for the tool scripts: DUO_NODE, then PATH, then the `nodejs-wheel-binaries` wheel (pip-installed when
    missing and `install` is true; the Halo image ships none)."""
    global _NODE
    if _NODE:
        return _NODE
    found = os.environ.get("DUO_NODE") or shutil.which("node") or shutil.which("nodejs")
    if not found:
        target = os.environ.get("DUO_NODE_WHEEL_DIR") or os.path.join(os.path.expanduser("~"), ".cache", "duo_phone_tools", "node-wheel")
        sys.path.insert(0, target)  # a previous run's install
        try:
            from nodejs_wheel import executable
        except ImportError:
            if not install or os.environ.get("DUO_NO_INSTALL_NODE"):
                raise SystemExit("node is not installed. Install nodejs (or `pip install nodejs-wheel-binaries`), or set DUO_NODE.")
            print(f"node not found: installing the nodejs-wheel-binaries wheel into {target}", file=sys.stderr, flush=True)
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--target", target, "nodejs-wheel-binaries"], check=True)
            import importlib
            importlib.invalidate_caches()
            from nodejs_wheel import executable
        found = os.path.join(executable.ROOT_DIR, "bin", "node")
    _NODE = found
    return found


NODE_RUNNER = os.path.join(HERE, "node_runner.js")
NOW_MS = 1796463000000  # 2026-12-05T10:30:00+01:00
SHIM = open(os.environ.get("DUO_SHIM") or os.path.join(HERE, "phone_shim.js")).read()
WORLD = json.load(open(os.path.join(HERE, "world.json")))
ZONES = sorted(z for z in zoneinfo.available_timezones() if "/" in z and not z.startswith(("Etc/", "SystemV/", "posix/", "right/")))

# The app's prelude (Sources/DuoCore/ToolKit/ToolRuntime.swift, ToolScript.prelude), evaluated as its own program.
PRELUDE = '''"use strict";
var duo = Object.freeze({
  language: __language,
  call: function (name, args) {
    var reply = JSON.parse(__native(String(name), JSON.stringify(args === undefined ? {} : args)));
    if (reply.error) { throw new Error(reply.error); }
    return reply.value;
  },
  t: function (en, es) { return { en: en, es: es }; }
});
'''

FOOTER = '''
var __out;
try {
  if (typeof run !== "function") throw "the script has no run(input)";
  var __r = run(__INPUT);
  __out = { ok: true, result: (__r === undefined || __r === null) ? null : JSON.parse(JSON.stringify(__r)) };
} catch (e) { __out = { ok: false, thrown: String(e) }; }
__out.denial = __S.denial; __out.effects = __S.effects;
print("__RESULT__" + JSON.stringify(__out));
'''


def ios_tool_ids():
    return sorted(d for d in os.listdir(PACKAGES) if os.path.exists(os.path.join(PACKAGES, d, "manifest.json")))


@lru_cache(maxsize=None)
def manifest(tool_id):
    return json.load(open(os.path.join(PACKAGES, tool_id, "manifest.json")))


@lru_cache(maxsize=None)
def source(tool_id):
    return open(os.path.join(PACKAGES, tool_id, "main.js")).read()


def _cap(s):
    return s[:1].upper() + s[1:]


def plain(message, lang):
    """PhoneToolRunner.plain: an error as a sentence for the user."""
    if message.startswith("not allowed: "):
        return _cap(message[len("not allowed: "):])
    if message.startswith("not available: "):
        return ("No disponible aquí: " if lang == "es" else "Not available here: ") + message[len("not available: "):]
    return _cap(message)


def _num_text(n):
    return str(int(n)) if float(n).is_integer() else repr(float(n))


def validated(args, m):
    """ToolRuntime.validated: required present, defaults filled, types coerced, options checked. Raises ValueError."""
    out = {}
    for f in m.get("inputs", []):
        name, t = f["name"], f["type"]
        v = args.get(name, f.get("default"))
        if v is None:
            if f.get("required"):
                raise ValueError(f"{name} is required")
            continue
        if t in ("number", "integer"):
            if isinstance(v, str):
                try:
                    v = float(v.strip())
                    v = int(v) if v.is_integer() else v
                except ValueError:
                    pass
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ValueError(f"{name} must be a number")
        elif t == "boolean":
            if isinstance(v, str):
                v = v in ("true", "yes", "1")
            if not isinstance(v, bool):
                raise ValueError(f"{name} must be true or false")
        elif t == "string":
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                v = _num_text(v)
            if not isinstance(v, str):
                raise ValueError(f"{name} must be text")
            if f.get("options") and v not in f["options"]:
                raise ValueError(f"{name} must be one of {', '.join(f['options'])}")
        out[name] = v
    return out


def _fail(text, error, effects=None):
    return {"ok": False, "text": text, "english": text, "data": None, "error": error, "effects": effects or []}


def _run(tool_id, args_json, lang, fixtures_json):
    args, fixtures = json.loads(args_json), json.loads(fixtures_json)
    if tool_id not in IOS_IDS:
        return _fail("Esa herramienta no está en este iPhone." if lang == "es" else "That tool isn't on this iPhone.", "unknown tool")
    m = manifest(tool_id)
    try:
        inp = validated(args, m)
    except ValueError as e:
        return _fail(plain(str(e), lang), str(e))
    if fixtures.get("@confirm") == "no" and False:
        pass
    seed = int(hashlib.sha256((tool_id + args_json + fixtures_json).encode()).hexdigest()[:8], 16)
    cfg = {"world": WORLD, "fixtures": fixtures, "lang": lang, "nowMs": NOW_MS, "seed": seed, "zones": ZONES,
           "model": True, "manifest": {"id": m["id"], "permissions": m.get("permissions", []), "hosts": m.get("hosts", [])}}
    with tempfile.TemporaryDirectory(prefix="duo-mock-") as d:
        files = []
        for name, text in (("a_shim.js", "var __CFG = " + json.dumps(cfg) + ";\n" + SHIM + "\nvar __language = " + json.dumps(lang) + ";\n"),
                           ("b_prelude.js", PRELUDE), ("c_main.js", source(tool_id)),
                           ("d_footer.js", "var __INPUT = " + json.dumps(inp) + ";\n" + FOOTER)):
            p = os.path.join(d, name)
            open(p, "w").write(text)
            files.append(p)
        env = dict(os.environ, TZ="Europe/Madrid")
        cmd = [JSC] + files if ENGINE == "jsc" else [find_node(), NODE_RUNNER] + files
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30, env=env)
    line = next((l for l in r.stdout.splitlines() if l.startswith("__RESULT__")), None)
    if line is None:
        msg = (r.stderr or r.stdout).strip().splitlines()
        return _fail(plain("the tool failed: " + (msg[-1] if msg else "no output"), lang), ENGINE + ": " + "\n".join(msg[-3:]))
    out = json.loads(line[len("__RESULT__"):])
    effects = out.get("effects") or []
    if out.get("denial"):
        return _fail(plain(out["denial"], lang), out["denial"], effects)
    if not out["ok"]:
        msg = "the tool failed: " + out["thrown"]
        return _fail(plain(msg, lang), msg, effects)
    res = out["result"]
    if res is None:
        return _fail(plain("the tool failed: run returned nothing", lang), "run returned nothing", effects)
    text = res.get("text") if isinstance(res, dict) else None
    english = (text.get("en") if isinstance(text, dict) else text) or ""
    spanish = (text.get("es") if isinstance(text, dict) else None) or english
    data = res.get("data") if isinstance(res, dict) else None
    if not english and data is None and not res.get("files"):
        return _fail(plain("returned nothing", lang), "returned nothing", effects)
    return {"ok": True, "text": spanish if lang == "es" else english, "english": english, "data": data, "error": None,
            "effects": effects}


IOS_IDS = set(ios_tool_ids())


@lru_cache(maxsize=4096)
def _cached(tool_id, args_json, lang, fixtures_json):
    return json.dumps(_run(tool_id, args_json, lang, fixtures_json))


def run_tool(tool_id, args, lang="en", fixtures=None):
    """Runs one iPhone tool on the fake phone. Returns {"ok", "text" (in lang, like ToolRunResult.shown), "english",
    "data", "error", "effects" (what it wrote, shared, opened, scheduled...)}."""
    return json.loads(_cached(tool_id, json.dumps(args or {}, sort_keys=True, ensure_ascii=False), lang,
                              json.dumps(fixtures or {}, sort_keys=True, ensure_ascii=False)))


# ------------------------------------------------------------------------------------------------ self-checks
def check_examples(verbose=True):
    total = passed = 0
    fails = []
    for tid in ios_tool_ids():
        for i, ex in enumerate(manifest(tid).get("examples", [])):
            total += 1
            fx = {k: v for k, v in (ex.get("fixtures") or {}).items() if k.startswith("@")}
            other = {k: v for k, v in (ex.get("fixtures") or {}).items() if not k.startswith("@")}
            r = run_tool(tid, ex.get("input", {}), "en", fx)
            problems = []
            if other:
                problems.append(f"file fixtures {list(other)} not supported")
            if ex.get("error"):
                if r["ok"] or ex["error"] not in (r["error"] or "") + r["english"]:
                    problems.append(f"expected error {ex['error']!r}, got ok={r['ok']} {r['english'][:120]!r}")
            else:
                if not r["ok"]:
                    problems.append(f"failed: {r['english'][:200]}")
                for c in ex.get("contains", []):
                    if c not in r["english"]:
                        problems.append(f"{c!r} not in {r['english'][:200]!r}")
                for k, want in (ex.get("data") or {}).items():
                    got = (r["data"] or {}).get(k) if isinstance(r["data"], dict) else None
                    close = isinstance(got, (int, float)) and isinstance(want, (int, float)) and not isinstance(got, bool) \
                        and abs(got - want) < 1e-6 * max(1, abs(want))
                    if got != want and not close:
                        problems.append(f"data.{k}={got!r} want {want!r}")
            if problems:
                fails.append((tid, i, problems))
                if verbose:
                    print(f"FAIL {tid} #{i}: {'; '.join(problems)}")
            else:
                passed += 1
    print(f"\n{passed}/{total} examples pass ({100 * passed / max(total, 1):.1f}%)")
    return passed, total, fails


SMOKE = {
    "activity_breakdown": {}, "add_event_quick": {"title": "Dentist", "start": "2026-12-09T10:00", "location": "Clínica Sol"},
    "base64_codec": {"text": "hola Duo"}, "battery_health": {}, "birthday_reminders": {"days": 14},
    "boarding_pass_scan": {}, "calculator_steps": {"expression": "(12+8)*3/4"}, "call_contact": {"name": "Mamá"},
    "case_convert": {"text": "hello duo world", "to": "snake"}, "cast_targets": {}, "charge_before_you_go": {},
    "clipboard_place_eta": {}, "clipboard_to_reminder": {"due": "2026-12-06T09:00"}, "color_convert": {"color": "#FF5125"},
    "commute_time": {"to": "home"}, "contrast_check": {"foreground": "#777777", "background": "#FFFFFF"},
    "copy_my_address": {}, "currency_convert": {"amount": 50, "from": "EUR", "to": "USD"},
    "date_diff": {"from": "2026-12-05", "to": "2026-12-25"}, "device_status": {}, "elevation_here": {},
    "find_printer": {}, "flashlight": {"on": True}, "floors_climbed": {}, "focus_timer": {"minutes": 25},
    "home_servers": {}, "iphone_battery_tips": {}, "iphone_storage_check": {}, "json_format": {"text": "{\"a\":1,\"b\":[1,2]}"},
    "leave_by_alert": {"place": "airport", "inMinutes": 180}, "loan_calculator": {"principal": 200000, "annual_rate": 3.5, "years": 25},
    "low_power_shortcut": {"turn": "on"}, "markdown_table": {"text": "name,age\nAna,30\nBea,28"},
    "meet_halfway": {"place": "Atocha"}, "meeting_checkin": {"hours": 24}, "move_reminder": {},
    "nearby_devices": {}, "nearby_finder": {"query": "pharmacy"}, "network_check_iphone": {}, "nfc_read_tag": {},
    "nfc_tag_action": {}, "nfc_tag_setup": {"action": "link", "value": "https://with-duo.com", "label": "desk"},
    "number_to_words": {"number": 1234.5, "language": "es"}, "open_deep_link": {"url": "https://with-duo.com"},
    "open_in_maps": {"place": "Museo del Prado"}, "park_here": {"note": "Level -2, pillar B4"},
    "passphrase_generator": {"words": 4}, "password_generator": {"length": 16}, "percentage_calc": {"mode": "of", "a": 15, "b": 80},
    "photo_qr_read": {}, "photo_text_extract": {}, "place_reminders": {}, "qr_scan": {}, "random_pick": {"mode": "dice", "dice": "2d6"},
    "read_aloud": {"text": "Buenos días"}, "receipt_to_expense": {}, "regex_test": {"pattern": "\\d+", "text": "a1 b22 c333"},
    "remind_me_at_home": {"text": "Take the bins out"}, "remind_me_at_place": {"place": "supermarket", "text": "Buy milk"},
    "remind_me_when_leaving": {"text": "Grab your keys"}, "resting_heart_trend": {}, "roman_numerals": {"value": "2026"},
    "run_shortcut": {"name": "Good Night"}, "scan_business_card": {}, "scan_document_pdf": {}, "scan_event_to_calendar": {},
    "scan_to_reminders": {}, "scan_to_text": {}, "scheduled_reminders": {}, "share_my_eta": {"place": "Café Comercial"},
    "share_text": {"text": "See you at 8!"}, "sleep_summary": {}, "smart_home_hubs": {}, "speed_now": {},
    "start_place_tracking": {"on": True}, "step_summary": {"goal": 10000}, "system_overview": {},
    "text_contact": {"name": "Laura", "message": "Running 10 minutes late"}, "timer": {"duration": "10 min", "label": "Tea"},
    "timezone_convert": {"to": "Tokyo"}, "tip_split": {"bill": 84.5, "tip_percent": 10, "people": 3},
    "today_agenda_phone": {}, "translate_text": {"text": "Good morning", "to": "French"}, "travel_day_pack": {"departsInMinutes": 240},
    "trip_local_time": {"homeZone": "America/New_York"}, "unit_convert": {"value": 5, "from": "km", "to": "miles"},
    "url_clean": {"url": "https://example.com/a?utm_source=x&id=3"}, "uuid_generator": {"count": 2},
    "visit_timeline": {}, "walk_time_to": {"place": "Museo del Prado"}, "weekly_activity": {}, "where_am_i": {},
    "where_did_i_park": {}, "whose_number": {"number": "+34 612 345 678"}, "wifi_qr_password": {}, "word_count": {"text": "One two three. Four five."},
}


def smoke():
    bad = 0
    for tid in ios_tool_ids():
        for lang in ("en", "es"):
            r = run_tool(tid, SMOKE.get(tid, {}), lang)
            flag = "ok " if r["ok"] and r["text"].strip() else "BAD"
            if flag == "BAD":
                bad += 1
            print(f"{flag} {tid} [{lang}] {r['text'][:150]!r}")
    print(f"\n{bad} bad of {2 * len(IOS_IDS)}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--examples"]:
        check_examples()
    elif sys.argv[1:] == ["--smoke"]:
        smoke()
    else:
        tid = sys.argv[1]
        args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
        lang = sys.argv[3] if len(sys.argv) > 3 else "en"
        fx = json.loads(sys.argv[4]) if len(sys.argv) > 4 else None
        print(json.dumps(run_tool(tid, args, lang, fx), indent=1, ensure_ascii=False))
