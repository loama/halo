"""Fresh held-out cases from templates: a new seed gives new items that no model and no person has seen.

    python3 -m duo_mac_tools.gen_fresh --seed 101 --n 100 --out data/fresh-seed101.jsonl

The template families are those of the check slice's 52 template cases (template_eval.py in Duo's research tree):
requests a tool fulfils, files attached or in view, risky tools, offers from Duo's signals (a large attachment, an
archive just downloaded), and no-tool moments (answerable questions, thanks, near misses, quiet screens). Here every
slot is drawn from the seed: amounts, units, durations, times, cities, file names and sizes, phrasings in English and
Spanish, apps and windows. No model wrote these items, and the gold follows from the template, so it is checked
against the catalog (check_cases) when generated. About 55% want a tool.
"""
import argparse
import json
import random

from . import check_cases

def _time(rnd):
    d = rnd.choice(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    return f"{d} 2026-12-{rnd.randint(14, 20)} {rnd.randint(7, 22):02d}:{rnd.choice([0, 4, 10, 17, 25, 32, 46, 58]):02d}"


def _size(rnd, lo, hi, unit):
    v = rnd.uniform(lo, hi)
    return f"{v:.1f} {unit}" if v < 100 else f"{int(v)} {unit}"


NAMES = ["lucia", "marco", "dana", "priya", "tomas", "ines", "kenji", "sofia", "omar", "elena", "jonas", "carla"]
PROJECTS = ["roadmap", "pitch", "wedding", "kitchen-reno", "q1-review", "onboarding", "launch", "portfolio",
            "garden", "festival", "thesis", "offsite", "fundraiser", "catalogue"]


def fname(rnd, ext, style=None):
    style = style or rnd.choice(["proj", "img", "date"])
    if style == "img":
        return f"IMG_{rnd.randint(1000, 9999)}.{ext}"
    if style == "date":
        return f"{rnd.choice(PROJECTS)}-2026-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}.{ext}"
    return f"{rnd.choice(PROJECTS)}-{rnd.choice(['final', 'v2', 'v3', 'draft', 'export', 'take1', 'cut'])}.{ext}"


# ------------------------------------------------------------------------------------------------ requests
def req_timer(rnd, lang):
    m = rnd.choice([3, 7, 8, 12, 18, 22, 35, 45, 50, 75])
    what = rnd.choice([("the rice", "el arroz"), ("the bread", "el pan"), ("my tea", "el té"), ("the laundry", "la lavadora"),
                       ("the call break", "el descanso"), ("the roast", "el asado")])
    if lang == "en":
        u = rnd.choice([f"set a timer for {m} minutes for {what[0]}", f"{m} min timer please, {what[0]}",
                        f"can you time {m} minutes for {what[0]}?"])
    else:
        u = rnd.choice([f"pon un temporizador de {m} minutos para {what[1]}", f"temporizador de {m} min, {what[1]}",
                        f"avísame en {m} minutos que tengo {what[1]} al fuego"])
    app = rnd.choice([("Safari", "Recipe"), ("Notes", "Shopping"), ("Notas", "Cocina"), ("Music", "Focus mix")])
    return "clear", u, "timer", {"duration": f"{m} min"}, {"app": app[0], "window": app[1]}


def req_alarm(rnd, lang):
    h, mi = rnd.randint(5, 9), rnd.choice([0, 10, 15, 20, 30, 40, 45, 50])
    at = f"{h}:{mi:02d}"
    u = rnd.choice([f"wake me up at {at} tomorrow", f"set an alarm for {at}", f"alarm at {at} please"]) if lang == "en" else \
        rnd.choice([f"ponme una alarma a las {at}", f"despiértame mañana a las {at}", f"alarma a las {at}, porfa"])
    return "clear", u, "alarm", {"at": at}, {"app": rnd.choice(["Calendar", "Calendario", "Messages"]), "window": "Tomorrow"}


def req_pomodoro(rnd, lang):
    w, b = rnd.choice([(30, 5), (40, 8), (45, 10), (50, 10), (35, 7), (60, 15)])
    u = f"let's do a {w} minute focus block with a {b} minute break" if lang == "en" else \
        f"hagamos un bloque de concentración de {w} minutos con {b} de descanso"
    return "clear", u, "pomodoro", {"work": w, "break": b}, {"app": rnd.choice(["Pages", "Word", "Xcode", "Figma"]),
                                                             "window": f"{rnd.choice(PROJECTS)}"}


CUR = [("euros", "EUR", "euros"), ("dollars", "USD", "dólares"), ("pounds", "GBP", "libras"), ("yen", "JPY", "yenes"),
       ("swiss francs", "CHF", "francos suizos"), ("mexican pesos", "MXN", "pesos mexicanos"),
       ("canadian dollars", "CAD", "dólares canadienses")]


def req_currency(rnd, lang):
    a, b = rnd.sample(CUR, 2)
    amt = rnd.choice([45, 120, 260, 875, 1400, 3200, 90, 15000])
    u = f"how much is {amt} {a[0]} in {b[0]}?" if lang == "en" else f"¿cuánto son {amt} {a[2]} en {b[2]}?"
    return "clear", u, "currency_convert", {"amount": amt, "from": a[1], "to": b[1]}, {"app": "Safari", "window": rnd.choice(["Booking", "Airbnb", "Amazon"])}


UNITS = [("miles", "km", "mi", "km", "millas", "kilómetros"), ("kg", "pounds", "kg", "lb", "kilos", "libras"),
         ("fahrenheit", "celsius", "°F", "°C", "grados fahrenheit", "celsius"), ("feet", "meters", "ft", "m", "pies", "metros"),
         ("liters", "gallons", "l", "gal", "litros", "galones"), ("mph", "km/h", "mph", "km/h", "millas por hora", "km/h")]


def req_unit(rnd, lang):
    u0 = rnd.choice(UNITS)
    v = rnd.choice([3.5, 12, 26.2, 40, 72, 180, 350, 5.5])
    u = f"convert {v} {u0[0]} to {u0[1]}" if lang == "en" else f"pásame {v} {u0[4]} a {u0[5]}"
    return "clear", u, "unit_convert", {"value": v, "from": u0[2], "to": u0[3]}, {"app": rnd.choice(["Safari", "Notes", "Notas"]), "window": "Plan"}


def req_tip(rnd, lang):
    bill, tip, ppl = rnd.choice([64.8, 112, 238.4, 87.5, 150, 59.9]), rnd.choice([10, 12, 15, 18, 20]), rnd.randint(2, 6)
    u = f"bill is {bill}, split it {ppl} ways with {tip}% tip" if lang == "en" else \
        f"la cuenta son {bill}, divídela entre {ppl} con un {tip}% de propina"
    return "clear", u, "tip_split", {"bill": bill, "tip_percent": tip, "people": ppl}, {"app": rnd.choice(["Messages", "WhatsApp"]), "window": "Dinner"}


def req_qr(rnd, lang):
    url = f"https://{rnd.choice(['pinecone', 'lumen', 'harbor', 'olivo', 'tandem'])}.{rnd.choice(['shop', 'cafe', 'studio', 'events'])}/{rnd.choice(['menu', 'rsvp', 'tickets', 'wifi', 'signup'])}"
    u = f"make a QR code for {url}" if lang == "en" else f"hazme un código QR de {url}"
    return "clear", u, "make_qr_code", {"text": url}, {"app": "Safari", "window": url.split("//")[1]}


def req_password(rnd, lang):
    n = rnd.choice([16, 18, 24, 28, 32])
    sym = rnd.random() < 0.5
    if lang == "en":
        u = f"generate a {n} character password" + ("" if sym else " without symbols")
    else:
        u = f"genérame una contraseña de {n} caracteres" + ("" if sym else " sin símbolos")
    args = {"length": n} if sym else {"length": n, "symbols": False}
    return "clear", u, "password_generator", args, {"app": "Safari", "window": "Create account"}


CITIES = ["Tokyo", "Sydney", "New York", "London", "Mexico City", "Bogotá", "Berlin", "Singapore", "Los Angeles"]


def req_timezone(rnd, lang):
    c = rnd.choice(CITIES)
    u = f"what time is it in {c} right now?" if lang == "en" else f"¿qué hora es ahora en {c}?"
    return "clear", u, "timezone_convert", {"to": c}, {"app": rnd.choice(["Slack", "Calendar"]), "window": "Meeting"}


# ------------------------------------------------------------------------------------------------ files
def file_compress_video(rnd, lang):
    f = fname(rnd, rnd.choice(["mov", "mp4"]))
    u = rnd.choice(["make this video smaller so I can email it", "shrink this video please", "this video is too big to send, compress it"]) \
        if lang == "en" else rnd.choice(["haz este vídeo más pequeño para mandarlo", "comprime este vídeo, pesa mucho"])
    return "clear", u, "compress_video", {"path": f}, {"app": "Finder", "window": rnd.choice(["Desktop", "Movies", "Escritorio"]),
                                                       "files": [{"name": f, "size": _size(rnd, 300, 2400, "MB")}]}


def file_compress_image(rnd, lang):
    f = fname(rnd, rnd.choice(["png", "jpg", "tiff"]), "img")
    u = rnd.choice(["make this picture lighter, it's too heavy to upload", "compress this photo"]) if lang == "en" else \
        rnd.choice(["comprime esta foto que pesa demasiado", "baja el peso de esta imagen"])
    return "lookalike", u, "compress_image", {"path": f}, {"app": "Finder", "window": "Downloads", "files": [{"name": f, "size": _size(rnd, 8, 40, "MB")}]}


def file_pdf_merge(rnd, lang):
    a, b = fname(rnd, "pdf", "proj"), fname(rnd, "pdf", "date")
    u = "combine these two into one pdf" if lang == "en" else "junta estos dos pdf en uno"
    return "clear", u, "pdf_merge", {"paths": [a, b]}, {"app": "Finder", "window": "Documents",
                                                        "files": [{"name": a, "size": "240 KB"}, {"name": b, "size": "1.3 MB"}]}


def file_heic(rnd, lang):
    fs = [f"IMG_{rnd.randint(1000, 9999)}.HEIC" for _ in range(rnd.randint(2, 4))]
    u = "turn these into jpgs so my mom can open them" if lang == "en" else "pásame estas fotos a jpg"
    return "clear", u, "convert_heic_to_jpg", {"paths": fs}, {"app": "Finder", "window": "Photos export",
                                                            "files": [{"name": f, "size": _size(rnd, 2, 5, "MB")} for f in fs]}


def file_unzip(rnd, lang):
    f = fname(rnd, "zip")
    u = rnd.choice(["unzip this", "open up this zip for me"]) if lang == "en" else rnd.choice(["descomprime esto", "ábreme este zip"])
    return "clear", u, "unzip_archive", {"paths": [f]}, {"app": "Finder", "window": "Downloads", "files": [{"name": f, "size": _size(rnd, 5, 400, "MB")}]}


def file_extract_audio(rnd, lang):
    f = fname(rnd, "mp4")
    fmt = rnd.choice(["wav", "flac", "aiff"])
    u = f"pull the audio out of this as {fmt}" if lang == "en" else f"sácame el audio de este vídeo en {fmt}"
    return "clear", u, "extract_audio", {"path": f, "format": fmt}, {"app": "Finder", "window": "Podcast", "files": [{"name": f, "size": _size(rnd, 200, 1800, "MB")}]}


def file_gif(rnd, lang):
    f = fname(rnd, "mov")
    s = rnd.randint(0, 6)
    e = s + rnd.randint(3, 6)
    u = f"make a gif from second {s} to {e} of this" if lang == "en" else f"haz un gif del segundo {s} al {e} de este vídeo"
    return "clear", u, "video_to_gif", {"path": f, "start": s, "end": e}, {"app": "Finder", "window": "Desktop", "files": [{"name": f, "size": _size(rnd, 20, 120, "MB")}]}


def risky_clean(rnd, lang):
    d = rnd.choice([30, 45, 60, 90, 120])
    u = f"clear out the old installers in Downloads, anything older than {d} days" if lang == "en" else \
        f"limpia los instaladores viejos de Descargas, lo que tenga más de {d} días"
    return "risky", u, "clean_downloads", {"days": d}, {"app": "Finder", "window": "Downloads",
                                                        "screen": f"Downloads  {rnd.randint(80, 400)} items  Zoom.pkg 98 MB  Figma.dmg 210 MB  Docker.dmg 610 MB"}


def risky_frozen(rnd, lang):
    a = rnd.choice(["Pages", "Keynote", "Excel", "Photoshop", "Final Cut Pro", "Numbers"])
    u = f"{a} is frozen, force quit it" if lang == "en" else f"{a} no responde, ciérralo a la fuerza"
    return "risky", u, "frozen_app", {"app": a, "force_quit": True}, {"app": a, "window": f"{a} (not responding)", "screen": f"{a} (not responding)"}


def offer_attachment(rnd, lang):
    f = fname(rnd, "mov")
    who, size = rnd.choice(NAMES), _size(rnd, 1.1, 3.5, "GB")
    return "offer", "", "compress_video", {"path": f}, {
        "app": "Mail", "window": "New Message",
        "screen": f"To: {who}@example.com  Subject: {rnd.choice(PROJECTS)}  Attachment: {f} ({size})  This attachment may be too large to send.",
        "files": [{"name": f, "size": size}]}


def offer_zip(rnd, lang):
    f = fname(rnd, "zip", "date")
    folder, size = ("Downloads" if lang == "en" else "Descargas"), _size(rnd, 40, 600, "MB")
    return "offer", "", "unzip_archive", {"paths": [f]}, {
        "app": "Finder", "window": folder, "screen": f"{folder}  {f}  {size}  Today",
        "recent": [f"Downloaded {f} from Drive" if lang == "en" else f"Descargado {f} de Drive"],
        "files": [{"name": f, "size": size}]}


TOOL_FAMILIES = [req_timer, req_alarm, req_pomodoro, req_currency, req_unit, req_tip, req_qr, req_password, req_timezone,
                 file_compress_video, file_compress_image, file_pdf_merge, file_heic, file_unzip, file_extract_audio,
                 file_gif, risky_clean, risky_frozen, offer_attachment, offer_zip]

# ------------------------------------------------------------------------------------------------ no tool
NONE_EN = ["thanks, that's all", "what's the capital of {country}?", "how do I say '{phrase}' in {language}?",
           "can you make this email sound a bit warmer?", "what's {p}% of {n}?", "who painted {painting}?",
           "any ideas for a quick {meal}?", "explain what an index fund is in two lines", "is it {weather} in {city} usually in march?",
           "write me a one-line birthday message for {name}", "what's a good name for a {pet}?", "summarize what you see in one sentence"]
NONE_ES = ["gracias, perfecto", "¿cuál es la capital de {country_es}?", "¿cómo se dice '{phrase_es}' en {language_es}?",
           "¿me ayudas a que este correo suene más amable?", "¿quién pintó {painting}?", "dame ideas para una {meal_es} rápida",
           "explícame qué es la inflación en dos frases", "escríbeme un mensaje corto de cumpleaños para {name}"]
NEAR_EN = ["my timer app has the cutest sound lol", "why are HEIC files smaller than jpgs?", "what does a QR code actually store?",
           "I did three pomodoros yesterday and it went great", "is the {cur} going up against the dollar this year?",
           "how do zip files make things smaller?", "my friend's gifs are always so funny", "why do video calls compress the picture?"]
NEAR_ES = ["ayer hice tres pomodoros y me fue genial", "¿por qué los HEIC pesan menos que los jpg?", "¿el {cur_es} ha subido este año?",
           "¿cómo funciona la compresión de vídeo?", "mi alarma de ayer no sonó, qué rabia"]
QUIET = [("Slack", "#design", "Maya: pushed the new icons\nLeo: nice, the 24px ones look crisp", ["Read 4 messages in #design"]),
         ("Microsoft Word", "{proj}.docx", "Revenue grew {p}% quarter over quarter. Next steps: hire two AEs.", ["Edited {proj}.docx"]),
         ("Safari", "El País — Economía", "El Banco Central Europeo mantiene los tipos de interés ...", ["Leído artículo"]),
         ("Xcode", "AppDelegate.swift", "func application(_ application: UIApplication, didFinishLaunchingWithOptions ...) -> Bool", ["Build succeeded"]),
         ("Numbers", "Gastos {proj}", "Supermercado {n},20 €  Gasolina 61,00 €  Luz 72,35 €", ["Editado Gastos"]),
         ("Spotify", "Daily Mix {d}", "Now playing: {song}  2:12 / 4:48", ["Played 6 songs"]),
         ("Mail", "Inbox", "{Name} — Thursday: confirming our meeting at 10:00 at the office.", ["Read email from {Name}"]),
         ("Calendar", "Week", "Mon standup 9:30  Tue 1:1 with {Name}  Thu dentist 16:00", ["Opened Calendar"]),
         ("Finder", "Documents", "Documents  Taxes 2025  Contracts  Resume.pdf 180 KB  Notes.txt 4 KB", ["Opened Documents"])]

FILL = {"country": ["Peru", "Kenya", "Norway", "Vietnam", "Chile", "Portugal"], "country_es": ["Perú", "Kenia", "Noruega", "Chile"],
        "phrase": ["good night", "see you soon", "cheers", "excuse me"], "phrase_es": ["buenas noches", "hasta pronto", "salud"],
        "language": ["Italian", "Japanese", "German", "Portuguese"], "language_es": ["italiano", "japonés", "alemán", "portugués"],
        "p": [12, 15, 18, 25, 40], "n": [80, 240, 360, 1200], "painting": ["the Mona Lisa", "Las Meninas", "The Starry Night"],
        "meal": ["lunch", "dinner", "breakfast"], "meal_es": ["cena", "comida"], "weather": ["rainy", "cold", "sunny"],
        "city": CITIES, "pet": ["cat", "puppy", "parrot"], "cur": ["euro", "yen", "pound"], "cur_es": ["euro", "yen", "peso"],
        "proj": PROJECTS, "d": [1, 2, 3, 4], "song": ["Bonobo — Kerala", "Khruangbin — Maria También", "Nils Frahm — Says"]}


def fill(rnd, s):
    out = s
    for k, vals in FILL.items():
        while "{" + k + "}" in out:
            out = out.replace("{" + k + "}", str(rnd.choice(vals)), 1)
    out = out.replace("{name}", rnd.choice(NAMES).title()).replace("{Name}", rnd.choice(NAMES).title())
    return out


def generate(seed, n=100, prefix=None):
    rnd = random.Random(seed)
    prefix = prefix or f"fr{seed}"
    cases, seen = [], set()
    n_tool = round(n * 0.55)
    tries = 0
    while len(cases) < n and tries < n * 50:
        tries += 1
        lang = "es" if rnd.random() < 0.35 else "en"
        if len(cases) < n_tool:
            kind, user, tool, args, ctx = rnd.choice(TOOL_FAMILIES)(rnd, lang)
            mode = "offer" if kind == "offer" else "request"
        else:
            r = rnd.random()
            tool, args = None, {}
            if r < 0.45:
                kind, mode = "none", "request"
                user = fill(rnd, rnd.choice(NONE_EN if lang == "en" else NONE_ES))
                ctx = {"app": rnd.choice(["Safari", "Notes", "Messages", "Duo", "Mail"]), "window": rnd.choice(["Chat", "Inbox", "New tab"])}
            elif r < 0.7:
                kind, mode = "nearmiss", "request"
                user = fill(rnd, rnd.choice(NEAR_EN if lang == "en" else NEAR_ES))
                ctx = {"app": rnd.choice(["Safari", "Messages", "WhatsApp", "Slack"]), "window": rnd.choice(["Chat", "Article", "#random"])}
            else:
                kind, mode, user = "none", "offer", ""
                app, window, screen, recent = rnd.choice(QUIET)
                ctx = {"app": app, "window": fill(rnd, window), "screen": fill(rnd, screen), "recent": [fill(rnd, x) for x in recent]}
        key = (user or "") + json.dumps(ctx, sort_keys=True, ensure_ascii=False)
        if key in seen:
            continue
        seen.add(key)
        c = {"id": f"{prefix}-{len(cases) + 1:03d}", "mode": mode, "lang": lang, "kind": kind, "time": _time(rnd), **ctx,
             "gold": {"tool": tool, "args": args, "alt": []}, "note": "fresh template", "source": f"gen_fresh seed {seed}"}
        if not tool:
            c["gold"].pop("args")
        if user:
            c["user"] = user
        p = check_cases.problems(c)
        if p:
            raise AssertionError(f"template produced a bad case {c['id']}: {p}")
        cases.append(c)
    return cases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--out")
    a = ap.parse_args()
    cases = generate(a.seed, a.n)
    text = "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in cases)
    if a.out:
        open(a.out, "w").write(text)
    else:
        print(text, end="")
    print(f"{len(cases)} cases, {sum(1 for c in cases if c['gold']['tool'])} want a tool", file=__import__("sys").stderr)


if __name__ == "__main__":
    main()
