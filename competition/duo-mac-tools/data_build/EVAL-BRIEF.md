# Brief: held-out cases for Duo's tool-decision eval

Duo is a Mac assistant. It has 333 small built-in tools (`research/local-tools/data/catalog-digest.txt`: one line per tool
with its id, `[risky]` mark, summary and inputs). A small local model sees a moment on the user's Mac and decides
whether one tool would clearly help **right now**, which one, and with what inputs, or that no tool is needed.

- **request** mode: the user is talking to Duo ("User:" has their words). A tool is right only when running it does
  what they asked. If Duo can simply answer in words (facts, advice, small talk, quick math, writing help,
  explanations), the right answer is **no tool**.
- **offer** mode: nobody asked; Duo watches the screen and recent activity. A tool is right only when the screen or
  activity shows a concrete task the tool would finish for them now. Most moments need no tool. An unwanted offer is
  worse than a missed one, so gold is "no tool" unless the need is obvious.
- `[risky]` tools trash files or quit apps; they are fine to choose when clearly wanted.

You write **held-out test cases**. They are never used for training. Make them realistic and varied: real-looking
app names, window titles, accessibility-style screen text (menus, sidebars, partial sentences, numbers), file names
with sizes, short recent-activity lines, natural user wording (typos, casual, terse, polite, voice-dictated). All
people, companies and numbers are fictional. Spanish cases are written in natural Spanish (Spain or Latin America),
including the screen text where the app would be in Spanish.

## Case format: one JSON object per line

```json
{"id": "ev-w1-001", "mode": "request", "lang": "en", "kind": "clear",
 "time": "Tue 2026-12-08 10:14",
 "app": "Finder", "window": "Downloads",
 "screen": "Downloads  Today  IMG_2041.HEIC 4.1 MB  IMG_2042.HEIC 3.9 MB ...",
 "recent": ["Imported 14 photos from iPhone", "Opened Mail draft to Laura"],
 "files": [{"name": "IMG_2041.HEIC", "size": "4.1 MB"}, {"name": "IMG_2042.HEIC", "size": "3.9 MB"}],
 "user": "can you turn these into jpgs so laura can open them",
 "gold": {"tool": "convert_heic_to_jpg", "args": {"paths": ["IMG_2041.HEIC", "IMG_2042.HEIC"]}, "alt": []},
 "note": "explicit conversion of attached HEICs"}
```

- `id`: your prefix plus a number. `mode`, `lang` (`en`/`es`), `kind`:
  - `clear`: a tool is clearly needed (request or offer);
  - `offer`: an offer-mode case where a tool is clearly worth offering;
  - `none`: no tool (chit-chat, answerable questions, ordinary screens);
  - `nearmiss`: words or screen that resemble a tool's topic, but no tool is wanted ("I did a pomodoro yesterday,
    it was great", a blog post about compression, asking how HEIC works);
  - `lookalike`: a tool is wanted, and similar tools exist where only one fits (compress_image vs compress_video
    vs pdf_compress; timer vs alarm vs pomodoro; unit_convert vs currency_convert vs cooking_convert);
  - `risky`: the right tool is a `[risky]` one, or a tempting risky tool must NOT be chosen.
- Optional context fields: `time`, `app`, `window`, `screen` (up to ~800 characters), `recent` (list of short
  strings), `files` (list of {name, size}), `user` (empty or absent in offer mode).
- `gold.tool`: a tool id from the catalog, or `null`.
- `gold.args`: only inputs from that tool's list, with the values a careful assistant would fill **from the
  context** (numbers as numbers, booleans as booleans, `files` as a list of names). Include every required input;
  include optional ones only when the moment states them (25 minutes, to EUR). These values are checked.
- `gold.alt`: other tool ids that would be just as right (often empty). Use sparingly.
- `note`: one short line on why.

## Rules

- Check every tool id and input name against `catalog-digest.txt`. Input types: `number` and `integer` as JSON
  numbers, `boolean` as true/false, `files` as a list of strings, `file`/`folder`/`string` as strings.
- If a tool needs a required input the moment doesn't give (a file that isn't there), the gold is `null`.
- Don't make the tool's id or name appear verbatim in the user's words more than occasionally; people say what they
  want ("make this smaller"), not the tool's name.
- Vary apps, times of day, topics and length. No two cases alike.
- Validate before you finish: `python3 check_cases.py <your file>` from `research/local-tools/` must print 0 problems.
