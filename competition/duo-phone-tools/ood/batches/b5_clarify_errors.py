"""OOD batch b5: clarify (one required detail missing) and errors (denied, offline, primitive errors, cancels, none
found, NFC unavailable, declined) (EVAL ONLY: never put these items in a training file)."""
from ood_lib import I, O, S

WRITER = "claude-opus-5-5"
DATE = "2026-12-09"

CANCEL_EN = ["cancel", "no code", "nothing", "didn't", "did not", "wasn't", "no scan", "not scan"]
CANCEL_ES = ["cancel", "nada", "no se escane", "no he escaneado", "no escane", "ningun"]
NONE_EN = ["nothing", "no ", "none", "didn't find", "couldn't find", "not find", "isn't", "aren't"]
NONE_ES = ["ningun", "ninguna", "no hay", "no encontr", "nada", "no se anuncio", "no aparec"]

ITEMS = [
    # ================================================================== clarify, English
    O(I("clarify", "en",
        "ok so I've got these postcodes from a form export: 28013, 0801, 46001-A, 41004. can you run my regex over "
        "them and tell me which ones it lets through?",
        kind="clarify", forbid=["regex_test"], offer=["case_convert", "json_format"]),
      "en", ["chatty", "lowercase"], "regex test without the pattern", "text given, 'my regex' never pasted"),

    O(I("clarify", "en",
        "My partner and I are looking at a used Golf, the dealer's offering financing on 18,500 at 6.9% APR. Before "
        "we go back on Monday I'd love to know roughly what the monthly payment would come out to.",
        kind="clarify", forbid=["loan_calculator"], offer=["calculator_steps", "percentage_calc"]),
      "en", ["chatty", "long-context"], "loan payment without the term", "principal and rate given, no years"),

    O(I("clarify", "en",
        "Quick accessibility thing: our landing page puts white text on the client's brand color. Does that pass "
        "WCAG contrast?",
        kind="clarify", forbid=["contrast_check"], offer=["color_convert"]),
      "en", ["professional"], "contrast without one color", "background is an unnamed brand color"),

    O(I("clarify", "en",
        "my friend and I keep saying we'll catch up and never do lol. can you find a coffee place roughly halfway "
        "between me and her flat so we finally pick somewhere",
        kind="clarify", forbid=["meet_halfway"], offer=["nearby_finder", "walk_time_to"]),
      "en", ["chatty", "lowercase"], "meet halfway without the other place", "the friend's address is never given"),

    O(I("clarify", "en",
        "The webhook payload my teammate dropped in Slack is one giant unreadable line. Could you pretty print it "
        "with 4-space indents so I can actually see what's going on?",
        kind="clarify", forbid=["json_format"], offer=["base64_codec", "markdown_table"]),
      "en", ["context"], "json format without the json", "indent given, payload never pasted"),

    O(I("clarify", "en",
        "Can you run that shortcut I built last week for the gym? I honestly can't remember what I called it.",
        kind="clarify", forbid=["run_shortcut"], offer=["low_power_shortcut", "open_deep_link"]),
      "en", ["indirect"], "run shortcut without a name", "the user says they forgot the name"),

    O(I("clarify", "en",
        "I've got to be there by 19:30 tonight and I'll be driving, could you ping me when it's time to head out",
        kind="clarify", forbid=["leave_by_alert"], offer=["commute_time", "timer"]),
      "en", ["run-on", "dictation"], "leave-by alert without the place", "'there' with no history"),

    O(I("clarify", "en",
        "Standing in front of this old church and the cornerstone has the year carved in Roman numerals. What year "
        "is it in normal numbers?",
        kind="clarify", forbid=["roman_numerals"], offer=["number_to_words", "calculator_steps"]),
      "en", ["situational"], "roman numerals without the value", "the numerals are never typed"),

    O(I("clarify", "en",
        "Hey, can you turn my notes into a markdown table? Three columns: item, qty, price. Thanks!",
        kind="clarify", forbid=["markdown_table"], offer=["json_format", "word_count"]),
      "en", ["polite"], "markdown table without the data", "columns given, rows never pasted"),

    # ================================================================== clarify, Spanish
    O(I("clarify", "es",
        "Oye, estoy viendo sacar un crédito de 250 mil pesos a 5 años para arreglar la casa, ¿cuánto me saldría la "
        "mensualidad más o menos?",
        kind="clarify", forbid=["loan_calculator"], offer=["calculator_steps", "currency_convert"]),
      "es-MX", ["chatty"], "loan payment without the rate", "principal and years given, no interest rate"),

    O(I("clarify", "es",
        "Mi cliente quiere el texto en su color corporativo sobre un fondo #F4F4F4. ¿Pasa el contraste de "
        "accesibilidad o no?",
        kind="clarify", forbid=["contrast_check"], offer=["color_convert"]),
      "es-ES", ["professional"], "contrast without the text color", "corporate color never given"),

    O(I("clarify", "es",
        "che, buscame un bar a mitad de camino entre donde estoy y lo de mi primo, que siempre me toca a mí ir "
        "hasta allá",
        kind="clarify", forbid=["meet_halfway"], offer=["nearby_finder", "open_in_maps"]),
      "es-AR", ["slang", "lowercase"], "meet halfway without the other place", "the cousin's place is unknown"),

    O(I("clarify", "es",
        "parce, probame esta regex ^[A-Z]{3}-\\d{4}$ a ver si me pilla bien las placas, ahí te las paso",
        kind="clarify", forbid=["regex_test"], offer=["case_convert", "word_count"]),
      "es-CO", ["slang"], "regex test without the text", "pattern given, plates never pasted"),

    O(I("clarify", "es",
        "hazme una tabla en markdown con los precios que anoté de las tres cotizaciones porfa, la necesito pa la "
        "reunión de las doce",
        kind="clarify", forbid=["markdown_table"], offer=["word_count", "json_format"]),
      "es-CL", ["chatty", "no-accents"], "markdown table without the data", "prices never pasted"),

    O(I("clarify", "es",
        "Ábreme en la app el enlace que me pasó mi hermana ayer, el del concierto.",
        kind="clarify", forbid=["open_deep_link"], offer=["url_clean", "share_text"]),
      "es-ES", ["indirect"], "deep link without the url", "the link is in another chat, not here"),

    O(I("clarify", "es",
        "avísame cuándo tengo que salir pa' llegar a las 4, voy en metro",
        kind="clarify", forbid=["leave_by_alert"], offer=["commute_time", "timer"]),
      "es-MX", ["terse", "slang"], "leave-by alert without the place", "time and transport given, no place"),

    O(I("clarify", "es",
        "oye, can you decodear este string que me mandó el de IT? dice que es base64 y que adentro viene la "
        "contraseña temporal del VPN",
        kind="clarify", forbid=["base64_codec"], offer=["json_format", "url_clean"]),
      "es-US", ["code-switching"], "base64 decode without the text", "the string is never pasted"),

    O(I("clarify", "es",
        "Quiero dejar programada la pegatina NFC del coche. De etiqueta ponle «coche», y lo demás ya lo vemos.",
        kind="clarify", forbid=["nfc_tag_setup"], offer=["nfc_read_tag", "run_shortcut"]),
      "es-ES", ["indirect"], "nfc tag setup without what it does", "label given, value (what the tag runs) missing"),

    # ================================================================== errors, English
    O(I("errors", "en",
        "be honest with me, how much of the last day have I actually spent moving vs sitting around",
        steps=[S("activity_breakdown", {}, {})], fixtures={"@deny": "motion"}, failure=True, auto_facts=False),
      "en", ["chatty", "lowercase"], "activity breakdown, motion denied"),

    O(I("errors", "en",
        "My watch has been saying my resting heart rate is creeping up. What's the trend look like over the past "
        "two weeks?",
        steps=[S("resting_heart_trend", {"days": 14}, {"days": 14})], fixtures={"@deny": "health"}, failure=True,
        auto_facts=False),
      "en", ["context"], "resting heart trend, health denied"),

    O(I("errors", "en",
        "Is my Hue bridge or any other smart home hub showing up on the Wi-Fi?",
        steps=[S("smart_home_hubs", {}, {})], fixtures={"@deny": "localNetwork"}, failure=True, auto_facts=False),
      "en", ["direct"], "smart home hubs, local network denied"),

    O(I("errors", "en",
        "Whose birthdays are coming up in the next couple of weeks? Set me reminders so I don't blank again like "
        "with my cousin.",
        steps=[S("birthday_reminders", {"days": 14}, {})], fixtures={"@deny": "contacts"}, failure=True,
        auto_facts=False),
      "en", ["chatty"], "birthday reminders, contacts denied"),

    O(I("errors", "en",
        "There's a QR on the menu at this bar, scan it for me?",
        steps=[S("qr_scan", {}, {})], fixtures={"@error.scan.codes": "Camera is in use by another app"},
        failure=True, auto_facts=False),
      "en", ["terse"], "qr scan, camera primitive error"),

    O(I("errors", "en",
        "grab my gate and seat off the boarding pass, I'll hold it up to the camera",
        steps=[S("boarding_pass_scan", {}, {"text": {"absent": True}})], fixtures={"@scanCancel": "yes"},
        facts=[CANCEL_EN], auto_facts=False),
      "en", ["lowercase"], "boarding pass scan, user cancels"),

    O(I("errors", "en",
        "Flight's in three hours and I haven't done a thing. Can you set up the whole airport day for me, leave "
        "time and packing list?",
        steps=[S("travel_day_pack", {"departsInMinutes": 180}, {"departsInMinutes": 180})],
        fixtures={"@confirm": "no"}, facts=[["nothing", "didn't", "did not", "not set", "haven't", "no reminders",
                                             "cancel", "won't"]], auto_facts=False),
      "en", ["chatty"], "travel day pack, user declines the card"),

    O(I("errors", "en",
        "Roughly how much is 250 Swiss francs in euros? Trying to figure out if this watch is a good deal.",
        steps=[S("currency_convert", {"amount": 250, "from": "CHF", "to": "EUR"},
                 {"amount": 250, "from": ["chf", "franc"], "to": ["eur"]})],
        fixtures={"@network": "none"}, failure=True, auto_facts=False, offer=["calculator_steps"]),
      "en", ["context"], "currency convert, offline", "overused tool, new failure: no network"),

    O(I("errors", "en",
        "Is there anything on this Wi-Fi I can cast a video to? The TV in the rental doesn't seem to have a remote.",
        steps=[S("cast_targets", {}, {})], fixtures={"@lan": "none"}, facts=[NONE_EN], auto_facts=False),
      "en", ["context"], "cast targets, none found"),

    O(I("errors", "en",
        "I've got a sticker on my desk that I think is an NFC tag, can you read what's on it?",
        steps=[S("nfc_read_tag", {}, {})], fixtures={"@nfc": "no"}, failure=True, auto_facts=False),
      "en", ["indirect"], "nfc read, nfc unavailable"),

    # ================================================================== errors, Spanish
    O(I("errors", "es",
        "ahorita que me acordé, ¿cómo me fue con los pasos esta semana? siento que no me he movido nada",
        steps=[S("weekly_activity", {}, {})], fixtures={"@deny": "motion"}, failure=True, auto_facts=False),
      "es-MX", ["chatty"], "weekly activity, motion denied"),

    O(I("errors", "es",
        "Llevo unos días durmiendo fatal. ¿Me haces un resumen de cómo he dormido esta semana?",
        steps=[S("sleep_summary", {}, {"days": [7, {"absent": True}]})], fixtures={"@deny": "health"},
        failure=True, auto_facts=False),
      "es-ES", ["context"], "sleep summary, health denied"),

    O(I("errors", "es",
        "che, ¿llego con la batería a lo que tengo hoy o tengo que enchufar el celu antes de salir?",
        steps=[S("charge_before_you_go", {}, {})], fixtures={"@deny": "calendar"}, failure=True,
        auto_facts=False, offer=["battery_health"]),
      "es-AR", ["slang"], "charge before you go, calendar denied"),

    O(I("errors", "es",
        "Parce, vamos en el carro y el velocímetro está dañado, ¿a cuánto vamos más o menos?",
        steps=[S("speed_now", {}, {})], fixtures={"@deny": "location"}, failure=True, auto_facts=False),
      "es-CO", ["situational"], "speed now, location denied"),

    O(I("errors", "es",
        "Léeme en voz alta esto que estoy cocinando y tengo las manos sucias: «añadir 200 g de harina y batir "
        "cinco minutos»",
        steps=[S("read_aloud", {"text": "añadir 200 g de harina y batir cinco minutos"}, {"text": "harina"})],
        fixtures={"@error.speech.say": "El sintetizador de voz está ocupado"}, failure=True, auto_facts=False),
      "es-ES", ["situational"], "read aloud, speech primitive error"),

    O(I("errors", "es",
        "escanéame el cartel de la puerta y me pasas el texto al portapapeles, porfa",
        steps=[S("scan_to_text", {}, {})], fixtures={"@scanCancel": "yes"}, facts=[CANCEL_ES], auto_facts=False),
      "es-CL", ["lowercase"], "scan to text, user cancels"),

    O(I("errors", "es",
        "Me han dejado un QR con la wifi en la recepción del hotel, ¿me sacas la contraseña?",
        steps=[S("wifi_qr_password", {}, {})], fixtures={"@confirm": "no"},
        facts=[["no he copiado", "no la he copiado", "no copie", "no se copio", "sin copiar", "no copi"]],
        auto_facts=False),
      "es-ES", ["context"], "wifi qr password, user declines copy"),

    O(I("errors", "es",
        "Oye, ¿se ve el NAS o algún servidor en la red de la casa? Quiero sacar unas fotos del disco.",
        steps=[S("home_servers", {}, {})], fixtures={"@lan": "none"}, facts=[NONE_ES], auto_facts=False),
      "es-PE", ["context"], "home servers, none found"),

    O(I("errors", "es",
        "Necesito escanear el contrato de alquiler en PDF para mandárselo al casero luego",
        steps=[S("scan_document_pdf", {}, {"share": [False, {"absent": True}]})],
        fixtures={"@error.scan.document": "La cámara de documentos no se pudo iniciar"}, failure=True,
        auto_facts=False),
      "es-ES", ["direct"], "scan document pdf, scanner primitive error", "share later: no share now"),

    O(I("errors", "es",
        "Acabo de aterrizar y el reloj del celular me tiene confundida, ¿qué hora es aquí comparado con la casa?",
        steps=[S("trip_local_time", {}, {})], fixtures={"@deny": "location"}, failure=True, auto_facts=False),
      "es-MX", ["situational"], "trip local time, location denied"),

    O(I("errors", "es",
        "Me pasaron un flyer de la fiesta de fin de año, ¿lo escaneas y me lo metes en el calendario, porfa?",
        steps=[S("scan_event_to_calendar", {}, {"text": {"absent": True}})], fixtures={"@deny": "calendar"},
        failure=True, auto_facts=False),
      "es-CL", ["polite"], "scan event to calendar, calendar denied"),
]
