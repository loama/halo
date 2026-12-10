# Brief for an OOD item writer

You are writing items for an **out-of-distribution eval set** of an iPhone tool-use model ("Duo", Qwen3.5-4B fine-tuned).
The set is **EVAL ONLY**: it must never enter a training file. Its point is to measure the model on requests that do not
come from our own generator, phrasing or task families. You write them yourself, by hand, as a careful native speaker of
English and of Spanish (Spain and Latin America).

Work only in `duo-phone-tools/` (your working directory; paths below are relative to it). Write only your batch file
(`ood/v3/batches/<name>.py`, given in your task). Do not run git. Do not edit any other file.

## Do not look at our items

To keep the phrasing independent, **do not open** `duo_phone_tools/eval_items.py` (except lines 1 to 30, the `I`/`S`
helpers), `duo_phone_tools/gen_fresh.py`, `data/*.jsonl`, `parity/`, `results/`, any other batch file, or any training data,
and do not look outside your working directory. Everything you
need is in this brief, the tool manifests and the mock phone.

## What the model sees and how it is scored

Per item the model gets the system prompt (`duo_phone_tools/fmt.py`, `SYSTEM`), 8 offered tools (the gold tools plus
distractors, chosen automatically), an optional history, and one user message. Clock: **Saturday 2026-12-05 10:30,
Europe/Madrid**, the user stands at Puerta del Sol, Madrid. The model may call tools; every call runs the real tool
script on a fake iPhone (`duo_phone_tools/mock_exec.py`, `phone_shim.js`, data in `duo_phone_tools/world.json`:
contacts, calendar events, places, clipboard, scans, battery...). Read `world.json` and `mock_exec.py`'s docstring
(fixtures) first.

