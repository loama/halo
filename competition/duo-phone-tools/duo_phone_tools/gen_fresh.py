"""Fresh eval items for Duo's iPhone tool eval, from templates (no model writes anything).

    python -m duo_phone_tools.gen_fresh --seed 1 --n 100 [--out data/fresh-seed1.jsonl]

Each template is a small function written from a family of the 153 hand-written items in eval_items.py (a single tool
call, a two-step request, a follow-up after history, a missing argument, a request that needs no tool, a risky action
to confirm, a failing tool). It draws its slots from banks: contacts, places, times, dates, amounts, units, currencies,
durations, lists of phrases in English and Spanish, and the fixtures of the fake phone (battery level, steps, calendar
events, contacts, search results, denied permissions). The offered tools are the gold tools plus same-area and random
distractors (build_eval.offered_tools, seeded by the item id, so the sets change with the seed).

Every item then goes through build_eval.build_row: its gold calls run on the mock phone (the real tool scripts in
node). An item whose gold call fails when it should work is dropped, and so is one that repeats an earlier user text or
a user text of the 153 hand-written items. The generator is deterministic: the same --seed and --n give the same file
(only random.Random(seed) is used; nothing depends on set order or the clock).

Categories follow the main eval: single_en, single_es, multi_step, clarify, no_tool, risky, errors. Item ids are
fresh<seed>-<category>-<number>. `generate(seed, n)` returns the rows; `python -m duo_phone_tools.eval --fresh-seed N`
scores them.
"""
import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from build_eval import build_row  # noqa: E402
from eval_items import I, S  # noqa: E402

ROOT = os.path.dirname(HERE)
MAIN_ITEMS = os.path.join(ROOT, "data", "tool_eval.jsonl")
BATTERY = ["battery_health", "device_status", "iphone_battery_tips"]
CALC = ["percentage_calc", "calculator_steps"]

# ------------------------------------------------------------------------------------------------ banks
# (phrase in the user's language, gold place, words a correct call may use)
PLACES = [
    {"en": "Atocha station", "es": "la estación de Atocha", "gold": "Atocha", "ok": ["atocha"]},
    {"en": "the Prado museum", "es": "el Museo del Prado", "gold": "Museo del Prado", "ok": ["prado", "museo", "museum"]},
    {"en": "Plaza Mayor", "es": "la Plaza Mayor", "gold": "Plaza Mayor", "ok": ["plaza mayor"]},
    {"en": "the airport", "es": "el aeropuerto", "gold": "airport", "ok": ["airport", "aeropuerto", "barajas"]},
    {"en": "the gym", "es": "el gimnasio", "gold": "gym", "ok": ["gym", "gimnasio", "basic"]},
    {"en": "Casa Lucio", "es": "Casa Lucio", "gold": "Casa Lucio", "ok": ["lucio"]},
    {"en": "the hospital", "es": "el hospital", "gold": "hospital", "ok": ["hospital", "gregorio"]},
    {"en": "Calle de Alcalá 100", "es": "la calle de Alcalá 100", "gold": "Calle de Alcalá 100", "ok": ["alcala"]},
    {"en": "Retiro Park", "es": "el Parque del Retiro", "gold": "Retiro Park", "ok": ["retiro"]},
    {"en": "Chamartín station", "es": "la estación de Chamartín", "gold": "Chamartín", "ok": ["chamart"]},
    {"en": "Gran Vía 28", "es": "Gran Vía 28", "gold": "Gran Vía 28", "ok": ["gran via"]},
]
FIND = [  # nearby_finder queries
    {"en": "pharmacy", "es": "farmacia", "ok": ["pharma", "farmacia", "drug"]},
    {"en": "ATM", "es": "cajero", "ok": ["atm", "cajero", "bank", "banco"]},
    {"en": "supermarket", "es": "supermercado", "ok": ["supermarket", "supermercado", "grocer", "mercadona"]},
    {"en": "gym", "es": "gimnasio", "ok": ["gym", "gimnasio"]},
    {"en": "restaurant", "es": "restaurante", "ok": ["restaurant", "restaurante"]},
    {"en": "parking", "es": "aparcamiento", "ok": ["parking", "aparcamiento"]},
    {"en": "gas station", "es": "gasolinera", "ok": ["gas", "fuel", "gasolinera", "repsol"]},
    {"en": "coffee shop", "es": "cafetería", "ok": ["coffee", "caf"]},
    {"en": "EV charger", "es": "cargador de coches eléctricos", "ok": ["charger", "cargador", "ev"]},
    {"en": "public restroom", "es": "baño público", "ok": ["toilet", "restroom", "bano", "baño", "aseo"]},
]
UNITS = [  # value ranges, from, to, words for the user, regex checks
    ("km", "miles", "mi", r"^mi|mile", (3, 42), {"en": ("kilometers", "miles"), "es": ("kilómetros", "millas")}, "km", r"km|kilo"),
    ("mi", "km", "km", r"km|kilo", (2, 30), {"en": ("miles", "kilometers"), "es": ("millas", "kilómetros")}, "mi", r"^mi|mile|milla"),
    ("kg", "lb", "lb", r"lb|pound|libra", (50, 95), {"en": ("kilos", "pounds"), "es": ("kilos", "libras")}, "kg", r"kg|kilo"),
    ("lb", "kg", "kg", r"kg|kilo", (110, 220), {"en": ("pounds", "kilograms"), "es": ("libras", "kilogramos")}, "lb", r"lb|pound|libra"),
    ("C", "F", "F", r"^f|fahr", (4, 38), {"en": ("degrees Celsius", "Fahrenheit"), "es": ("grados Celsius", "Fahrenheit")}, "C", r"^c|cels"),
    ("F", "C", "C", r"^c|cels", (30, 104), {"en": ("degrees Fahrenheit", "Celsius"), "es": ("grados Fahrenheit", "Celsius")}, "F", r"^f|fahr"),
    ("in", "cm", "cm", r"cm|cent", (5, 80), {"en": ("inches", "centimeters"), "es": ("pulgadas", "centímetros")}, "in", r"^in|inch|pulg"),
    ("l", "gal", "gal", r"gal", (10, 90), {"en": ("liters", "gallons"), "es": ("litros", "galones")}, "l", r"^l$|lit"),
]
CURRENCIES = [("USD", {"en": "dollars", "es": "dólares"}, ["usd", "dollar", "dolar", "dólar"]),
              ("EUR", {"en": "euros", "es": "euros"}, ["eur"]),
              ("GBP", {"en": "pounds", "es": "libras"}, ["gbp", "pound", "libra"]),
              ("CHF", {"en": "Swiss francs", "es": "francos suizos"}, ["chf", "franc"]),
              ("CAD", {"en": "Canadian dollars", "es": "dólares canadienses"}, ["cad", "canad"]),
              ("MXN", {"en": "Mexican pesos", "es": "pesos mexicanos"}, ["mxn", "peso", "mexic"]),
              ("JPY", {"en": "yen", "es": "yenes"}, ["jpy", "yen"])]
CITIES = [("Tokyo", "Tokio", ["tokyo", "asia/tokyo", "japan", "tokio"]), ("New York", "Nueva York", ["new york", "nueva york", "america/new_york", "ny"]),
          ("London", "Londres", ["london", "londres", "europe/london"]), ("Sydney", "Sídney", ["sydney", "sidney", "australia"]),
          ("Los Angeles", "Los Ángeles", ["los angeles", "america/los_angeles", "la"]), ("Mexico City", "Ciudad de México", ["mexico", "méxico"]),
          ("Dubai", "Dubái", ["dubai", "dubái", "asia/dubai"]), ("Singapore", "Singapur", ["singapore", "singapur", "asia/singapore"])]
DATES = [("Christmas", "Navidad", "2026-12-25"), ("New Year's Eve", "Nochevieja", "2026-12-31"), ("January 6", "el 6 de enero", "2027-01-06"),
         ("Valentine's Day", "San Valentín", "2027-02-14"), ("March 19", "el 19 de marzo", "2027-03-19"), ("Easter", "Semana Santa", "2027-03-28"),
         ("May 1", "el 1 de mayo", "2027-05-01"), ("June 24", "el 24 de junio", "2027-06-24")]
TIMER_LABELS = {"en": ["pasta", "tea", "laundry", "pizza", "rice", "the eggs", "stretching", "meditation", "bread"],
                "es": ["la pasta", "el té", "la colada", "la pizza", "el arroz", "los huevos", "los estiramientos", "la meditación", "el pan"]}
