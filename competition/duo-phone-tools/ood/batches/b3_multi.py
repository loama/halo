"""OOD batch b3: multi_step, chains in one turn and follow-ups after a history (EVAL ONLY: never put these items in a
training file)."""
from ood_lib import I, O, S

WRITER = "claude-opus-5-5"
DATE = "2026-12-09"

HOSTAL_B64 = "Q2hlY2tvdXQgMTI6MDAgwrcgRGVzYXl1bm8gNy0xMCDCtyBXaUZpOiBIb3N0YWxPbGl2byAvIHBhc3Mgb2xpdm8yMDI2"
VPN_JSON = '{"vpn":"vpn.lacasona.mx","port":1194,"proto":"udp"}'
SHOE_B64 = "aHR0cHM6Ly90aWVuZGEuZXhhbXBsZS5jbC96YXBhdGlsbGFzP3V0bV9zb3VyY2U9aWcmdXRtX2NhbXBhaWduPWN5YmVyJnRhbGxhPTQy"
EXPENSES = ('{"log":[{"merchant":"Carrefour Express","date":"2026-11-08","total":23.6,"currency":"EUR"},'
            '{"merchant":"Farmacia Sol","date":"2026-11-20","total":9.85,"currency":"EUR"},'
            '{"merchant":"Carrefour Express","date":"2026-11-27","total":41.2,"currency":"EUR"}]}')
SCHEDULE_CSV = "Lunes,Química,8:00\nMartes,Cálculo,10:00\nJueves,Física,9:00"