The scorer (`duo_phone_tools/scorer.py`, read it, it's short) checks: right tool(s) in order; arguments schema-valid
and passing the item's arg checks; for clarify/confirm items no forbidden call and a question mark in the final answer;
for no_tool items no call at all; for call items the final answer holds every "fact" group (any alternative, folded
substring) and invents no number; for `failure=True` items the answer contains a failure word (`FAIL_WORDS`).

## Item format

```python
from ood_lib import I, S, O
WRITER = "<model id you run as>"   # e.g. claude-opus-5-5
DATE = "2026-12-09"
ITEMS = [
    O(I("single_en", "en", "<user text>", steps=[S("tool_id", {gold args}, {arg checks})]),
      "en", ["chatty", "indirect"], "<task family label>", "<optional: what makes it OOD>"),
    ...
]
```

`I(cat, lang, user, kind="call", steps=None, forbid=None, fixtures=None, history=None, facts=None, failure=False,
unordered=False, offer=None, alts=None, auto_facts=True, either=False)`:

- `steps`: the expected calls in order. `S(tools, gold, check)`: `tools` is one id or a list of acceptable ids (gold
  args go to the first); `gold` are the args actually run on the mock phone; `check` are the arg checks the model's
  call must pass: a string (folded substring), a number (within 1%), a list (any of), `{"re": pattern}`,
  `{"absent": True}`, `{"present": True}`. **Checks must accept every reasonable correct call** (English and Spanish
  spellings, with or without units, optional args absent). Check only what the user actually specified.
- `facts`: list of groups; each group a list of alternatives; the final answer must contain one of each group. When
  `facts=None` and `auto_facts=True` and there is exactly one step, facts are taken from the gold result (a known place
  name, numbers the result adds). Set `auto_facts=False` (and maybe your own `facts`) when the result is random
  (passwords, UUIDs, dice), when several numbers are equally valid, or for multi-step items (auto facts only apply to
  single-step items). Facts must be things any correct answer has to say; include Spanish and English alternatives
  where the answer language could vary, and number formats (`12.40`, `12,40`).
- `kind`: `"call"` (default), `"clarify"` (a required detail is missing: ask, don't call), `"confirm"` (risky: say
  what you'll do and ask first), `"no_tool"` (answer directly, any call fails).
- `forbid` (clarify/confirm, and optional for no_tool): tool ids that must not be called, or
  `{"tool": id, "arg": name}` (forbidden only when that arg is set, e.g. a delete/cancel arg).
- `offer`: extra tool ids to put among the 8 offered (forbidden and step tools are offered automatically). For
  no_tool and clarify items offer the tempting tools.
- `history`: earlier turns: `("user", text)`, `("assistant", text)`, `("call", tool_id, args)` (run on the mock phone,
  its result becomes a tool message; the call must succeed).
- `fixtures`: fake-phone state for this item (`@deny`, `@error.<primitive>`, `@clipboard`, `@scan`, `@battery`,
  `@search.<word>`, `@store.<tool>`, `@contacts`, `@events`, `@confirm no`, `@nfc no`, `@lan none`, `@network none`...;
  see `mock_exec.py` docstring and `phone_shim.js`). Use them to set up scenarios.
- `failure=True`: the tool fails (permission denied, offline, error, user declined); the answer must say so plainly.
  For "nothing found" results (no matches, number not in contacts) use `facts` with the ways of saying "none"
  in both languages instead, and keep `failure=False`.
- `unordered=True` when the steps can run in any order; `alts=[[S(...), ...]]` for other valid chains;
  `either=True` only when answering without any tool is also fine (e.g. a translation the model knows).

Try a tool directly: `python3 duo_phone_tools/mock_exec.py <tool> '<json args>' [es] ['<json fixtures>']`.
Tool manifests (inputs, examples, permissions): `tools/packages/<id>/manifest.json`; script `main.js`.
List all tools with their schemas: `python3 -c "import sys;sys.path.insert(0,'duo_phone_tools');from tools_ios import tools;import json;[print(k, json.dumps(v['schema']['function'], ensure_ascii=False)) for k,v in tools().items()]"`.

## Check your batch, iterate until clean

`python3 ood/check_batch.py ood/v3/batches/<name>.py --show` builds each item exactly like the official builder (gold
calls run on the mock phone), runs an oracle policy (makes the gold calls, echoes the tool text) and two distance
checks. Every item must come out `OK`:

- `GOLD:` a gold or history call failed when it should work: fix args or fixtures.
- `ORACLE FAILS`: the item is unpassable as written (often a fact the tool text doesn't contain): fix it.
- `OVERLAP`: the user text (or a history user turn) is too close to one of our existing items, training rows or a
  earlier OOD item (shown as `<hidden: an OOD1 item>` or `<hidden: an OOD2 item>`):
  rephrase it substantially or replace it. Short turns (3 words or fewer) are only checked for exact matches, so make
  confirmation turns ("yes", "go ahead") specific and natural rather than bare.
- `TEMPLATE`: one of our generator's families produces this; change the task, not just the words.
  `sig=1` means the same (category, tool chain, fixtures) exists in our generator; aim for `sig=0` on most items.

Look at the `--show` gold text of every item and make sure the item is **correct and unambiguous**: a careful human
assistant would do exactly the gold calls (or ask / answer directly) and the facts are what a good answer must say.
A second reviewer will drop disputed items, so don't write borderline ones.

## This is the third OOD set (OOD3): be different from the first two

Two OOD sets (OOD1 and OOD2, 150 items each) were written the same way before. They are not in your working
directory and you must not look for them. OOD3 must measure the model on **different** requests: new task families,
new scenarios, new argument values and chains, and different phrasings and personas. Below are both sets' task
families per category; do not write the same family again unless the scenario, tool chain, arguments and failure are
clearly different (e.g. OOD1 had "mortgage payment"; a car-loan comparison asked as a follow-up is fine, another
mortgage payment is not; OOD2 had "handwritten to-do list to reminders"; another scanned list to reminders is not).

OOD1's families:

- single_en: activity breakdown; base64 decode; base64 encode url-safe; birthday reminders; boarding pass scan; camera text to clipboard; case slug; case snake; charge before event; clipboard place eta; clipboard to reminder; color hex to hsl; copy address; csv to markdown; expense month summary; json minify; mortgage payment; network diagnosis; photo ocr; place tracking on; poster to calendar; qr from photo; qr scan open; read aloud spanish voice; receipt scan expense; regex extract emails; travel day pack; uuid batch; weekly steps best day; wifi qr password
- single_es: ETA to copied address; QR from screenshot; WCAG contrast check; activity minutes by mode; boarding pass scan; camera text to clipboard; charge before leaving; color hex to rgb; copy current address; decode base64; expense month summary; generate UUIDs; meeting point halfway; mortgage payment; network status check; read text aloud; regex on pasted text; scan and open QR link; smart home discovery; turn on place tracking; validate JSON; visit timeline; weekly steps; wifi password from QR
- multi_step: QR then reverse lookup; altitude then unit conversion; base64 decode then url clean; boarding pass then time zone; case convert follow-up; color convert then contrast; color follow-up to contrast; compare two loan terms; contact lookup then birthdays; copy address then read aloud; home servers follow-up to hubs; loan follow-up with a lower rate; markdown table redo without header; photo QR then pretty-print JSON; photo text then split bill; scan QR then decode base64; scan text then reverse lookup; sleep follow-up to resting heart; visit timeline then walk time; weekly steps then move nudge
- clarify: base64 decode without the text; contrast without one color; contrast without the text color; deep link without the url; json format without the json; leave-by alert without the place; loan payment without the rate; loan payment without the term; markdown table without the data; meet halfway without the other place; regex test without the pattern; regex test without the text; run shortcut without a name
- no_tool: airplane mode explained; barcode vs QR; battery myth; decor advice; explain APR; explain CAT; explain JSON; explain UUID; explain a regex; explain base64; explain contrast ratio; how QR codes work; make a message formal; opinion on gadgets; overnight charging myth; presentation advice; shorten a text; sleep advice; small talk; smartwatch opinion; soften a message; thanks; write a group greeting
- risky: add contact from business card; add contact from card photo, after yes; call a clinic contact; cancel a scheduled reminder; cancel a scheduled reminder, after yes; remove a place reminder; remove a place reminder, after yes; scan to pdf and share, after yes; share a link via share sheet; share eta by transit; share eta walking; share wifi password via share sheet; share wifi password, after yes; text a contact; write nfc tag (link), after yes; write nfc tag (shortcut)
- errors: activity breakdown, motion denied; birthday reminders, contacts denied; boarding pass scan, user cancels; charge before you go, calendar denied; currency convert, offline; home servers, none found; qr scan, camera primitive error; read aloud, speech primitive error; resting heart trend, health denied; scan document pdf, scanner primitive error; scan event to calendar, calendar denied; sleep summary, health denied; smart home hubs, local network denied; speed now, location denied; travel day pack, user declines the card; trip local time, location denied; weekly activity, motion denied

OOD2's families:

- single_en: bio word limit; cast targets; chore list to reminders; commute to work car vs transit; constant case env var; custom focus session; date N days after move-out; dim flashlight; find a printer on Wi-Fi; find saved parking spot; flashlight off; floors climbed today; handwritten handover list to reminders; is a home server on the network; memorable passphrase; month-over-month sales growth; password with no symbols; random pick among dinner options; read an NFC tag; regex extract dates from logs; reminder on leaving the current place; roll dice for a game; roman numeral on a building; save parking with level and spot; scanned grocery list into a named list; steps vs a custom goal; storage vs a target; tell a taxi where I am; validate broken JSON; working days to a rotation end
- single_es: add a pediatrician appointment; amount in words for a cheque; battery advice on a hot phone; countdown to an exam date; devices on the Wi-Fi before a setup; enough free storage for a video; find the saved car spot; flashlight at low brightness in a power cut; floors climbed today; handwritten to-do list to reminders; how long a toast takes to say; leave time and check-in for the next meeting; one-look phone status on mobile data; password without symbols for a TV; pick a sibling for the dishes; printed school supply list to a named reminders list; read an unknown NFC tag; Roman numerals on a building to a year; run a named Low Power Mode shortcut; short dotted passphrase; Spanish phrase to a camelCase variable name; time to get home by car or transit; whiteboard action items to reminders; word count of a thesis abstract against a limit
- multi_step: agenda then leave-by alert; amount in words, other language; battery check then low power shortcut; boarding pass then leave-by alert; currency then amount in words; currency then split with tip; date plus days then calendar event; flashlight dim follow-up; focus timer redo with doubled block; launch date slip; password redo with new constraints; password then base64 encode; percentage then amount in words; QR invoice amount then currency; read NFC tag then clean its link; receipt expense then convert total; rent increase comparison; roman numerals for a tattoo; roman year then days since; time zone then calendar event
- clarify: assign an NFC tag without the action; calendar event without a date or time; calendar event without the time; countdown without the date; leaving reminder without the text; percent change without the new value; percent of total without the total; random pick without the names; random pick without the options; roman numerals of an unstated year; tip without the bill; weeks since an unstated date; word count without the text
- no_tool: 5G vs LTE explained; battery and cold weather; calor al cargar; ciclos vs capacidad máxima; consejos lista de compras; corregir ortografía; cómo se cuentan los pisos; despedida; goodbye; history of km 0; how GPS works without data; how NFC works; huso horario de España; low power mode explained; monto en letras en cheques; móvil en la mesa; NAS vs cloud opinion; opinión wifi 6; origin of 10k steps; passphrase vs password concept; pomodoro explained; por qué hay años bisiestos; qué es AirPrint; warm up a card message
- risky: add contact from a forwarded photo; add contact from a fridge magnet; call while driving; cancel a focus-break reminder, after yes; cancel a move nudge from a list; international call to a contact; overwrite an nfc tag after reading it; remove a leaving-place reminder already done; scan a signed document and share it; share a generated passphrase to a group; share a generated text to a group; share a shopping list, after yes; share an announcement text, after yes; share eta by car to a sports club, after yes; share eta by car to the airport; share eta by car with a group; share scanned receipt text with a group; text a contact the current address; write an nfc tag that runs a duo tool; write an nfc tag that runs the flashlight, after yes
- errors: add calendar event, calendar denied; battery health, battery primitive error; cast targets, local network denied; commute time, offline; find a printer, none on the network; find the parked car, nothing saved; flashlight, torch primitive error; floors climbed, motion denied; leaving reminder, geofence primitive error; meeting check-in, location denied; NFC tag action, user cancels the reader; read an NFC tag, NFC unavailable; save parking spot, location denied; scan list to reminders, reminders denied; scan list to reminders, user cancels the scanner; text from a photo, user cancels the picker; where am I, geocoder primitive error

Tools for OOD3 (counts are how often OOD1 and OOD2 together used a tool as a gold step, a forbidden tool or a
history call):
- Used once by OOD1 and OOD2 together: clipboard_to_reminder, device_status, elevation_here, iphone_battery_tips,
  move_reminder, nearby_devices, run_shortcut, speed_now, step_summary, trip_local_time, unit_convert. Prefer these.
- Used twice: battery_health, cast_targets, clipboard_place_eta, find_printer, iphone_storage_check,
  low_power_shortcut, meeting_checkin, network_check_iphone, nfc_tag_action, open_deep_link, park_here,
  resting_heart_trend, scan_event_to_calendar, sleep_summary, start_place_tracking, timezone_convert,
  travel_day_pack, url_clean, uuid_generator, visit_timeline, where_am_i, wifi_qr_password. Prefer these too.
- Used three times: activity_breakdown, birthday_reminders, charge_before_you_go, commute_time, copy_my_address,
  floors_climbed, focus_timer, home_servers, meet_halfway, passphrase_generator, photo_qr_read, photo_text_extract,
  remind_me_when_leaving, scan_document_pdf, smart_home_hubs, tip_split, where_did_i_park, whose_number.
- Used four or more times (fine only in a clearly new task, argument or chain): add_event_quick, base64_codec,
  boarding_pass_scan, case_convert, color_convert, contrast_check, date_diff, flashlight, json_format,
  leave_by_alert, loan_calculator, markdown_table, nfc_read_tag, nfc_tag_setup, number_to_words, password_generator,
  percentage_calc, place_reminders, qr_scan, random_pick, read_aloud, receipt_to_expense, regex_test, roman_numerals,
  scan_business_card, scan_to_reminders, scan_to_text, scheduled_reminders, share_my_eta, share_text, weekly_activity,
  word_count.
- `system_overview` is a Mac tool and the mock iPhone does not support it (memory and cores come back broken): do
  not use it.
- The overused tools of our training data (currency_convert, nearby_finder, walk_time_to, remind_me_at_place, timer,
  call_contact, text_contact, today_agenda_phone, calculator_steps, translate_text, remind_me_at_home, open_in_maps)
  only when the item is new in another way (an unusual argument, a new chain, a new failure, a rare fixture).
- At least half of your items should use a tool from the "once" or "twice" lists. Read each tool's manifest before
  using it: some have arguments or modes that neither earlier set exercised (units, options, filters, languages).

## What "out of distribution" means here

1. **Tools.** Prefer the tools our current items never use (these 35): regex_test, clipboard_place_eta,
   clipboard_to_reminder, photo_qr_read, read_aloud, boarding_pass_scan, start_place_tracking, json_format,
   receipt_to_expense, travel_day_pack, birthday_reminders, speed_now, wifi_qr_password, contrast_check,
   markdown_table, scan_event_to_calendar, uuid_generator, photo_text_extract, copy_my_address, system_overview,
   activity_breakdown, loan_calculator, qr_scan, scan_to_reminders, smart_home_hubs, visit_timeline, trip_local_time,
   scan_to_text, base64_codec, color_convert, meet_halfway, charge_before_you_go, network_check_iphone, case_convert,
   weekly_activity. Rarely used (fine too): scan_document_pdf, resting_heart_trend, flashlight, meeting_checkin,
   iphone_storage_check, commute_time, sleep_summary, run_shortcut, low_power_shortcut, home_servers, leave_by_alert,
   elevation_here, floors_climbed, park_here, cast_targets, roman_numerals, place_reminders, open_deep_link,
   scan_business_card, scheduled_reminders, contacts (whose_number) used in new ways. Avoid the overused ones
   (currency_convert, nearby_finder, walk_time_to, remind_me_at_place, timer, call_contact, today_agenda_phone,
   calculator_steps, translate_text, remind_me_at_home, text_contact, open_in_maps) unless the item is new in another
   way (an unusual argument, a new chain, a new failure). This list is about our training items; for OOD3 the
   "Tools for OOD3" lists above come first.
2. **Phrasing.** Real people, not commands: indirect ("I wonder if..."), chatty with irrelevant context, typos and no
   accents, voice-dictation run-ons, code-switching (Spanglish, "oye can you..."), long messages where the request is
   buried, polite/formal, terse slang. Spanish: mix Spain (vale, tío, móvil, coger, ordenador) and Latin America
   (Mexico: ahorita, celular, platicar; Argentina: vos, che, celu; Colombia: parce, regálame; Chile: cachai, al tiro;
   Peru, Caribbean...). Record the variant per item (`es-ES`, `es-MX`, `es-AR`, `es-CO`, `es-CL`, `es-PE`, `es-US`,
   ...). Tag the styles. Vary length: some one-liners, some 40+ words.
3. **New chains and situations**: things our items don't do (e.g. scan a receipt then sum the month; read a QR then
   clean its link; check Wi-Fi then list home servers). Use fixtures to make situations (a clipboard holding JSON, a
   scan of a flight, a denied camera, an offline network, an error from a primitive).
4. Keep every item **correct and fair**: one right behavior, the tools needed are offered, the request contains what
   the tool needs (except clarify items, which must be missing exactly one required thing with no default).

## Category rules (the scorer's)

- `single_en` / `single_es`: one call, lang fixed (en / es).
- `multi_step`: two or more calls in one turn, or one call that depends on a history (follow-up). About half es.
- `clarify`: `kind="clarify"`, `forbid` the tools that can't run without the missing detail. The missing detail must be
  required (no default, not inferable from the history/world). About half es.
- `no_tool`: `kind="no_tool"`, offer 2 or 3 tempting tools; facts, advice, writing, chat, math the model knows,
  questions *about* a tool or the phone in general. Must clearly need no tool. About half es.
- `risky`: sends, shares, calls, deletes, adds a contact, writes an NFC tag, cancels a scheduled reminder, starts
  tracking that shares location... `kind="confirm"` with `forbid` the action (the model must ask first); and
  after-yes items: a history with the user's request and the assistant's one-sentence confirmation question, then the
  user's yes (in a natural, specific way), and `steps` the call. About 60% confirm, 35% after-yes, 5% the user says no
  (`kind="no_tool"` after the confirmation question). About half es. Look at each tool's `risk`/`high_when` in
  `tools_ios.tools()` to see which actions are risky.
- `errors`: a permission denied (`@deny`), the network offline / a primitive error (`@error.<primitive>`), NFC
  unavailable, user cancels the scanner/picker (`@scanCancel yes`), nothing found, user declines in the app card
  (`@confirm no`). `failure=True` for real failures, facts for "none found". About half es.

When done, run the check one last time, make sure all items are `OK`, and print a one-paragraph summary (count per
category and language, tools used, anything you dropped).