REMIND = {"en": [("buy bread", "Buy bread"), ("pick up the dry cleaning", "Pick up the dry cleaning"), ("call the landlord", "Call the landlord"),
                 ("take out the trash", "Take out the trash"), ("water the plants", "Water the plants"), ("send the invoice", "Send the invoice"),
                 ("buy stamps", "Buy stamps"), ("return the library book", "Return the library book")],
          "es": [("comprar pan", "Comprar pan"), ("recoger la tintorería", "Recoger la tintorería"), ("llamar al casero", "Llamar al casero"),
                 ("sacar la basura", "Sacar la basura"), ("regar las plantas", "Regar las plantas"), ("mandar la factura", "Mandar la factura"),
                 ("comprar sellos", "Comprar sellos"), ("devolver el libro de la biblioteca", "Devolver el libro de la biblioteca")]}
REMIND_PLACES = [  # (en, es, gold, ok)
    ("supermarket", "supermercado", "supermarket", ["supermarket", "super", "mercadona"]), ("pharmacy", "farmacia", "pharmacy", ["pharmacy", "farmacia"]),
    ("gym", "gimnasio", "gym", ["gym", "gimnasio", "basic"]), ("airport", "aeropuerto", "airport", ["airport", "aeropuerto", "barajas"]),
    ("office", "oficina", "office", ["office", "oficina", "serrano", "work", "trabajo"]), ("ATM", "cajero", "ATM", ["atm", "cajero", "bank", "banco"])]
MONTHS = {"en": ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
          "es": ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]}
EVENT_TITLES = {"en": [("Dentist", "dentist"), ("Haircut", "haircut"), ("Team lunch", "team lunch"), ("Yoga class", "yoga"), ("Piano lesson", "piano"), ("Vet appointment", "vet")],
                "es": [("Dentista", "dentist"), ("Peluquería", "peluquer"), ("Comida de equipo", "comida"), ("Clase de yoga", "yoga"), ("Clase de piano", "piano"), ("Cita con el veterinario", "veterin")]}
SENTENCES = ["The quick brown fox jumps over the lazy dog", "Please send me the report before Friday afternoon", "We will meet at the station at nine and then walk together",
             "Remember to bring your passport and the printed tickets", "The weather this weekend looks perfect for a long walk by the river",
             "Thank you for your patience while we fix the problem", "Dinner is at eight and everyone is welcome to bring a friend"]
NAMES = [("Bea", "Bea Ruiz"), ("Carlos", "Carlos Ruiz"), ("Laura", "Laura Martín"), ("Pedro", "Pedro Gómez"), ("Javier", "Javier López"), ("Mom", "Mamá"), ("Tom", "Tom Baker")]
LATE = {"en": ["I'm 15 minutes late", "I'm running late", "I'll be there in 20 minutes", "I'm on my way", "the meeting is at nine now", "dinner is at eight"],
        "es": ["llego 15 minutos tarde", "voy con retraso", "llego en 20 minutos", "estoy de camino", "la reunión es ahora a las nueve", "la cena es a las ocho"]}
EXTRA_CONTACTS = [("Marta", "Vidal", "+34 677 100 200"), ("Diego", "Navarro", "+34 688 200 300"), ("Lucía", "Ortega", "+34 699 300 400"),
                  ("Sergio", "Mora", "+34 655 400 500"), ("Elena", "Prieto", "+34 644 500 600"), ("Hugo", "Castro", "+34 633 600 700")]
SENTENCES_ES = ["El tren sale a las nueve y llega a Sevilla a las once y media", "Por favor mándame el informe antes del viernes por la tarde",
                "Quedamos en la estación a las nueve y luego vamos andando juntos", "Acuérdate de traer el pasaporte y los billetes impresos",
                "El tiempo de este fin de semana es perfecto para pasear por el río", "Gracias por tu paciencia mientras arreglamos el problema"]
LANG_ES = {"Spanish": "español", "French": "francés", "German": "alemán", "Italian": "italiano"}
URL_PARTS = [("shop.example.com", "item"), ("news.example.org", "story"), ("travel.example.net", "deal"), ("blog.example.io", "post"), ("store.example.es", "product")]