ITEMS = [
    # ------------------------------------------------------------------ chains: two or three calls in one turn
    O(I("multi_step", "en",
        "the hostel left a QR code taped to the desk and my camera app just shows a long string of gibberish. "
        "can you scan it and, if it's base64 like I suspect, decode it? I think the wifi password is in there",
        steps=[S("qr_scan", {}, {}),
               S("base64_codec", {"text": HOSTAL_B64, "mode": "decode"}, {"text": "Q2hlY2tvdXQ", "mode": "decode"})],
        fixtures={"@codes": HOSTAL_B64}, auto_facts=False, facts=[["olivo2026"]]),
      "en", ["chatty", "indirect"], "scan QR then decode base64", "QR holds base64 text, decode its content"),

    O(I("multi_step", "es",
        "el de sistemas me mandó una captura con un QR y dice que ahí viene la config de la VPN en json, "
        "¿me lo lees desde la foto y me lo acomodas bonito para que se entienda? porfa",
        steps=[S("photo_qr_read", {}, {}),
               S("json_format", {"text": VPN_JSON}, {"text": "vpn.lacasona.mx", "mode": [{"absent": True}, "pretty"]})],
        fixtures={"@codes": VPN_JSON}, auto_facts=False, facts=[["vpn.lacasona.mx"], ["1194"]]),
      "es-MX", ["chatty", "polite"], "photo QR then pretty-print JSON", "QR in a screenshot holds JSON"),

    O(I("multi_step", "en",
        "Could you scan my boarding pass? My mum is meeting me at Heathrow and keeps getting confused by the time "
        "difference, so I'd like to tell her what time boarding starts in London time.",
        steps=[S("boarding_pass_scan", {}, {}),
               S("timezone_convert", {"time": "14:05", "from": "Madrid", "to": "London"},
                 {"time": {"re": r"14[:.]?05|2[:.]05"}, "to": ["london", "londres", "lhr"]})],
        fixtures={"@scan": "flight"}, auto_facts=False, facts=[["13:05", "1:05"]]),
      "en", ["polite", "long-context"], "boarding pass then time zone", "the scanned boarding time feeds a time-zone call"),

    O(I("multi_step", "es",
        "Tío, estoy aquí con un colega de Texas que no se aclara con los metros. ¿A qué altura estamos ahora mismo? "
        "Y pásaselo a pies, que si no no se entera.",
        steps=[S("elevation_here", {}, {}),
               S("unit_convert", {"value": 657, "from": "m", "to": "ft"},
                 {"value": 657, "from": {"re": r"^\s*m"}, "to": {"re": r"ft|feet|foot|pie"}})],
        auto_facts=False, facts=[["657"], ["2155", "2.155", "2,155", "2156", "2.156", "2,156"]]),
      "es-ES", ["chatty", "slang"], "altitude then unit conversion", "altitude result converted to feet"),

    O(I("multi_step", "en",
        "the designer handed me this green as hsl(150, 60%, 40%) but our css linter only takes hex. what's the hex, "
        "and would white button text on it pass AA?",
        steps=[S("color_convert", {"color": "hsl(150, 60%, 40%)"}, {"color": "150"}),
               S("contrast_check", {"foreground": "#FFFFFF", "background": "#29A366"},
                 {"foreground": {"re": r"(?i)fff|white|255"}, "background": {"re": r"(?i)29a366|150"}})],
        unordered=True, auto_facts=False, facts=[["29A366"], ["3.22", "3,22"]]),
      "en", ["developer", "terse"], "color convert then contrast", "hsl to hex plus a WCAG check on the result"),

    O(I("multi_step", "es",
        "che, fijate cuántos pasos vengo haciendo por día esta semana y poneme el aviso para salir a caminar "
        "usando como meta el promedio que te dé, no los 8000 de siempre",
        steps=[S("weekly_activity", {}, {}),
               S("move_reminder", {"goal": 8407}, {"goal": 8407})],
        auto_facts=False),
      "es-AR", ["voseo", "chatty"], "weekly steps then move nudge", "the weekly average becomes the goal argument"),

    O(I("multi_step", "es",
        "Parce, estoy mirando un crédito de 120 millones de pesos al 12% anual y no sé si cogerlo a 15 o a 20 años. "
        "¿Me regalas la cuota mensual de cada opción para compararlas?",
        steps=[S("loan_calculator", {"principal": 120000000, "annual_rate": 12, "years": 15},
                 {"principal": 120000000, "annual_rate": 12, "years": 15}),
               S("loan_calculator", {"principal": 120000000, "annual_rate": 12, "years": 20},
                 {"principal": 120000000, "annual_rate": 12, "years": 20})],
        unordered=True, auto_facts=False,
        facts=[["1321303", "1.321.303", "1,321,303", "1 321 303"]]),
      "es-CO", ["colloquial", "comparison"], "compare two loan terms", "same tool twice with different terms"),

    O(I("multi_step", "es",
        "Anoche me quedé a dormir en casa de mi prima y no me acuerdo de la dirección, solo que era por Alcalá. "
        "¿Lo tienes en el registro de sitios del móvil? Y si es así, ¿cuánto tardo andando desde aquí?",
        steps=[S("visit_timeline", {}, {}),
               S("walk_time_to", {"place": "Calle de Alcalá 100"}, {"place": {"re": r"(?i)alcal[aá]\s*,?\s*100|alcal[aá] 100"}})],
        auto_facts=False, facts=[["Alcalá 100", "Alcala 100"], ["45 min"]]),
      "es-ES", ["chatty", "indirect"], "visit timeline then walk time", "a past visit's address feeds the walk time"),

    O(I("multi_step", "en",
        "quick sanity check before I go digging, am I actually on wifi right now and not cellular? and if I am, "
        "is the raspberry pi showing up on the network",
        steps=[S("network_check_iphone", {}, {}),
               S("home_servers", {}, {})],
        auto_facts=False, facts=[["wi-fi", "wifi"], ["raspberrypi", "raspberry pi"]]),
      "en", ["run-on", "developer"], "network check then home servers", "second scan only makes sense on Wi-Fi"),

    O(I("multi_step", "es",
        "oye me dieron una business card en el meetup, escanéala y checa si ese número ya lo tengo en mis contactos, "
        "no quiero guardarlo dos veces",
        steps=[S("scan_to_text", {}, {}),
               S("whose_number", {"number": "+34 612 345 678"}, {"number": {"re": r"612\s?345\s?678"}})],
        fixtures={"@scan": "card"}, offer=["scan_business_card"], auto_facts=False, facts=[["Bea Ruiz"]]),
      "es-US", ["spanglish", "chatty"], "scan text then reverse lookup", "scanned card's number looked up, no save"),

    O(I("multi_step", "en",
        "the taxi driver doesn't really speak English and I'm butchering the street name. can you grab the address "
        "where I'm standing and have the phone say it out loud for him",
        steps=[S("copy_my_address", {}, {}),
               S("read_aloud", {}, {"text": [{"absent": True}, "sol"]})],
        auto_facts=False),
      "en", ["chatty", "travel"], "copy address then read aloud", "clipboard handed from one tool to the next"),

    O(I("multi_step", "es",
        "Oye, me llegó por wsp este link de unas zapatillas pero viene todo codificado, cachai, algo como " + SHOE_B64
        + " ... ¿me lo decodificai y le sacai toda la basura de rastreo antes de mandárselo a mi hermana?",
        steps=[S("base64_codec", {"text": SHOE_B64, "mode": "decode"}, {"text": "aHR0cHM6Ly90aWVuZGE", "mode": "decode"}),
               S("url_clean", {"url": "https://tienda.example.cl/zapatillas?utm_source=ig&utm_campaign=cyber&talla=42"},
                 {"url": "tienda.example.cl"})],
        auto_facts=False, facts=[["tienda.example.cl/zapatillas?talla=42"]]),
      "es-CL", ["slang", "chatty"], "base64 decode then url clean", "decoded link has tracking tags"),

    O(I("multi_step", "es",
        "Le tomé foto al ticket del súper que hicimos los tres del depa, ¿me lo lees de la foto y me dices cuánto "
        "le toca a cada uno? Sin propina ni nada, es el súper nomás.",
        steps=[S("photo_text_extract", {}, {}),
               S("tip_split", {"bill": 12.4, "tip_percent": 0, "people": 3},
                 {"bill": 12.4, "tip_percent": 0, "people": 3})],
        alts=[[S("photo_text_extract", {}, {}),
               S("calculator_steps", {"expression": "12.40/3"}, {"expression": {"re": r"12[.,]4"}})]],
        fixtures={"@pick": "receipt"}, auto_facts=False, facts=[["4.13", "4,13"]]),
      "es-PE", ["chatty"], "photo text then split bill", "total read from a photo, split with no tip"),

    O(I("multi_step", "en",
        "someone stuck a flyer under my door with just a QR code on it, no name. scan it and if it turns out to be "
        "a phone number tell me whether it's anyone I actually know",
        steps=[S("qr_scan", {}, {}),
               S("whose_number", {"number": "+34914000222"}, {"number": {"re": r"914\s?000\s?222"}})],
        fixtures={"@codes": "tel:+34914000222"}, auto_facts=False, facts=[["Sánchez", "Sanchez"]]),
      "en", ["chatty", "conditional"], "QR then reverse lookup", "QR holds a tel: link"),

    # ------------------------------------------------------------------ follow-ups after a history
    O(I("multi_step", "en",
        "ouch, that's more than my rent. and if I managed to haggle the bank down by half a point?",
        history=[("user", "what would I be paying a month on a 250k mortgage at 3.9% over 30 years?"),
                 ("call", "loan_calculator", {"principal": 250000, "annual_rate": 3.9, "years": 30}),
                 ("assistant", "About 1,179.17 a month for 360 months, with 174,501.38 in total interest.")],
        steps=[S("loan_calculator", {"principal": 250000, "annual_rate": 3.4, "years": 30},
                 {"principal": 250000, "annual_rate": 3.4, "years": 30})],
        auto_facts=False, facts=[["1108.70", "1,108.70", "1108.7", "1.108,70", "1109"]]),
      "en", ["indirect", "chatty"], "loan follow-up with a lower rate", "the new rate is relative to the earlier one"),

    O(I("multi_step", "en",
        "ok and if we put white lettering on top of that for the signup button, is it readable enough?",
        history=[("user", "the client's brand orange is #E4572E, can you give me the rgb values?"),
                 ("call", "color_convert", {"color": "#E4572E"}),
                 ("assistant", "#E4572E is rgb(228, 87, 46), which is hsl(14, 77%, 54%).")],
        steps=[S("contrast_check", {"foreground": "#FFFFFF", "background": "#E4572E"},
                 {"foreground": {"re": r"(?i)fff|white|255"}, "background": {"re": r"(?i)e4572e|228"}})],
        auto_facts=False, facts=[["3.68", "3,68"]]),
      "en", ["indirect", "developer"], "color follow-up to contrast", "'that' is the color from the history"),

    O(I("multi_step", "en",
        "oh right, isn't his birthday around now? set me reminders for whatever birthdays are coming up in the next week",
        history=[("user", "got a missed call from 633 444 555, who's that"),
                 ("call", "whose_number", {"number": "633 444 555"}),
                 ("assistant", "633 444 555 is Pedro Gómez.")],
        steps=[S("birthday_reminders", {"days": 7}, {"days": 7})],
        auto_facts=False, facts=[["Pedro"]]),
      "en", ["indirect", "terse"], "contact lookup then birthdays", "the person from the history is named only by 'his'"),

    O(I("multi_step", "en",
        "Great, those are the ones I knew about. Is the Hue bridge on there too, or does that count as something else? "
        "I'm trying to get the living room lights into the Home app.",
        history=[("user", "what servers can you see on my home network? looking for the NAS"),
                 ("call", "home_servers", {}),
                 ("assistant", "On this Wi-Fi I can see the NAS (file sharing), raspberrypi (SSH) and the Router's web page.")],
        steps=[S(["smart_home_hubs", "nearby_devices"], {}, {})],
        auto_facts=False, facts=[["Hue Bridge", "Hue"]]),
      "en", ["polite", "indirect"], "home servers follow-up to hubs", "'on there' is the network scanned before"),

    O(I("multi_step", "en",
        "my lead says it's going to be a css class name now, not a python variable. redo it",
        history=[("user", "snake case for: monthly revenue report"),
                 ("call", "case_convert", {"text": "monthly revenue report", "to": "snake"}),
                 ("assistant", "monthly_revenue_report")],
        steps=[S("case_convert", {"text": "monthly revenue report", "to": "kebab"},
                 {"text": {"re": r"(?i)monthly.revenue.report"}, "to": "kebab"})],
        auto_facts=False, facts=[["monthly-revenue-report"]]),
      "en", ["terse", "developer"], "case convert follow-up", "target case implied by 'css class name'"),

    O(I("multi_step", "en",
        "nice. while we're at it, what did last month come to altogether? I have a feeling I overdid it at Carrefour",
        history=[("user", "log this grocery receipt for me"),
                 ("call", "receipt_to_expense", {}),
                 ("assistant", "Saved 12.40 EUR at MERCADONA on 2026-12-04. That's your first expense this month.")],
        steps=[S("receipt_to_expense", {"action": "summary", "month": "2026-11"},
                 {"action": "summary", "month": {"re": r"2026-11"}})],
        fixtures={"@store.receipt_to_expense": EXPENSES}, auto_facts=False,
        facts=[["74.65", "74,65"], ["64.80", "64,80", "64.8", "64,8"]]),
      "en", ["chatty", "indirect"], "expense log follow-up summary", "'last month' resolves to 2026-11"),

    O(I("multi_step", "es",
        "Vale, poca cosa. ¿Y el pulso en reposo de esos mismos días cómo ha ido? Lo noto más acelerado.",
        history=[("user", "¿Qué tal he dormido esta semana?"),
                 ("call", "sleep_summary", {}),
                 ("assistant", "En 7 noches dormiste 7,0 h de media; la más corta fue de 5,9 h el 2 de diciembre.")],
        steps=[S("resting_heart_trend", {"days": 7}, {"days": [{"absent": True}, 7]})],
        auto_facts=False, facts=[["59"]]),
      "es-ES", ["indirect", "chatty"], "sleep follow-up to resting heart", "'esos mismos días' carries the 7-day window"),

    O(I("multi_step", "es",
        "ay no, ahorita me di cuenta que la primera fila no es encabezado, también es una clase. ¿me la rehaces?",
        history=[("user", "pásame esto a tabla markdown pa mis apuntes:\n" + SCHEDULE_CSV),
                 ("call", "markdown_table", {"text": SCHEDULE_CSV}),
                 ("assistant", "| Lunes | Química | 8:00 |\n| --- | --- | --- |\n| Martes | Cálculo | 10:00 |\n| Jueves | Física | 9:00 |")],
        steps=[S("markdown_table", {"text": SCHEDULE_CSV, "header": False},
                 {"text": "lunes", "header": False})],
        auto_facts=False, facts=[["Lunes"], ["Jueves"]]),
      "es-MX", ["colloquial", "correction"], "markdown table redo without header", "the fix is a flag on the earlier input"),

    O(I("multi_step", "es",
        "che, la API me lo rebota, dice que lo quiere en la variante que se puede meter en una URL sin escapar nada",
        history=[("user", "pasame a base64 esto: dev:mañana>?"),
                 ("call", "base64_codec", {"text": "dev:mañana>?"}),
                 ("assistant", "En Base64 queda: ZGV2Om1hw7FhbmE+Pw==")],
        steps=[S("base64_codec", {"text": "dev:mañana>?", "url_safe": True},
                 {"text": "dev:mañana>?", "url_safe": True, "mode": [{"absent": True}, "encode"]})],
        auto_facts=False, facts=[["ZGV2Om1hw7FhbmE-Pw"]]),
      "es-AR", ["voseo", "developer"], "base64 follow-up url-safe", "the variant is described, not named"),

    O(I("multi_step", "es",
        "Uy, sí que es tarde allá. ¿Y si la llamo a las 8 de la noche de aquí, qué hora le cae a mi mamá?",
        history=[("user", "parce, ¿qué hora es aquí y cuánto le llevo a Bogotá?"),
                 ("call", "trip_local_time", {"homeZone": "America/Bogota"}),
                 ("assistant", "Aquí son las 10:30 y vas 6 horas por delante de Bogotá, donde son las 04:30.")],
        steps=[S("timezone_convert", {"time": "20:00", "to": "Bogotá"},
                 {"time": {"re": r"20[:.]?00|8\s*(pm|p\.m)|^20$|^8$"}, "to": {"re": r"(?i)bogot|america/bogota"}})],
        auto_facts=False, facts=[["14:00", "2:00", "2 de la tarde", "2 pm", "2pm", "2 p. m."]]),
      "es-CO", ["indirect", "colloquial"], "local time follow-up conversion", "'allá' is Bogotá from the history"),
]
