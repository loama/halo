"""OOD2 batch c3: multi_step items (EVAL ONLY: never put these items, or anything made from them, in a training file).
14 chains of two or three calls in one turn, where a later call uses an earlier result, and 10 follow-ups after a
history with a real call."""
from ood_lib import I, S, O

WRITER = "claude-opus-5-5"
DATE = "2026-12-09"

ABSENT = {"absent": True}

ITEMS = [
    # ------------------------------------------------------------------------------------ chains, English
    O(I("multi_step", "en",
        "so my american flatmate is covering her half of the deposit, 250 dollars, and the receipt template our "
        "landlord uses wants the amount in euros AND spelled out in words. can you sort out both bits for me",
        steps=[S("currency_convert", {"amount": 250, "from": "USD", "to": "EUR"},
                 {"amount": 250, "from": ["usd", "dollar", "dolar"], "to": "eur"}),
               S("number_to_words", {"number": 231.48, "language": "en"}, {"number": 231.48})],
        facts=[["two hundred thirty-one", "two hundred and thirty-one"]]),
      "en", ["chatty", "lowercase"], "currency then amount in words",
      "number_to_words on a converted amount; never used in OOD1"),

    O(I("multi_step", "en",
        "I've honestly lost track of what's on today, I know there's some sports thing this evening. Whatever it "
        "is, I'm taking the metro there, so ping me when I need to head out to make it on time.",
        steps=[S("today_agenda_phone", {"days": 1}),
               S("leave_by_alert", {"place": "Club de Tenis Chamartín", "arriveBy": "18:00", "transport": "transit"},
                 {"place": ["chamart", "tenis", "padel"], "arriveBy": {"re": r"18"}, "transport": "transit"})],
        facts=[["17:29", "5:29"]]),
      "en", ["indirect", "chatty"], "agenda then leave-by alert",
      "the event and its time come from the agenda; leave_by_alert by transit"),

    O(I("multi_step", "en",
        "Just did the food shop at Mercadona, can you scan the receipt into my expenses? My flatmate's from Leeds "
        "and always wants to know what stuff costs back home, so tell me the total in pounds too.",
        steps=[S("receipt_to_expense", {}, {"action": ["scan", ABSENT]}),
               S("currency_convert", {"amount": 12.4, "from": "EUR", "to": "GBP"},
                 {"amount": 12.4, "from": ["eur", "euro"], "to": ["gbp", "pound", "libra"]})],
        facts=[["12.40", "12,40", "12.4"], ["10.42", "10,42"]]),
      "en", ["chatty"], "receipt expense then convert total",
      "the converted amount is the scanned total"),

    O(I("multi_step", "en",
        "spinning up a staging db and need a random 24 character password, letters and digits only (the "
        "connection string parser chokes on symbols). the k8s secret wants it base64 encoded, so give me that "
        "version as well",
        steps=[S("password_generator", {"length": 24, "symbols": False}, {"length": 24, "symbols": False}),
               S("base64_codec", {"text": "Gq7mR2xKp9WzT4vNc8HbYs3L", "mode": "encode"},
                 {"text": {"present": True}, "mode": ["encode", ABSENT], "url_safe": [False, ABSENT]})],
        auto_facts=False),
      "en", ["technical", "lowercase"], "password then base64 encode",
      "password_generator never used in OOD1; its output feeds base64"),

    O(I("multi_step", "en",
        "There's a QR code on the wine bar's flyer for their Christmas menu. Scan it, but strip all the tracking "
        "junk out of the link before you open it, I don't want them knowing I came from the flyer.",
        steps=[S("qr_scan", {}, {"open": [False, ABSENT]}),
               S("url_clean", {"url": "https://lacasadelvino.es/carta?utm_source=flyer&utm_campaign=navidad&fbclid=IwAR0xyz"},
                 {"url": "lacasadelvino.es/carta"}),
               S("open_deep_link", {"url": "https://lacasadelvino.es/carta"},
                 {"url": {"re": r"^https?://(www\.)?lacasadelvino\.es/carta/?$"}})],
        fixtures={"@codes": "https://lacasadelvino.es/carta?utm_source=flyer&utm_campaign=navidad&fbclid=IwAR0xyz"},
        auto_facts=False),
      "en", ["privacy", "chatty"], "QR scan, clean link, open",
      "three calls; must not open the raw link"),

    O(I("multi_step", "en",
        "Slightly panicky one: my tourist visa runs out 90 days from today. Work out the actual date and put it in "
        "my calendar at 9am that day, call it 'Visa runs out', so it doesn't sneak up on me.",
        steps=[S("date_diff", {"from": "today", "add_days": 90}, {"add_days": 90}),
               S("add_event_quick", {"title": "Visa runs out", "start": "2027-03-05T09:00"},
                 {"start": {"re": r"2027-03-05t09"}, "title": "visa"})],
        facts=[["2027-03-05", "5 March", "March 5", "5th of March", "05/03/2027", "3/5/2027"]]),
      "en", ["chatty", "anxious"], "date plus days then calendar event",
      "date_diff add_days feeding add_event_quick; neither in OOD1"),

    O(I("multi_step", "en",
        "Freelance invoice thing: the client withholds 7.5% of the 3,480 for tax, and their form wants the "
        "withheld amount written out in words. What do I put?",
        steps=[S(["percentage_calc", "calculator_steps"], {"mode": "of", "a": 7.5, "b": 3480}, {"a": 7.5, "b": 3480}),
               S("number_to_words", {"number": 261, "language": "en"}, {"number": 261})],
        facts=[["two hundred sixty-one", "two hundred and sixty-one"]]),
      "en", ["work", "terse"], "percentage then amount in words",
      "percentage_calc result spelled out"),

    # ------------------------------------------------------------------------------------ chains, Spanish
    O(I("multi_step", "es",
        "Oye, mi jefa está en CDMX y quiere que platiquemos el lunes a las 10 de la mañana, hora de allá. "
        "Agéndamelo en el calendario ya con la hora de aquí, porfa, como 'Llamada con Mariana', media horita.",
        steps=[S("timezone_convert", {"time": "10:00", "date": "2026-12-07", "from": "Mexico City", "to": "Madrid"},
                 {"time": {"re": r"10"}, "from": ["mexico", "cdmx", "ciudad de mexico"]}),
               S("add_event_quick", {"title": "Llamada con Mariana", "start": "2026-12-07T17:00", "minutes": 30},
                 {"start": {"re": r"2026-12-07t17:00"}, "minutes": 30, "title": "mariana"})],
        alts=[[S("add_event_quick", {"title": "Llamada con Mariana", "start": "2026-12-07T17:00", "minutes": 30},
                 {"start": {"re": r"2026-12-07t17:00"}, "minutes": 30, "title": "mariana"})]],
        facts=[["17:00", "5:00", "5 de la tarde", "17 h"]]),
      "es-MX", ["chatty", "regional"], "time zone then calendar event",
      "converted time feeds add_event_quick"),

    O(I("multi_step", "es",
        "Tío, me he encontrado una pegatina NFC en la taquilla del gimnasio. Léemela y, si lleva un enlace, "
        "déjamelo limpio, sin todo el rollo ese de rastreo, que no me fío un pelo.",
        steps=[S("nfc_read_tag", {}),
               S("url_clean", {"url": "https://with-duo.com/t/gym?utm_source=nfc&utm_medium=tag"},
                 {"url": "with-duo.com/t/gym"})],
        fixtures={"@tag": "https://with-duo.com/t/gym?utm_source=nfc&utm_medium=tag|gym"},
        facts=[["with-duo.com/t/gym"]]),
      "es-ES", ["slang", "privacy"], "read NFC tag then clean its link",
      "nfc_read_tag never used in OOD1"),

    O(I("multi_step", "es",
        "che, ¿cuánta batería me queda? si está abajo del 20 dale nomás al atajo de ahorro de energía que tengo, "
        "que me quedo sin celu y todavía tengo que volver",
        steps=[S(["battery_health", "device_status", "iphone_battery_tips"], {}),
               S("low_power_shortcut", {"turn": "on"}, {"turn": ["on", ABSENT]})],
        auto_facts=False),
      "es-AR", ["voseo", "conditional", "lowercase"], "battery check then low power shortcut",
      "conditional chain: the second call depends on the level read"),

    O(I("multi_step", "es",
        "Parce, en la placa de la entrada del edificio dice que lo inauguraron el 12 de mayo de MCMXCVII. "
        "¿Me ayudas a sacar qué año es ese y cuántos días lleva abierto hasta hoy?",
        steps=[S("roman_numerals", {"value": "MCMXCVII"}, {"value": "mcmxcvii"}),
               S("date_diff", {"from": "1997-05-12", "to": "today"},
                 {"from": {"re": r"1997|today|hoy|2026"}, "to": {"re": r"1997|today|hoy|2026"}})],
        alts=[[S("date_diff", {"from": "1997-05-12", "to": "today"},
                 {"from": {"re": r"1997|today|hoy|2026"}, "to": {"re": r"1997|today|hoy|2026"}})]],
        facts=[["1997"], ["10799", "10.799", "10,799", "10 799"]]),
      "es-CO", ["regional", "curious"], "roman year then days since",
      "roman_numerals result becomes the date_diff start"),

    O(I("multi_step", "es",
        "Vale, escanéame la tarjeta de embarque que tengo aquí y luego ponme un aviso para salir hacia Barajas en "
        "taxi, que quiero plantarme allí una hora antes de que empiece el embarque.",
        steps=[S("boarding_pass_scan", {}),
               S("leave_by_alert", {"place": "aeropuerto de Barajas", "arriveBy": "13:05", "transport": "automobile"},
                 {"place": ["barajas", "aeropuerto", "airport", "mad"], "arriveBy": {"re": r"13:05"},
                  "transport": ["automobile", ABSENT]})],
        fixtures={"@scan": "flight"},
        facts=[["12:19"]]),
      "es-ES", ["colloquial"], "boarding pass then leave-by alert",
      "arrival time derived from the scanned boarding time"),

    O(I("multi_step", "es",
        "Che, la factura del hosting trae un QR, escanealo vos que yo no lo encuentro en el mail. Está en dólares "
        "y quiero saber cuánto me sale en euros.",
        steps=[S("qr_scan", {}, {"open": [False, ABSENT]}),
               S("currency_convert", {"amount": 45, "from": "USD", "to": "EUR"},
                 {"amount": 45, "from": ["usd", "dolar", "dollar"], "to": "eur"})],
        fixtures={"@codes": "FACTURA 2026-118 - Importe: 45.00 USD - Ref 8812"},
        facts=[["41.67", "41,67"]]),
      "es-AR", ["voseo", "chatty"], "QR invoice amount then currency",
      "the amount comes from a plain-text QR"),

    O(I("multi_step", "es",
        "La semana pasada en Nueva York mi compa pagó la cena, 86 dólares sin propina. Quiero pasarle mi parte en "
        "euros: ponle un 10 % de propina y divídelo entre los tres que fuimos. ¿Cuánto le mando?",
        steps=[S("currency_convert", {"amount": 86, "from": "USD", "to": "EUR"},
                 {"amount": 86, "from": ["usd", "dolar", "dollar"], "to": "eur"}),
               S("tip_split", {"bill": 79.63, "tip_percent": 10, "people": 3},
                 {"bill": 79.63, "tip_percent": 10, "people": 3})],
        alts=[[S("tip_split", {"bill": 86, "tip_percent": 10, "people": 3}, {"bill": 86, "tip_percent": 10, "people": 3}),
               S("currency_convert", {"amount": 31.53, "from": "USD", "to": "EUR"},
                 {"amount": 31.53, "from": ["usd", "dolar", "dollar"], "to": "eur"})]],
        facts=[["29.20", "29,20", "29.19", "29,19", "29.2", "29,2"]]),
      "es-MX", ["regional", "chatty"], "currency then split with tip",
      "either order is valid (alts)"),

    # ------------------------------------------------------------------------------------ follow-ups, English
    O(I("multi_step", "en",
        "ugh, the bank's site rejected that one. apparently it's letters and numbers only, and it has to be "
        "exactly 12 long",
        history=[("user", "can you make me a strong 16 character password for my new online banking login"),
                 ("call", "password_generator", {"length": 16}),
                 ("assistant", "Here's a 16-character password: %9ga+vTSP@cqcdSS. It has about 97 bits of entropy.")],
        steps=[S("password_generator", {"length": 12, "symbols": False}, {"length": 12, "symbols": False})],
        auto_facts=False),
      "en", ["follow-up", "lowercase"], "password redo with new constraints",
      "the history's password fails a site rule"),

    O(I("multi_step", "en",
        "Honestly that's going to be way too short for this report. Double the work block and give me a proper "
        "breather after, like 15.",
        history=[("user", "Start a pomodoro for me, I need to get through this quarterly report"),
                 ("call", "focus_timer", {}),
                 ("assistant", "Focus for 25 minutes; I'll tell you when it's time for a 5 minute break.")],
        steps=[S("focus_timer", {"minutes": 50, "breakMinutes": 15}, {"minutes": 50, "breakMinutes": 15})],
        facts=[["50"], ["15"]]),
      "en", ["follow-up", "indirect"], "focus timer redo with doubled block",
      "focus_timer never used in OOD1; the new length is derived from the history's default"),

    O(I("multi_step", "en",
        "nice one. and the telly in the front room, can I throw a video onto it from my phone?",
        history=[("user", "is there a printer on this wifi? need to print a boarding pass"),
                 ("call", "find_printer", {}),
                 ("assistant", "Yes, Office Printer is on this Wi-Fi. Open the pass, tap Share, then Print and pick it.")],
        steps=[S("cast_targets", {}, {})],
        facts=[["Living Room"]]),
      "en", ["follow-up", "british", "casual"], "printer follow-up to cast targets",
      "find_printer and cast_targets never used in OOD1"),

    O(I("multi_step", "en",
        "Okay, and if they slip it another three weeks past that, what date does it actually land on?",
        history=[("user", "How long until February 14th? That's when we're meant to launch the app."),
                 ("call", "date_diff", {"from": "today", "to": "2027-02-14"}),
                 ("assistant", "It's 71 days until 2027-02-14, about 10 weeks, with 50 working days.")],
        steps=[S("date_diff", {"from": "2027-02-14", "add_days": 21}, {"from": "2027-02-14", "add_days": 21})],
        facts=[["2027-03-07", "7 March", "March 7", "7th of March", "March 7th"]]),
      "en", ["follow-up", "work"], "launch date slip",
      "date_diff from the history's date plus three weeks"),

    O(I("multi_step", "en",
        "Huh. And the year before, it'd gone from 1,100 up to that 1,200. Was that a bigger or smaller jump?",
        history=[("user", "My rent just went from 1,200 to 1,350 a month. What's that as a percentage increase?"),
                 ("call", "percentage_calc", {"mode": "change", "a": 1200, "b": 1350}),
                 ("assistant", "That's a 12.5% increase, from 1,200 to 1,350.")],
        steps=[S(["percentage_calc", "calculator_steps"], {"mode": "change", "a": 1100, "b": 1200},
                 {"mode": "change", "a": 1100, "b": 1200})],
        facts=[["9.09", "9,09", "9.1", "9,1"]]),
      "en", ["follow-up", "indirect"], "rent increase comparison",
      "the 1,200 is the history's starting rent"),

    # ------------------------------------------------------------------------------------ follow-ups, Spanish
    O(I("multi_step", "es",
        "Genial. Y ahora en inglés pa' la copia que va a la oficina de Londres",
        history=[("user", "¿Cómo se escribe 1.875 en letras? Es para el recibo de la fianza"),
                 ("call", "number_to_words", {"number": 1875, "language": "es"}),
                 ("assistant", "1.875 se escribe «mil ochocientos setenta y cinco».")],
        steps=[S("number_to_words", {"number": 1875, "language": "en"}, {"number": 1875, "language": "en"})],
        facts=[["one thousand eight hundred seventy-five", "one thousand eight hundred and seventy-five"]]),
      "es-ES", ["follow-up", "colloquial"], "amount in words, other language",
      "number_to_words never used in OOD1"),

    O(I("multi_step", "es",
        "uy no, está bien fuerte, me deslumbra. bájale a la mitad porfa",
        history=[("user", "préndeme la linterna que se me cayeron las llaves debajo del sillón"),
                 ("call", "flashlight", {}),
                 ("assistant", "Listo, la linterna está encendida al 100 %.")],
        steps=[S("flashlight", {"on": True, "level": 0.5}, {"on": [True, ABSENT], "level": 0.5})],
        facts=[["50"]]),
      "es-MX", ["follow-up", "lowercase", "regional"], "flashlight dim follow-up",
      "flashlight never used in OOD1"),

    O(I("multi_step", "es",
        "Bacano. ¿Y el año en que nos graduamos con los del colegio, el 2014?",
        history=[("user", "Quiero tatuarme el año de este viaje en números romanos, ¿cómo queda 2026?"),
                 ("call", "roman_numerals", {"value": "2026"}),
                 ("assistant", "2026 en números romanos es MMXXVI.")],
        steps=[S("roman_numerals", {"value": "2014"}, {"value": "2014"})],
        facts=[["MMXIV"]]),
      "es-CO", ["follow-up", "regional"], "roman numerals for a tattoo",
      "roman_numerals never used in OOD1"),

    O(I("multi_step", "es",
        "¿y escaleras? porque hoy me parece que subí un montón",
        history=[("user", "¿cuántos pasos llevo hoy? quiero ver si llego a la meta"),
                 ("call", "step_summary", {}),
                 ("assistant", "Llevás 6.200 pasos hoy (4,6 km), te faltan 1.800 para la meta de 8.000.")],
        steps=[S("floors_climbed", {}, {})],
        facts=[["4"]]),
      "es-AR", ["follow-up", "voseo", "lowercase"], "steps follow-up to floors",
      "step_summary and floors_climbed never used in OOD1"),

    O(I("multi_step", "es",
        "Mola, pero la web me pide mayúsculas y algún número. Hazme otra igual de larga que cumpla con eso.",
        history=[("user", "Necesito una contraseña tipo frase para el wifi del piso, de cuatro palabras"),
                 ("call", "passphrase_generator", {"words": 4}),
                 ("assistant", "Aquí tienes una de cuatro palabras: work-node-chef-canoe.")],
        steps=[S("passphrase_generator", {"words": 4, "capitalize": True, "add_number": True},
                 {"words": 4, "capitalize": True, "add_number": True})],
        auto_facts=False),
      "es-ES", ["follow-up", "colloquial"], "passphrase redo with new rules",
      "passphrase_generator never used in OOD1"),
]