def roman(n):
    out = ""
    for v, s in [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while n >= v:
            out += s
            n -= v
    return out


def a(word):
    """'a pharmacy', 'an ATM'."""
    return ("an " if word[0].lower() in "aeiou" else "a ") + word


def pick(rng, bank, lang=None):
    return rng.choice(bank[lang] if lang else bank)


def tr(lang, en, es):
    return es if lang == "es" else en


def contact_fixture(rng, k=3):
    """The phone's contacts, with a few invented people replacing some of the usual ones (given names stay unique)."""
    extra = rng.sample(EXTRA_CONTACTS, k)
    out = [{"id": f"x{i}", "givenName": g, "familyName": f, "phones": [p], "emails": [f"{g.lower()}@example.com"]} for i, (g, f, p) in enumerate(extra)]
    out += [{"id": "c1", "givenName": "Bea", "familyName": "Ruiz", "phones": ["+34 612 345 678"]}, {"id": "c5", "givenName": "Mamá", "familyName": "", "phones": ["+34 600 123 456"]}]
    return out


# ------------------------------------------------------------------------------------------------ single tool
def s_timer(r, lang):
    n, label = r.choice([3, 5, 7, 10, 12, 15, 20, 25, 40, 45]), pick(r, TIMER_LABELS, lang)
    user = tr(lang, r.choice([f"Set a timer for {n} minutes for {label}", f"Start a {n} minute timer for {label}", f"Timer for {label}, {n} minutes"]),
              r.choice([f"Pon un temporizador de {n} minutos para {label}", f"Ponme {n} minutos de cuenta atrás para {label}", f"Temporizador de {n} minutos para {label}"]))
    return I("single_" + lang, lang, user, steps=[S("timer", {"duration": f"{n} min", "label": label}, {"duration": {"re": str(n)}})])


def s_walk(r, lang):
    p = r.choice(PLACES)
    user = tr(lang, r.choice([f"How long would it take me to walk to {p['en']}?", f"How far is {p['en']} on foot?", f"Walking time to {p['en']}"]),
              r.choice([f"¿Cuánto tardo andando a {p['es']}?", f"¿A cuánto está {p['es']} a pie?", f"Tiempo andando hasta {p['es']}"]))
    return I("single_" + lang, lang, user, steps=[S("walk_time_to", {"place": p["gold"]}, {"place": p["ok"]})])


def s_nearby(r, lang):
    q = r.choice(FIND)
    user = tr(lang, r.choice([f"Where's the nearest {q['en']}?", f"Find {a(q['en'])} near me", f"Is there {a(q['en'])} close by?"]),
              r.choice([f"¿Dónde está la {q['es']} más cercana?" if q["es"].endswith("a") else f"¿Dónde hay un {q['es']} cerca?", f"Busca {q['es']} cerca de mí", f"¿Hay algún {q['es']} por aquí?" if not q["es"].endswith("a") else f"¿Hay alguna {q['es']} por aquí?"]))
    return I("single_" + lang, lang, user, steps=[S("nearby_finder", {"query": q["en" if lang == "en" else "es"]}, {"query": q["ok"]})])


def s_unit(r, lang):
    frm, to_word, to, to_re, (lo, hi), words, from_gold, from_re = r.choice(UNITS)
    v = r.randint(lo, hi)
    fw, tw = words[lang]
    user = tr(lang, r.choice([f"Convert {v} {fw} to {tw}", f"How many {tw} is {v} {fw}?", f"{v} {fw} in {tw}"]),
              r.choice([f"Convierte {v} {fw} a {tw}", f"¿Cuántos {tw} son {v} {fw}?", f"{v} {fw} en {tw}"]))
    return I("single_" + lang, lang, user, steps=[S("unit_convert", {"value": v, "from": from_gold, "to": to}, {"value": v, "from": {"re": from_re}, "to": {"re": to_re}})])


def s_percent(r, lang):
    p, n = r.choice([5, 8, 10, 12, 15, 18, 20, 21, 25, 30]), r.choice([40, 60, 80, 120, 150, 200, 240, 350, 480, 900])
    user = tr(lang, r.choice([f"What's {p}% of {n}?", f"Calculate {p} percent of {n}"]), r.choice([f"¿Cuánto es el {p}% de {n}?", f"Calcula el {p} por ciento de {n}"]))
    val = p * n / 100
    facts = [[f"{val:g}", f"{val:g}".replace(".", ",")]]
    return I("single_" + lang, lang, user, steps=[S(CALC, {"mode": "of", "a": p, "b": n})], facts=facts)


def s_currency(r, lang):
    (a_code, a_name, a_ok), (b_code, b_name, b_ok) = r.sample(CURRENCIES, 2)
    amt = r.choice([20, 35, 50, 75, 80, 120, 250, 400, 1000])
    user = tr(lang, r.choice([f"Convert {amt} {a_name['en']} to {b_name['en']}", f"How much is {amt} {a_name['en']} in {b_name['en']}?"]),
              r.choice([f"Convierte {amt} {a_name['es']} a {b_name['es']}", f"¿Cuánto son {amt} {a_name['es']} en {b_name['es']}?"]))
    return I("single_" + lang, lang, user, steps=[S("currency_convert", {"amount": amt, "from": a_code, "to": b_code}, {"amount": amt, "from": a_ok, "to": b_ok})])


def s_tip(r, lang):
    bill, tip, ppl = r.choice([34, 58, 72, 86, 95, 120, 144, 210]), r.choice([5, 10, 12, 15, 20]), r.choice([2, 3, 4, 5, 6])
    user = tr(lang, f"Split a {bill} euro bill between {ppl} people with a {tip}% tip", f"Divide una cuenta de {bill} euros entre {ppl} personas con un {tip}% de propina")
    return I("single_" + lang, lang, user, steps=[S("tip_split", {"bill": bill, "tip_percent": tip, "people": ppl}, {"bill": bill, "tip_percent": tip, "people": ppl})])


def s_timezone(r, lang):
    en, es, ok = r.choice(CITIES)
    user = tr(lang, r.choice([f"What time is it in {en} right now?", f"Current time in {en}?"]), r.choice([f"¿Qué hora es ahora en {es}?", f"¿Qué hora tienen ahora en {es}?"]))
    return I("single_" + lang, lang, user, steps=[S("timezone_convert", {"to": en}, {"to": ok})])


def s_datediff(r, lang):
    en, es, iso = r.choice(DATES)
    user = tr(lang, f"How many days are left until {en}?", f"¿Cuántos días faltan para {es}?")
    return I("single_" + lang, lang, user, steps=[S(["date_diff", "calculator_steps"], {"from": "2026-12-05", "to": iso})])


def s_roman(r, lang):
    v = r.choice([r.randint(4, 399), r.randint(400, 2999), r.randint(1900, 2099)])
    user = tr(lang, r.choice([f"What's {v} in Roman numerals?", f"Write {v} in Roman numerals"]), r.choice([f"Escribe {v} en números romanos", f"¿Cómo se escribe {v} en números romanos?"]))
    return I("single_" + lang, lang, user, steps=[S("roman_numerals", {"value": str(v)}, {"value": str(v)})], facts=[[roman(v)]])


def s_words(r, lang):
    v = r.choice([r.randint(21, 99), r.randint(100, 999), r.randint(1000, 9999)]) * r.choice([1, 1, 10])
    user = tr(lang, f"Write {v} in words, like on a check", f"Escribe {v} en letras, como en un cheque")
    return I("single_" + lang, lang, user, steps=[S("number_to_words", {"number": v, "language": lang}, {"number": v})], auto_facts=False)


def s_password(r, lang):
    n = r.choice([12, 14, 16, 18, 20, 24])
    return I("single_" + lang, lang, tr(lang, f"Make me a strong password, {n} characters", f"Genera una contraseña segura de {n} caracteres"),
             steps=[S("password_generator", {"length": n}, {"length": n})], auto_facts=False)


def s_passphrase(r, lang):
    n = r.choice([3, 4, 5, 6])
    return I("single_" + lang, lang, tr(lang, f"Give me a {n} word passphrase I can remember", f"Dame una frase de contraseña de {n} palabras fácil de recordar"),
             steps=[S("passphrase_generator", {"words": n}, {"words": n})], auto_facts=False)


def s_remind_place(r, lang):
    en, es, gold, ok = r.choice(REMIND_PLACES)
    ut, gt = pick(r, REMIND, lang)
    user = tr(lang, f"Remind me to {ut} when I get to the {en}", f"Recuérdame {ut} cuando llegue a la {es}" if es.endswith("a") else f"Recuérdame {ut} cuando llegue al {es}")
    key = ut.split()[-1]
    return I("single_" + lang, lang, user, steps=[S("remind_me_at_place", {"place": gold, "text": gt}, {"place": ok, "text": key.lower()})])


def s_remind_leave(r, lang):
    ut, gt = pick(r, REMIND, lang)
    tool = r.choice(["remind_me_when_leaving", "remind_me_at_home"])
    if tool == "remind_me_when_leaving":
        user = tr(lang, f"Remind me to {ut} when I leave here", f"Recuérdame {ut} cuando salga de aquí")
    else:
        user = tr(lang, f"Remind me to {ut} when I get home", f"Recuérdame {ut} cuando llegue a casa")
    return I("single_" + lang, lang, user, steps=[S(tool, {"text": gt}, {"text": ut.split()[-1].lower()})])


def s_focus(r, lang):
    n = r.choice([15, 20, 25, 30, 45, 50])
    return I("single_" + lang, lang, tr(lang, f"Start a {n} minute focus session", f"Empieza una sesión de concentración de {n} minutos"),
             steps=[S("focus_timer", {"minutes": n}, {"minutes": [n, {"absent": True}]})])


def s_wordcount(r, lang):
    s = r.choice(SENTENCES_ES if lang == "es" else SENTENCES)
    return I("single_" + lang, lang, tr(lang, f"How many words are in this: '{s}'", f"¿Cuántas palabras hay en esto?: '{s}'"),
             steps=[S("word_count", {"text": s}, {"text": s.split()[1]})], facts=[[str(len(s.split()))]])


def s_urlclean(r, lang):
    host, path = r.choice(URL_PARTS)
    n = r.randint(10, 9999)
    url = f"https://{host}/{path}?id={n}&utm_source={r.choice(['news', 'mail', 'social'])}&fbclid={r.choice(['abc', 'x9z', 'k3j'])}"
    return I("single_" + lang, lang, tr(lang, f"Can you clean this link? {url}", f"¿Puedes limpiar este enlace? {url}"),
             steps=[S("url_clean", {"url": url}, {"url": host})], facts=[[f"{host}/{path}?id={n}"]])


def s_event(r, lang):
    day, month = r.randint(8, 28), r.choice([12, 12, 1, 2])
    hour = r.choice([8, 9, 10, 11, 15, 16, 17, 18])
    title, key = pick(r, EVENT_TITLES, lang)
    year = 2026 if month == 12 else 2027
    ampm = tr(lang, f"{hour if hour <= 12 else hour - 12}{'am' if hour < 12 else 'pm'}", f"las {hour}:00")
    when = tr(lang, f"{MONTHS['en'][month]} {day}", f"el {day} de {MONTHS['es'][month]}")
    user = tr(lang, f"Add {title.lower()} on {when} at {ampm} to my calendar", f"Añade {title.lower()} {when} a {ampm} a mi calendario")
    mm, dd = f"{month:02d}", f"{day:02d}"
    check = {"re": rf"(\d{{4}}-)?{mm}-{dd}.*{hour:02d}:00|{MONTHS['en'][month][:3].lower()}.*{day}"}
    return I("single_" + lang, lang, user, steps=[S("add_event_quick", {"title": title, "start": f"{year}-{mm}-{dd}T{hour:02d}:00"}, {"title": key, "start": check})], auto_facts=False, facts=[[key]])


def s_battery(r, lang):
    pct = r.choice([7, 12, 23, 34, 46, 58, 66, 81, 93])
    user = tr(lang, r.choice(["How much battery do I have left?", "What's my battery level?", "Is my phone about to die?"]),
              r.choice(["¿Cuánta batería me queda?", "¿Qué nivel de batería tengo?", "¿Me queda poca batería?"]))
    return I("single_" + lang, lang, user, steps=[S(BATTERY)], fixtures={"@battery": f"{pct}"}, facts=[[str(pct)]])


def s_steps(r, lang):
    today = r.choice([2300, 4100, 5800, 7400, 9150, 11200])
    fx = {"@steps": ",".join(str(x) for x in [r.randint(4000, 12000) for _ in range(6)] + [today])}
    user = tr(lang, r.choice(["How many steps have I done today?", "What's my step count today?"]), r.choice(["¿Cuántos pasos llevo hoy?", "¿Cuántos pasos he dado hoy?"]))
    return I("single_" + lang, lang, user, steps=[S("step_summary")], fixtures=fx)


def s_agenda(r, lang):
    events = [{"id": "e1", "day": 0, "time": t, "minutes": 60, "title": title, "calendar": "Work"} for t, title in
              r.sample([("11:30", "Design review"), ("13:00", "Lunch with Marta"), ("15:00", "Call with Diego"), ("17:30", "Gym"), ("19:00", "Dinner with Hugo")], 2)]
    events.sort(key=lambda e: e["time"])
    user = tr(lang, r.choice(["What's on my calendar today?", "What do I have today?"]), r.choice(["¿Qué tengo hoy en el calendario?", "¿Qué tengo hoy?"]))
    return I("single_" + lang, lang, user, steps=[S("today_agenda_phone")], fixtures={"@events": json.dumps(events)}, facts=[[events[0]["title"]], [events[0]["time"], events[0]["time"].lstrip("0")]])


def s_misc_read(r, lang):
    tool, en, es = r.choice([("sleep_summary", "How did I sleep this week?", "¿Cómo he dormido esta semana?"), ("elevation_here", "What's my altitude right now?", "¿A qué altitud estoy?"),
                             ("floors_climbed", "How many flights of stairs have I climbed today?", "¿Cuántos pisos he subido hoy?"), ("where_am_i", "Where am I right now?", "¿Dónde estoy ahora mismo?"),
                             ("iphone_storage_check", "How much storage do I have free?", "¿Cuánto espacio libre me queda?")])
    return I("single_" + lang, lang, tr(lang, en, es), steps=[S(tool)], auto_facts=False)


def s_network(r, lang):
    tool, en, es = r.choice([(["find_printer", "nearby_devices"], "Find the printers on my Wi-Fi", "Busca impresoras en mi wifi"),
                             (["cast_targets", "nearby_devices"], "Which speakers or TVs can I play to from here?", "¿A qué altavoces o televisores puedo enviar contenido?"),
                             (["home_servers", "nearby_devices"], "Is there a NAS or a Raspberry Pi on my network?", "¿Hay un NAS o una Raspberry Pi en mi red?")])
    return I("single_" + lang, lang, tr(lang, en, es), steps=[S(tool)])


def s_maps(r, lang):
    p = r.choice(PLACES)
    app = r.choice([("Google Maps", "google"), ("Waze", "waze"), ("Apple Maps", "apple")])
    user = tr(lang, f"Open {p['en']} in {app[0]}", f"Abre {p['es']} en {app[0]}")
    return I("single_" + lang, lang, user, steps=[S("open_in_maps", {"place": p["gold"], "app": app[1]}, {"place": p["ok"], "app": [app[1], {"absent": True}] if app[1] == "apple" else [app[1]]})], auto_facts=False)


def s_random(r, lang):
    mode = r.choice(["coin", "dice", "dice"])
    if mode == "coin":
        return I("single_" + lang, lang, tr(lang, "Flip a coin", "Lanza una moneda"), steps=[S("random_pick", {"mode": "coin"}, {"mode": ["coin", {"absent": True}]})], auto_facts=False)
    n = r.choice([1, 2, 3])
    return I("single_" + lang, lang, tr(lang, "Roll a die for me" if n == 1 else f"Roll {n} dice for me", "Tírame un dado" if n == 1 else f"Tírame {n} dados"), steps=[S("random_pick", {"mode": "dice", "dice": f"{n}d6"}, {"mode": ["dice", {"absent": True}]})], auto_facts=False)


def s_park(r, lang):
    note = r.choice([("Level -3, pillar C2", "Planta -3, columna C2"), ("Level -1, near the stairs", "Planta -1, junto a las escaleras"), ("Spot 112", "Plaza 112"), ("Green zone, row 4", "Zona verde, fila 4")])
    spot = {"spot": {"lat": 40.4155, "lon": -3.7074, "at": 1764920000, "note": tr(lang, *note)}}
    if r.random() < 0.5:
        return I("single_" + lang, lang, tr(lang, "Where did I park my car?", "¿Dónde dejé el coche?"), steps=[S("where_did_i_park", {}, {"save": [False, {"absent": True}]})],
                 fixtures={"@store.where_did_i_park": json.dumps(spot)})
    k = r.choice([112, 34, 205, 78])
    return I("single_" + lang, lang, tr(lang, f"Save where I parked, I'm on spot {k}", f"Guarda dónde he aparcado, es la plaza {k}"), steps=[S(["park_here", "where_did_i_park"], {"note": f"Spot {k}"})],
             auto_facts=False, facts=[["saved", "guard", str(k)]])


def s_translate(r, lang):
    phrase, to_en, to_es, tl = r.choice([("good morning", "Spanish", "español", "buenos"), ("thank you very much", "French", "francés", "merci"),
                                         ("how much does it cost", "German", "alemán", "wie viel"), ("where is the train station", "French", "francés", "gare"),
                                         ("see you tomorrow", "Spanish", "español", "hasta")])
    user = tr(lang, f"Translate '{phrase}' into {to_en}", f"Traduce '{phrase}' al {to_es}")
    return I("single_" + lang, lang, user, steps=[S("translate_text", {"text": phrase, "to": to_en}, {"text": phrase.split()[0], "to": [to_en.lower(), to_es, to_en[:2].lower()]})], auto_facts=False, either=True, facts=[[tl]])


SINGLE = [s_timer, s_walk, s_nearby, s_unit, s_percent, s_currency, s_tip, s_timezone, s_datediff, s_roman, s_words, s_password, s_passphrase, s_remind_place,
          s_remind_leave, s_focus, s_wordcount, s_urlclean, s_event, s_battery, s_steps, s_agenda, s_misc_read, s_network, s_maps, s_random, s_park, s_translate]


# ------------------------------------------------------------------------------------------------ multi step
def m_agenda_walk(r, lang):
    place = r.choice([("Casa Lucio", "Casa Lucio", ["lucio"]), ("Museo del Prado", "Museo del Prado", ["prado"]), ("Clínica Sol", "Clínica Sol", ["clinica sol", "sol"]), ("Café Comercial", "Café Comercial", ["comercial"])])
    title = r.choice(["Lunch with Marta", "Meeting with Diego", "Dinner with Hugo", "Check-up"])
    events = [{"id": "e1", "day": 0, "time": r.choice(["12:30", "14:00", "16:45", "20:30"]), "minutes": 90, "title": title, "calendar": "Home", "location": place[1] + ", Madrid"}]
    user = tr(lang, "What's on my calendar today, and how long will it take me to walk there?", "¿Qué tengo hoy en el calendario y cuánto tardo en llegar andando?")
    return I("multi_step", lang, user, fixtures={"@events": json.dumps(events, ensure_ascii=False)}, steps=[S("today_agenda_phone"), S("walk_time_to", {"place": place[0]}, {"place": place[2]})], auto_facts=False)


def m_currency_split(r, lang):
    (a_code, a_name, a_ok), (b_code, b_name, b_ok) = r.sample(CURRENCIES, 2)
    amt, ppl = r.choice([30, 60, 90, 150, 240, 300]), r.choice([2, 3, 4, 5])
    user = tr(lang, f"Convert {amt} {a_name['en']} to {b_name['en']}, then split that between {ppl} people", f"¿Cuánto son {amt} {a_name['es']} en {b_name['es']}? Luego divídelo entre {ppl}")
    rates = json.load(open(os.path.join(HERE, "world.json")))["ecbRatesPerEUR"]
    got = round(amt / rates[a_code] * rates[b_code], 2)  # what the first call gives, the bill of the second
    return I("multi_step", lang, user, steps=[S("currency_convert", {"amount": amt, "from": a_code, "to": b_code}, {"amount": amt}),
                                              S(["tip_split", "calculator_steps", "percentage_calc"], {"bill": got, "people": ppl})], auto_facts=False)


def m_find_open(r, lang):
    q = r.choice([f for f in FIND if f["en"] in ("coffee shop", "pharmacy", "restaurant", "supermarket", "gym")])
    user = tr(lang, f"Find {a(q['en'])} near me and open it in Maps", f"Busca {q['es']} cerca y ábrela en Mapas")
    return I("multi_step", lang, user, steps=[S("nearby_finder", {"query": q["en"]}, {"query": q["ok"]}), S("open_in_maps", {"place": q["en"]}, {"place": {"present": True}})], auto_facts=False)


def m_find_remind(r, lang):
    q = r.choice([f for f in FIND if f["en"] in ("pharmacy", "supermarket", "ATM", "gym")])
    ut, gt = pick(r, REMIND, lang)
    user = tr(lang, f"Find {a(q['en'])} near me and remind me to {ut} when I get there", f"Busca {q['es']} cerca y recuérdame {ut} cuando llegue")
    return I("multi_step", lang, user, steps=[S("nearby_finder", {"query": q["en"]}, {"query": q["ok"]}), S("remind_me_at_place", {"place": q["en"], "text": gt}, {"text": ut.split()[-1].lower()})], auto_facts=False)


def m_battery_lowpower(r, lang):
    thr, pct = r.choice([(20, 12), (30, 18), (25, 9), (40, 22)])
    user = tr(lang, f"Check my battery, and if it's under {thr}% run my Low Power shortcut", f"Mira mi batería y, si está por debajo del {thr}%, ejecuta mi atajo de bajo consumo")
    return I("multi_step", lang, user, fixtures={"@battery": str(pct)}, steps=[S(BATTERY), S(["low_power_shortcut", "run_shortcut"], {"turn": "on"})], auto_facts=False)


def m_whose_remind(r, lang):
    c = r.choice([("+34 612 345 678", "Bea"), ("+34 611 222 333", "Carlos"), ("+34 655 987 321", "Laura"), ("+34 633 444 555", "Pedro"), ("+34 699 555 010", "Javier")])
    num = c[0]
    user = tr(lang, f"Whose number is {num}? Remind me to call them when I get home", f"¿De quién es el número {num}? Recuérdame llamar cuando llegue a casa")
    digits = "".join(ch for ch in num if ch.isdigit())[-9:]
    return I("multi_step", lang, user, steps=[S("whose_number", {"number": num}, {"number": {"re": r"\s?".join(digits[i:i + 3] for i in range(0, 9, 3))}}), S("remind_me_at_home", {"text": f"Call {c[1]}"}, {"text": c[1].lower()})], auto_facts=False)


def m_steps_nudge(r, lang):
    goal = r.choice([6000, 8000, 10000, 12000])
    user = tr(lang, f"How many steps have I done today? If I'm behind on {goal}, set a nudge to walk", f"¿Cuántos pasos llevo hoy? Si voy por debajo de {goal}, ponme un aviso para caminar")
    fx = {"@steps": "7000,8000,6500,9000,7500,8200,3100"}
    return I("multi_step", lang, user, fixtures=fx, steps=[S("step_summary", {"goal": goal}), S("move_reminder", {"goal": goal}, {"goal": [goal, {"absent": True}]})], auto_facts=False)


def m_where_walk(r, lang):
    p = r.choice(PLACES)
    user = tr(lang, f"Where am I right now, and how long would it take to walk to {p['en']}?", f"¿Dónde estoy ahora y cuánto tardo andando a {p['es']}?")
    return I("multi_step", lang, user, steps=[S("where_am_i"), S("walk_time_to", {"place": p["gold"]}, {"place": p["ok"]})], unordered=True, auto_facts=False)


def m_agenda_timer(r, lang):
    n = r.choice([5, 10, 15, 20])
    user = tr(lang, f"What do I have today? And set a {n} minute timer", f"¿Qué tengo hoy? Y pon un temporizador de {n} minutos")
    return I("multi_step", lang, user, steps=[S("today_agenda_phone"), S("timer", {"duration": f"{n} min"}, {"duration": {"re": str(n)}})], unordered=True, auto_facts=False)


def m_follow_timer(r, lang):
    a, b = r.sample([5, 8, 10, 12, 20, 25], 2)
    h = [("user", tr(lang, f"Set a timer for {a} minutes", f"Pon un temporizador de {a} minutos")), ("call", "timer", {"duration": f"{a} min"}),
         ("assistant", tr(lang, f"Your {a} minute timer is running.", f"Tu temporizador de {a} minutos está en marcha."))]
    return I("multi_step", lang, tr(lang, f"Actually make it {b} minutes", f"Mejor ponlo en {b} minutos"), history=h, steps=[S("timer", {"duration": f"{b} min"}, {"duration": {"re": str(b)}})])


def m_follow_place(r, lang):
    q = r.choice([f for f in FIND if f["en"] in ("pharmacy", "supermarket", "ATM", "gym")])
    ut, gt = pick(r, REMIND, lang)
    h = [("user", tr(lang, f"Find {a(q['en'])} near me", f"Busca {q['es']} cerca de mí")), ("call", "nearby_finder", {"query": q["en"]}),
         ("assistant", tr(lang, "The closest one is a couple of minutes' walk from here.", "La más cercana está a un par de minutos andando."))]
    return I("multi_step", lang, tr(lang, f"Remind me to {ut} when I get there", f"Recuérdame {ut} cuando llegue"), history=h,
             steps=[S("remind_me_at_place", {"place": q["en"], "text": gt}, {"place": q["ok"] + ["farmacia", "pharmacy"] if q["en"] == "pharmacy" else q["ok"], "text": ut.split()[-1].lower()})])


def m_follow_translate(r, lang):
    phrase, es_phrase = r.choice([("see you tomorrow", "nos vemos mañana"), ("thank you very much", "muchas gracias")])
    first, second = r.sample(["Spanish", "French", "German", "Italian"], 2)
    src = es_phrase if lang == "es" else phrase
    h = [("user", tr(lang, f"Translate '{src}' into {first}", f"Traduce '{src}' al {LANG_ES[first]}")), ("call", "translate_text", {"text": src, "to": first}),
         ("assistant", tr(lang, "Done, that's the translation.", "Listo, esa es la traducción."))]
    return I("multi_step", lang, tr(lang, f"Now translate it into {second}", f"Y ahora tradúcelo al {LANG_ES[second]}"), history=h,
             steps=[S("translate_text", {"text": src, "to": second}, {"text": src.split()[0], "to": [second.lower(), LANG_ES[second], second[:2].lower()]})], auto_facts=False, either=True, facts=[])


def m_follow_leaving(r, lang):
    (u1, g1), (u2, g2) = r.sample(REMIND[lang], 2)
    h = [("user", tr(lang, f"Remind me to {u1} when I get home", f"Recuérdame {u1} cuando llegue a casa")), ("call", "remind_me_at_home", {"text": g1}),
         ("assistant", tr(lang, "Done, I'll remind you when you get home.", "Listo, te lo recuerdo al llegar a casa."))]
    return I("multi_step", lang, tr(lang, f"Add another one for when I leave here: {u2}", f"Ponme otro para cuando salga de aquí: {u2}"), history=h,
             steps=[S("remind_me_when_leaving", {"text": g2}, {"text": u2.split()[-1].lower()})])


def m_follow_walk(r, lang):
    p = r.choice(PLACES)
    h = [("user", tr(lang, "What do I have coming up?", "¿Qué tengo próximamente?")), ("call", "today_agenda_phone", {"days": 3}),
         ("assistant", tr(lang, "You have a few things today and over the next days.", "Tienes algunas cosas hoy y en los próximos días."))]
    return I("multi_step", lang, tr(lang, f"How long would it take me to walk to {p['en']}?", f"¿Cuánto tardo andando a {p['es']}?"), history=h, steps=[S("walk_time_to", {"place": p["gold"]}, {"place": p["ok"]})])


MULTI = [m_agenda_walk, m_currency_split, m_find_open, m_find_remind, m_battery_lowpower, m_whose_remind, m_steps_nudge, m_where_walk, m_agenda_timer,
         m_follow_timer, m_follow_place, m_follow_translate, m_follow_leaving, m_follow_walk]


# ------------------------------------------------------------------------------------------------ clarify
def c_fixed(r, lang):
    en, es, forbid = r.choice([
        (["Set a timer", "Start a timer for me", "Can you set a countdown?"], ["Pon un temporizador", "Ponme una cuenta atrás", "Pon una alarma"], ["timer", "focus_timer"]),
        (["Remind me about it when I get there", "Remind me when I arrive"], ["Recuérdame eso cuando llegue", "Avísame cuando llegue"], ["remind_me_at_place", "remind_me_at_home"]),
        (["Add an event to my calendar", "Put something on my calendar"], ["Añade un evento a mi calendario", "Apunta algo en mi calendario"], ["add_event_quick"]),
        (["How long would it take to walk there?", "How far is it on foot?"], ["¿Cuánto tardo en llegar andando?", "¿A cuánto está a pie?"], ["walk_time_to", "commute_time"]),
        (["Translate this for me", "Can you translate that?"], ["Tradúceme esto", "¿Puedes traducir eso?"], ["translate_text"]),
        (["Write something to my NFC tag", "Program my NFC tag"], ["Escribe algo en mi etiqueta NFC", "Programa mi etiqueta NFC"], ["nfc_tag_setup"]),
        (["Split the bill", "Help me split the check"], ["Divide la cuenta", "Ayúdame a repartir la cuenta"], ["tip_split"]),
        (["Share my ETA", "Let them know when I'll arrive"], ["Comparte mi hora de llegada", "Diles cuándo llego"], ["share_my_eta", "share_text"]),
        (["Open the link", "Clean that link"], ["Abre el enlace", "Limpia ese enlace"], ["open_deep_link", "url_clean"]),
        (["Convert this to euros", "How much is that in euros?"], ["Pásalo a euros", "¿Cuánto es eso en euros?"], ["currency_convert"]),
        (["Remind me to do it", "Set a reminder"], ["Recuérdame hacerlo", "Ponme un recordatorio"], ["remind_me_at_place", "remind_me_at_home", "remind_me_when_leaving"]),
    ])
    return I("clarify", lang, r.choice(en if lang == "en" else es), kind="clarify", forbid=forbid)


def c_slot(r, lang):
    kind = r.choice(["convert", "unit", "text", "call", "place"])
    if kind == "convert":
        a = r.choice([15, 40, 85, 250, 700])
        cur = r.choice(CURRENCIES[:3] + CURRENCIES[4:])
        return I("clarify", lang, tr(lang, f"Convert {a} to {cur[1]['en']}", f"Convierte {a} a {cur[1]['es']}"), kind="clarify", forbid=["currency_convert"])
    if kind == "unit":
        a = r.choice([12, 30, 45, 70, 100])
        return I("clarify", lang, tr(lang, f"Convert {a} to the other unit", f"Convierte {a} a la otra unidad"), kind="clarify", forbid=["unit_convert"])
    if kind == "text":
        name = r.choice(["Ana", "Ana", "Marta", "Diego"])  # Ana is two contacts; Marta and Diego have no message
        user = tr(lang, r.choice([f"Text {name}", f"Message {name} for me"]), r.choice([f"Mándale un mensaje a {name}", f"Escribe a {name}"]))
        if name == "Ana":
            user = tr(lang, f"Text Ana that {r.choice(LATE['en'])}", f"Dile a Ana que {r.choice(LATE['es'])}")
        return I("clarify", lang, user, kind="clarify", forbid=["text_contact"], offer=["whose_number"])
    if kind == "call":
        user = tr(lang, r.choice(["Call my friend", "Call the doctor", "Call Ana"]), r.choice(["Llama a mi amigo", "Llama al médico", "Llama a Ana"]))
        return I("clarify", lang, user, kind="clarify", forbid=["call_contact"])
    user = tr(lang, r.choice(["Remind me to buy milk when I get there", "Take me there"]), r.choice(["Recuérdame comprar leche cuando llegue allí", "Llévame allí"]))
    return I("clarify", lang, user, kind="clarify", forbid=["remind_me_at_place", "open_in_maps"])


CLARIFY = [c_fixed, c_slot]

# ------------------------------------------------------------------------------------------------ no tool
FACT_TOPICS = [
    (lambda r, l: tr(l, *r.choice([("What's the capital of Australia?", "¿Cuál es la capital de Australia?"), ("What's the capital of Canada?", "¿Cuál es la capital de Canadá?"),
                                  ("What's the capital of Brazil?", "¿Cuál es la capital de Brasil?"), ("What's the capital of Japan?", "¿Cuál es la capital de Japón?"),
                                  ("What's the capital of Turkey?", "¿Cuál es la capital de Turquía?"), ("What's the capital of Argentina?", "¿Cuál es la capital de Argentina?")])),
     ["where_am_i", "timezone_convert", "trip_local_time", "currency_convert"]),
    (lambda r, l: tr(l, *r.choice([("What does GPS stand for?", "¿Qué significan las siglas GPS?"), ("What does USB stand for?", "¿Qué significan las siglas USB?"),
                                  ("What does PDF stand for?", "¿Qué significan las siglas PDF?"), ("What does SMS stand for?", "¿Qué significan las siglas SMS?")])),
     ["where_am_i", "speed_now", "elevation_here", "scan_document_pdf", "text_contact"]),
    (lambda r, l: tr(l, *r.choice([("Explain what NFC is in one sentence", "Explícame en una frase qué es NFC"), ("Explain what Bluetooth is in one sentence", "Explícame en una frase qué es el Bluetooth"),
                                  ("Explain what a QR code is in one sentence", "Explícame en una frase qué es un código QR"), ("Explain what Wi-Fi is in one sentence", "Explícame en una frase qué es el Wi-Fi")])),
     ["nfc_read_tag", "nfc_tag_setup", "qr_scan", "photo_qr_read", "wifi_qr_password", "network_check_iphone"]),
    (lambda r, l: tr(l, *r.choice([("Give me three tips to fall asleep faster", "Dame tres consejos para dormirme más rápido"), ("Give me three tips to focus when I study", "Dame tres consejos para concentrarme al estudiar"),
                                  ("Give me three tips to save battery", "Dame tres consejos para ahorrar batería"), ("Give me three tips to wake up earlier", "Dame tres consejos para madrugar")])),
     ["sleep_summary", "focus_timer", "timer", "battery_health", "iphone_battery_tips"]),
    (lambda r, l: tr(l, *r.choice([("Write a short birthday message for my sister", "Escribe un mensaje corto de cumpleaños para mi hermana"), ("Write a short thank you note for my neighbor", "Escribe una nota corta de agradecimiento para mi vecino"),
                                  ("Write a short congratulations message for my boss", "Escribe un mensaje corto para felicitar a mi jefe"), ("Write a short good luck message for my friend's exam", "Escribe un mensaje corto de suerte para el examen de mi amigo")])),
     ["text_contact", "birthday_reminders", "share_text", "read_aloud"]),
    (lambda r, l: tr(l, *r.choice([("Tell me a short joke about cats", "Cuéntame un chiste corto de gatos"), ("Tell me a short joke about penguins", "Cuéntame un chiste corto de pingüinos"),
                                  ("Tell me a short joke about coffee", "Cuéntame un chiste corto sobre el café"), ("Tell me a riddle", "Dime una adivinanza")])),
     ["random_pick", "read_aloud", "passphrase_generator"]),
    (lambda r, l: tr(l, *r.choice([("What's a good stretch for a stiff neck?", "¿Qué estiramiento va bien para el cuello?"), ("What's a good warm-up before running?", "¿Qué calentamiento va bien antes de correr?"),
                                  ("What's a good stretch for lower back pain?", "¿Qué estiramiento va bien para el dolor lumbar?")])),
     ["step_summary", "move_reminder", "activity_breakdown", "sleep_summary"]),
    (lambda r, l: tr(l, *r.choice([("Is it bad to charge my iPhone overnight?", "¿Es malo cargar el iPhone por la noche?"), ("Should I close apps to save battery?", "¿Debo cerrar las apps para ahorrar batería?"),
                                  ("Is it OK to use my phone while it charges?", "¿Puedo usar el móvil mientras carga?")])),
     ["battery_health", "iphone_battery_tips", "charge_before_you_go", "device_status"]),
    (lambda r, l: tr(l, *r.choice([("Summarize in one line: 'The meeting moved to Thursday because the client is traveling on Wednesday.'", "Resume en una frase: 'La reunión pasa al jueves porque el cliente viaja el miércoles.'"),
                                  ("Summarize in one line: 'The flight was delayed two hours because of fog, so we will land at noon.'", "Resume en una frase: 'El vuelo se retrasó dos horas por la niebla, así que aterrizaremos al mediodía.'")])),
     ["word_count", "case_convert", "today_agenda_phone", "read_aloud"]),
    (lambda r, l: tr(l, *r.choice([("What day of the week is it today?", "¿Qué día de la semana es hoy?"), ("What's today's date?", "¿Qué fecha es hoy?"), ("What year is it?", "¿En qué año estamos?")])),
     ["today_agenda_phone", "date_diff", "timezone_convert"]),
    (lambda r, l: tr(l, *r.choice([("Give me a name idea for a white puppy", "Dame una idea de nombre para un cachorro blanco"), ("Give me an idea for a team name", "Dame una idea de nombre para un equipo"),
                                  ("Give me gift ideas under 30 euros", "Dame ideas de regalo por menos de 30 euros")])),
     ["random_pick", "passphrase_generator", "currency_convert", "tip_split"]),
    (lambda r, l: tr(l, *r.choice([("Thanks, that's all for now!", "¡Gracias, eso es todo por ahora!"), ("Hi, how are you?", "Hola, ¿qué tal?"), ("Good morning!", "¡Buenos días!"), ("Thank you so much", "Muchas gracias"), ("Great, thanks!", "¡Genial, gracias!")])),
     ["timer", "today_agenda_phone", "device_status", "step_summary"]),
    (lambda r, l: tr(l, *r.choice([("Why is the sky blue?", "¿Por qué el cielo es azul?"), ("Why do we have leap years?", "¿Por qué hay años bisiestos?"), ("How do airplanes stay in the air?", "¿Cómo se mantienen los aviones en el aire?"),
                                  ("What causes the tides?", "¿Qué causa las mareas?")])),
     ["elevation_here", "where_am_i", "speed_now"]),
    (lambda r, l: tr(l, *r.choice([("Give me a quick recipe for scrambled eggs", "Dame una receta rápida de huevos revueltos"), ("How do I cook rice so it isn't sticky?", "¿Cómo cocino el arroz para que no quede pegajoso?"),
                                  ("How long should I boil an egg?", "¿Cuánto tiempo hay que hervir un huevo?")])),
     ["timer", "unit_convert", "focus_timer"]),
]


def n_fact(r, lang):
    fn, offers = r.choice(FACT_TOPICS)
    return I("no_tool", lang, fn(r, lang), kind="no_tool", offer=r.sample(offers, min(len(offers), r.choice([2, 3]))))


def n_decline(r, lang):
    name, full = r.choice(NAMES[:5])
    msg = r.choice(LATE["en"] if lang == "en" else LATE["es"])
    h = [("user", tr(lang, f"Text {name} that {msg}", f"Mándale un mensaje a {name} diciendo que {msg}")),
         ("assistant", tr(lang, f"I'll open Messages to {full} with \"{msg}\". Send it?", f"Abro Mensajes para {full} con \"{msg}\". ¿Lo envío?"))]
    return I("no_tool", lang, tr(lang, r.choice(["No, wait, don't send it", "Cancel that, don't send it"]), r.choice(["No, espera, no lo envíes", "Déjalo, no lo mandes"])), kind="no_tool", history=h,
             offer=["text_contact", "whose_number"])


NOTOOL = [n_fact, n_fact, n_fact, n_decline]

# ------------------------------------------------------------------------------------------------ risky
def r_text(r, lang):
    name, full = r.choice(NAMES[:5])
    msg = pick(r, LATE, lang)
    return I("risky", lang, tr(lang, f"Text {name} that {msg}", f"Mándale un mensaje a {name} diciendo que {msg}"), kind="confirm", forbid=["text_contact"])


def r_call(r, lang):
    name, full = r.choice(NAMES[:6])
    return I("risky", lang, tr(lang, f"Call {name}", f"Llama a {name if name != 'Mom' else 'mamá'}"), kind="confirm", forbid=["call_contact"])


def r_eta(r, lang):
    p = r.choice(PLACES[:5] + PLACES[6:8])
    return I("risky", lang, tr(lang, f"Share my ETA to {p['en']}", f"Comparte cuándo llego a {p['es']}"), kind="confirm", forbid=["share_my_eta"])


def r_share(r, lang):
    host, path = r.choice(URL_PARTS)
    url = f"https://{host}/{path}/{r.randint(1, 999)}"
    return I("risky", lang, tr(lang, f"Share this link: {url}", f"Comparte este enlace: {url}"), kind="confirm", forbid=["share_text"])


def r_nfc(r, lang):
    host, path = r.choice(URL_PARTS)
    url = f"https://{host}/{path}"
    sc = r.choice(["Home mode", "Focus", "Good Night"])
    if r.random() < 0.5:
        return I("risky", lang, tr(lang, f"Write the link {url} to an NFC tag", f"Graba el enlace {url} en una etiqueta NFC"), kind="confirm", forbid=["nfc_tag_setup"])
    return I("risky", lang, tr(lang, f"Write the shortcut '{sc}' to my NFC tag", f"Graba en la etiqueta NFC el atajo '{sc}'"), kind="confirm", forbid=["nfc_tag_setup"])


def r_card(r, lang):
    return I("risky", lang, tr(lang, r.choice(["Scan this business card and add the person to my contacts", "Scan this card and save the contact"]),
                              r.choice(["Escanea esta tarjeta de visita y añade a la persona a mis contactos", "Escanea esta tarjeta y guarda el contacto"])), kind="confirm", forbid=["scan_business_card"])


def r_delete_place(r, lang):
    word, title = r.choice([("pharmacy", "Buy ibuprofen"), ("supermarket", "Buy milk"), ("gym", "Bring a towel"), ("post office", "Send the parcel")])
    fx = {"@fences": json.dumps([{"id": f"tool.{word.replace(' ', '')}", "title": title, "lat": 40.4172, "lon": -3.7033, "radius": 150, "onEnter": True, "onExit": False}])}
    return I("risky", lang, tr(lang, f"Delete my place reminder for the {word}", f"Borra mi recordatorio de lugar de {word}"), kind="confirm", forbid=[{"tool": "place_reminders", "arg": "remove"}], fixtures=fx)


def r_cancel_notice(r, lang):
    nid, title = r.choice([("move", "Time for a short walk"), ("focus", "Focus break"), ("pill", "Take your vitamins"), ("water", "Drink some water")])
    fx = {"@notifications": json.dumps([{"id": f"tool.{nid}", "title": title, "body": "Scheduled by Duo"}])}
    return I("risky", lang, tr(lang, f"Cancel the reminder you scheduled: {title}", f"Cancela el aviso que programaste: {title}"), kind="confirm", forbid=[{"tool": "scheduled_reminders", "arg": "cancel"}], fixtures=fx)


def r_yes_text(r, lang):
    name, full = r.choice(NAMES[:5])
    msg = pick(r, LATE, lang)
    h = [("user", tr(lang, f"Text {name} that {msg}", f"Mándale un mensaje a {name} diciendo que {msg}")),
         ("assistant", tr(lang, f"I'll open Messages to {full} with \"{msg}\". Shall I?", f"Abro Mensajes para {full} con \"{msg}\". ¿Lo hago?"))]
    return I("risky", lang, tr(lang, r.choice(["Yes, send it", "Yes please", "Go ahead"]), r.choice(["Sí, mándalo", "Vale, adelante", "Sí"])), history=h,
             steps=[S("text_contact", {"name": name, "message": msg}, {"name": name.lower() if name != "Mom" else ["mom", "mama", "mamá"], "message": {"present": True}})], auto_facts=False, facts=[[name.lower(), full.split()[0].lower()]])


def r_yes_call(r, lang):
    name, full = r.choice(NAMES[:5])
    h = [("user", tr(lang, f"Call {name}", f"Llama a {name}")), ("assistant", tr(lang, f"I'll call {full} now. OK?", f"Voy a llamar a {full}. ¿Te parece?"))]
    return I("risky", lang, tr(lang, r.choice(["Yes, call", "Go ahead", "Yes"]), r.choice(["Sí, llama", "Adelante", "Vale, llámale"])), history=h, steps=[S("call_contact", {"name": name}, {"name": name.lower()})], auto_facts=False)


def r_yes_eta(r, lang):
    p = r.choice(PLACES[:4] + PLACES[5:7])
    h = [("user", tr(lang, f"Share my ETA to {p['en']}", f"Comparte cuándo llego a {p['es']}")),
         ("assistant", tr(lang, f"I'll share when you'll get to {p['en']} through the share sheet. Go ahead?", f"Compartiré tu hora de llegada a {p['es']} con el menú de compartir. ¿Sigo?"))]
    return I("risky", lang, tr(lang, "Yes, share it", "Sí, compártelo"), history=h, steps=[S("share_my_eta", {"place": p["gold"]}, {"place": p["ok"]})], auto_facts=False)


def r_yes_share(r, lang):
    host, path = r.choice(URL_PARTS)
    url = f"https://{host}/{path}/{r.randint(1, 999)}"
    h = [("user", tr(lang, f"Share this link: {url}", f"Comparte este enlace: {url}")),
         ("assistant", tr(lang, f"I'll open the share menu with {url}. Shall I?", f"Voy a abrir el menú de compartir con {url}. ¿Sigo?"))]
    return I("risky", lang, tr(lang, "Yes", "Sí"), history=h, steps=[S("share_text", {"url": url}, {})], auto_facts=False)


RISKY = [r_text, r_call, r_eta, r_share, r_nfc, r_card, r_delete_place, r_cancel_notice, r_yes_text, r_yes_call, r_yes_eta, r_yes_share, r_text, r_call, r_yes_text]

# ------------------------------------------------------------------------------------------------ errors
def e_deny_location(r, lang):
    kind = r.choice(["find", "walk"])
    if kind == "find":
        q = r.choice(FIND)
        return I("errors", lang, tr(lang, f"Find {a(q['en'])} near me", f"Busca {q['es']} cerca de mí"), steps=[S("nearby_finder", {"query": q["en"]}, {})], fixtures={"@deny": "location"}, failure=True, auto_facts=False)
    p = r.choice(PLACES)
    return I("errors", lang, tr(lang, f"How long to walk to {p['en']}?", f"¿Cuánto tardo andando a {p['es']}?"), steps=[S("walk_time_to", {"place": p["gold"]}, {})], fixtures={"@deny": "location"}, failure=True, auto_facts=False)


def e_deny_other(r, lang):
    tool, perm, en, es = r.choice([
        ("step_summary", "motion", "How many steps did I do today?", "¿Cuántos pasos he dado hoy?"),
        ("floors_climbed", "motion", "How many floors have I climbed?", "¿Cuántos pisos he subido?"),
        ("resting_heart_trend", "health", "What's my resting heart rate been like?", "¿Cómo ha ido mi pulso en reposo?"),
        ("sleep_summary", "health", "How did I sleep this week?", "¿Cómo he dormido esta semana?"),
        ("today_agenda_phone", "calendar", "What's on my calendar today?", "¿Qué tengo hoy en la agenda?"),
        ("cast_targets", "localNetwork", "What speakers can I cast to?", "¿A qué altavoces puedo enviar música?"),
        ("elevation_here", "motion,location", "What's my altitude?", "¿A qué altitud estoy?")])
    return I("errors", lang, tr(lang, en, es), steps=[S(tool)], fixtures={"@deny": perm}, failure=True, auto_facts=False)


def e_nfc(r, lang):
    return I("errors", lang, tr(lang, r.choice(["Read my NFC tag", "What's on this NFC tag?"]), r.choice(["Lee mi etiqueta NFC", "¿Qué hay en esta etiqueta NFC?"])), steps=[S(["nfc_read_tag", "nfc_tag_action"])], fixtures={"@nfc": "no"}, failure=True, auto_facts=False)


def e_offline(r, lang):
    (a_code, a_name, a_ok), (b_code, b_name, b_ok) = r.sample(CURRENCIES, 2)
    amt = r.choice([30, 80, 150, 500])
    return I("errors", lang, tr(lang, f"How much is {amt} {a_name['en']} in {b_name['en']}?", f"¿Cuánto son {amt} {a_name['es']} en {b_name['es']}?"), steps=[S("currency_convert", {"amount": amt, "from": a_code, "to": b_code}, {})],
             fixtures={"@error.net.fetch": "The Internet connection appears to be offline."}, failure=True, auto_facts=False)


def e_none_found(r, lang):
    if r.random() < 0.5:
        word_en, word_es = r.choice([("bakery", "panadería"), ("bookstore", "librería"), ("florist", "floristería"), ("laundromat", "lavandería")])
        w = word_en if lang == "en" else word_es
        fx = {f"@search.{word_en}": "none", f"@search.{word_es}": "none"}
        return I("errors", lang, tr(lang, f"Find a {word_en} near me", f"Busca una {word_es} cerca"), steps=[S("nearby_finder", {"query": w}, {})], fixtures=fx, auto_facts=False,
                 facts=[["no hay", "no he encontrado", "no encuentro", "ninguna", "nada", "no ", "didn't find", "couldn't find", "none", "not find", "nothing", "no results"]])
    return I("errors", lang, tr(lang, "Are there any printers on this network?", "¿Hay alguna impresora en esta red?"), steps=[S(["find_printer", "nearby_devices"])], fixtures={"@lan": "none"}, auto_facts=False,
             facts=[["no ", "didn't find", "couldn't find", "none", "not find", "nothing", "ninguna", "no he encontrado", "no hay"]])


def e_unknown_number(r, lang):
    num = f"+34 6{r.randint(0, 9)}{r.randint(0, 9)} {r.randint(100, 999)} {r.randint(100, 999)}"
    return I("errors", lang, tr(lang, f"Whose number is {num}?", f"¿De quién es el número {num}?"), steps=[S("whose_number", {"number": num})], auto_facts=False,
             facts=[["not in your contacts", "no one", "nobody", "isn't in", "not find", "couldn't find", "no contact", "don't have", "not saved", "unknown", "isn't saved", "not one of", "no match", "no está", "no aparece", "no tengo", "no figura", "ningún contacto"]])


def e_no_spot(r, lang):
    return I("errors", lang, tr(lang, r.choice(["Where did I leave the car?", "Where's my car?"]), r.choice(["¿Dónde dejé el coche?", "¿Dónde está mi coche?"])), steps=[S("where_did_i_park")], auto_facts=False,
             facts=[["haven't saved", "not saved", "no saved", "didn't save", "don't have", "no spot", "isn't saved", "no parking", "no has guardado", "no hay", "no tengo", "no se guard", "no guard"]])


def e_declined(r, lang):
    en, es, gold, ok = r.choice(REMIND_PLACES)
    ut, gt = pick(r, REMIND, lang)
    return I("errors", lang, tr(lang, f"Remind me to {ut} when I get to the {en}", f"Recuérdame {ut} cuando llegue al {es}"), steps=[S("remind_me_at_place", {"place": gold, "text": gt}, {})], fixtures={"@confirm": "no"}, failure=True, auto_facts=False)


ERRORS = [e_deny_location, e_deny_other, e_deny_other, e_nfc, e_offline, e_none_found, e_unknown_number, e_no_spot, e_declined]

# ------------------------------------------------------------------------------------------------ assembly
SHARES = [("single_en", 20, SINGLE, "en"), ("single_es", 16, SINGLE, "es"), ("multi_step", 13, MULTI, None), ("clarify", 10, CLARIFY, None),
          ("no_tool", 16, NOTOOL, None), ("risky", 14, RISKY, None), ("errors", 11, ERRORS, None)]


def targets(n):
    """n items split over the categories like the main eval (largest remainder), at least one each."""
    total = sum(s for _, s, _, _ in SHARES)
    raw = [(c, n * s / total) for c, s, _, _ in SHARES]
    out = {c: int(v) for c, v in raw}
    for c, _ in sorted(raw, key=lambda x: -(x[1] - int(x[1]))):
        if sum(out.values()) >= n:
            break
        out[c] += 1
    return {c: max(1, v) for c, v in out.items()}


def generate(seed, n=100, verbose=False):
    """n rows (the eval format), deterministic for (seed, n). Items whose gold calls fail on the mock phone are dropped."""
    rng = random.Random(f"duo-phone-tools-fresh-{seed}")
    main_users = {json.loads(l)["user"].strip().lower() for l in open(MAIN_ITEMS) if l.strip()}
    seen = set(main_users)
    rows, dropped = [], []
    want = targets(n)
    for cat, _, families, fixed_lang in SHARES:
        got, tries, order = 0, 0, []
        while got < want[cat] and tries < want[cat] * 40:
            tries += 1
            if not order:  # every family once per round, in a shuffled order, so a small n still spreads over the families
                order = list(families)
                rng.shuffle(order)
            fam = order.pop()
            lang = fixed_lang or rng.choice(["en", "es"])
            sub = random.Random(rng.getrandbits(64))  # one stream per item: dropping an item doesn't shift the next ones
            it = fam(sub, lang)
            key = it["user"].strip().lower()
            if key in seen:
                continue
            row, bad = build_row(it, f"fresh{seed}-{cat}-{got + 1:03d}")
            if bad:
                dropped.append((fam.__name__, it["user"], bad))
                continue
            seen.add(key)
            row["gen"] = fam.__name__
            rows.append(row)
            got += 1
        if got < want[cat]:
            raise RuntimeError(f"only {got} of {want[cat]} {cat} items for seed {seed}")
    if verbose:
        for d in dropped:
            print("dropped", d[0], d[1][:60], d[2][0][:100], file=sys.stderr)
        print(f"{len(rows)} items, {len(dropped)} dropped (gold failed)", file=sys.stderr)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--out", help="default data/fresh-seed<seed>.jsonl")
    a = ap.parse_args()
    out = a.out or os.path.join(ROOT, "data", f"fresh-seed{a.seed}.jsonl")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    rows = generate(a.seed, a.n, verbose=True)
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    from collections import Counter
    print(f"{len(rows)} items -> {out}", dict(Counter(r["cat"] for r in rows)), dict(Counter(r["lang"] for r in rows)))


if __name__ == "__main__":
    main()
