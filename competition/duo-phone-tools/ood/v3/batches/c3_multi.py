from ood_lib import I, S, O

WRITER = "claude-opus-5-5"
DATE = "2026-12-10"

GUARDIAN = "https://www.theguardian.com/world/2026/dec/04/story?utm_source=newsletter&utm_medium=email&fbclid=IwAR0xQ7"

ITEMS = [
    # ------------------------------------------------------------------ chains in one turn, English
    O(I("multi_step", "en",
        "I've got a photo of my Mercadona receipt from last night in my camera roll. Can you pull the text off it and "
        "tell me what percentage of the total the avocados were? Trying to figure out if my guac habit is getting out of hand",
        steps=[S("photo_text_extract", {}, {}),
               S(["percentage_calc", "calculator_steps"], {"mode": "what", "a": 3.30, "b": 12.40}, {"a": 3.3, "b": 12.4})],
        fixtures={"@pick": "receipt"}, auto_facts=False, facts=[["26.6", "26,6", "26.61", "26,61", "27%", "27 %"]]),
      "en", ["chatty", "indirect"], "receipt photo line share of total",
      "photo text then a share-of-total percentage using two numbers from the photo"),

    O(I("multi_step", "en",
        "anyone in my contacts have a birthday coming up in the next 7 days? whoever's first, block 9pm that night in "
        "my calendar for a dinner with them",
        steps=[S("birthday_reminders", {"days": 7}, {}),
               S("add_event_quick", {"title": "Dinner with Pedro Gómez", "start": "2026-12-06T21:00"},
                 {"title": "pedro", "start": {"re": r"2026-12-06.21:00"}})],
        auto_facts=False, facts=[["Pedro"], ["21:00", "9pm", "9 pm", "9:00", "9 p.m"]]),
      "en", ["terse", "no-caps"], "next birthday then dinner event",
      "the event's person and date come from the birthday result"),

    O(I("multi_step", "en",
        "My cousin is crashing right next to wherever I spent last night, it should be in my location history. Could "
        "you find a coffee spot roughly halfway between here and there, and then set me a leave alert so I get there "
        "by noon? I'll drive.",
        steps=[S("visit_timeline", {}, {}),
               S("meet_halfway", {"place": "Calle de Alcalá 100"}, {"place": ["alcala 100", "alcalá 100"]}),
               S("leave_by_alert", {"place": "Café Comercial", "arriveBy": "12:00"},
                 {"place": ["comercial", "bilbao"], "arriveBy": {"re": r"12:00|^12$"},
                  "transport": ["automobile", {"absent": True}]})],
        auto_facts=False, facts=[["Café Comercial", "Cafe Comercial"], ["11:44"]]),
      "en", ["chatty", "indirect"], "overnight place to halfway cafe to leave alert",
      "three calls: visit history gives the place, the halfway result gives the destination"),

    O(I("multi_step", "en",
        "my dad is across the room trying to get his laptop online. can you scan the sticker on the bottom of the router "
        "with the camera and then have the phone read the network name and password out loud so he can type it in",
        steps=[S("scan_to_text", {}, {}),
               S("read_aloud", {"text": "Network: Casa. Password: secret123"}, {"text": ["secret123", {"absent": True}]})],
        fixtures={"@scan": "wifi"}, auto_facts=False),
      "en", ["chatty", "voice-dictation"], "router sticker scan read aloud",
      "camera text then speech of the scanned password (clipboard or explicit text)"),

    O(I("multi_step", "en",
        "There's a QR code on this gift voucher and I saved a pic of it. Can you read it off the photo and work out how "
        "many days I have left before it expires?",
        steps=[S("photo_qr_read", {}, {}),
               S("date_diff", {"from": "today", "to": "2027-03-14"}, {"to": "2027-03-14"})],
        fixtures={"@codes": "VALID UNTIL 2027-03-14"}, auto_facts=False, facts=[["99"]]),
      "en", ["indirect"], "voucher QR expiry countdown",
      "QR text holds a date that feeds a date difference"),

    O(I("multi_step", "en",
        "Back in Ohio my commute was 12 miles each way, and the new one here is 15 km. Run the numbers for me: how much "
        "shorter is it now, in percent?",
        steps=[S("unit_convert", {"value": 12, "from": "mi", "to": "km"}, {"value": [12, 15]}),
               S(["percentage_calc", "calculator_steps"], {"mode": "change", "a": 19.3121, "b": 15}, {})],
        alts=[[S("unit_convert", {"value": 15, "from": "km", "to": "mi"}, {"value": [12, 15]}),
               S(["percentage_calc", "calculator_steps"], {"mode": "change", "a": 12, "b": 9.3206}, {})]],
        auto_facts=False, facts=[["22.3", "22,3", "22.32", "22,32", "22%", "22 %"]]),
      "en", ["chatty"], "commute shrink across units",
      "unit conversion feeding a percent change"),

    O(I("multi_step", "en",
        'Could you generate a fresh UUID, drop it in as the id in this config, and give me the whole thing pretty-printed? '
        '{"device":"kiosk-3","site":"Sol","id":""}',
        steps=[S("uuid_generator", {}, {}),
               S("json_format", {"text": '{"device":"kiosk-3","site":"Sol","id":"0e85ee29-e0ea-4b8a-a606-90dcbab2e2ca"}'},
                 {"text": {"re": r"(?s)kiosk-3.*[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"},
                  "mode": ["pretty", {"absent": True}]})],
        auto_facts=False, facts=[["kiosk-3"]]),
      "en", ["formal", "code"], "uuid into a json config",
      "random id inserted into user JSON, then formatted"),

    # ------------------------------------------------------------------ chains in one turn, Spanish
    O(I("multi_step", "es",
        "Oye, mira lo que he hecho en las últimas 24 horas y dime qué porcentaje de los minutos activos ha sido en bici, "
        "que quiero saber si de verdad estoy usando la bici que me compré",
        steps=[S("activity_breakdown", {}, {"hours": [24, {"absent": True}]}),
               S(["percentage_calc", "calculator_steps"], {"mode": "what", "a": 18, "b": 70}, {"a": 18, "b": 70})],
        auto_facts=False, facts=[["25.7", "25,7", "25.71", "25,71", "26%", "26 %"]]),
      "es-ES", ["chatty"], "cycling share of active minutes",
      "activity minutes feeding a share percentage"),

    O(I("multi_step", "es",
        "Ahorita pasé el celular por una etiqueta NFC que estaba pegada en la puerta del depa, léela y dime de quién es "
        "el número que trae, a ver si lo tengo guardado",
        steps=[S("nfc_read_tag", {}, {}),
               S("whose_number", {"number": "+34633444555"}, {"number": {"re": r"633.?444.?555"}})],
        fixtures={"@tag": "tel:+34633444555"}, auto_facts=False, facts=[["Pedro"]]),
      "es-MX", ["chatty"], "NFC tag phone number to contact",
      "tag record is a tel: number fed to a contact lookup"),

    O(I("multi_step", "es",
        "che, copié una dirección en el portapapeles, fijate cuánto tardo en auto hasta ahí y poneme una alarma de "
        "cuándo salir para llegar a las 4 de la tarde",
        steps=[S("clipboard_place_eta", {}, {"transport": ["automobile", "car", "auto", {"absent": True}]}),
               S("leave_by_alert", {"place": "Museo del Prado", "arriveBy": "16:00"},
                 {"place": ["prado", "ruiz de alarc"], "arriveBy": {"re": r"16:00|^16$"},
                  "transport": ["automobile", {"absent": True}]})],
        fixtures={"@clipboard": "Museo del Prado, Calle de Ruiz de Alarcón 23"}, auto_facts=False,
        facts=[["Prado"], ["15:45"]]),
      "es-AR", ["voseo", "no-caps"], "clipboard address eta then leave alert",
      "destination only known from the clipboard result"),

    O(I("multi_step", "es",
        "Parce, tengo una foto del QR que viene en el manual de marca del cliente, ahí está el color principal. "
        "Léemelo y regálame ese color en RGB y HSL",
        steps=[S("photo_qr_read", {}, {}),
               S("color_convert", {"color": "#2E8B57"}, {"color": {"re": r"2e8b57"}})],
        fixtures={"@codes": "#2E8B57"}, auto_facts=False, facts=[["139"], ["146"]]),
      "es-CO", ["slang"], "brand QR color to rgb/hsl",
      "QR text is a hex color fed to a converter"),

    O(I("multi_step", "es",
        "Tío, te dicto lo que pone el cartel de la farola: \"Mercadillo navideño, 12/12/2026 17:00, Plaza Mayor\". "
        "Apúntamelo en el calendario y ponme también un aviso para salir a tiempo ese día, que iré andando.",
        steps=[S(["scan_event_to_calendar", "add_event_quick"],
                 {"text": "Mercadillo navideño\n12/12/2026 17:00\nPlaza Mayor"},
                 {"text": "mercadillo", "title": "mercadillo"}),
               S("leave_by_alert", {"place": "Plaza Mayor", "arriveBy": "2026-12-12T17:00", "transport": "walking"},
                 {"place": "plaza mayor", "arriveBy": {"re": r"17:00"}, "transport": "walking"})],
        auto_facts=False, facts=[["Plaza Mayor"], ["16:42"]]),
      "es-ES", ["voice-dictation"], "dictated poster to calendar then walking leave alert",
      "event from dictated text, then a leave alert for a future date on foot"),

    O(I("multi_step", "es",
        "Cachai que en Santiago vivo a unos 570 metros sobre el mar? Fíjate a qué altura estoy acá en Madrid y dime en "
        "qué porcentaje es más alto que mi casa",
        steps=[S("elevation_here", {}, {}),
               S(["percentage_calc", "calculator_steps"], {"mode": "change", "a": 570, "b": 657}, {})],
        auto_facts=False, facts=[["657"], ["15.3", "15,3", "15.26", "15,26", "15%", "15 %"]]),
      "es-CL", ["slang", "chatty"], "altitude vs hometown percent",
      "measured altitude feeding a percent change"),

    O(I("multi_step", "es",
        "Oye, me dejaron un número apuntado en un papelito, el 699 555 010. ¿De quién es? Si lo tengo en mis contactos, "
        "agéndame un café con esa persona el lunes a las 9 de la mañana.",
        steps=[S("whose_number", {"number": "699 555 010"}, {"number": {"re": r"699.?555.?010"}}),
               S("add_event_quick", {"title": "Café con Javier López", "start": "2026-12-07T09:00"},
                 {"title": "javier", "start": {"re": r"2026-12-07.09:00"}})],
        auto_facts=False, facts=[["Javier"]]),
      "es-PE", ["polite"], "unknown number then coffee event",
      "contact found by number names the event; date is next Monday"),

    O(I("multi_step", "es",
        "Oye, tengo un screenshot del QR que viene en la caja de las cookies, it has the baking instructions. Léelo y "
        "pásame la temperatura a Celsius porque mi horno no tiene Fahrenheit",
        steps=[S("photo_qr_read", {}, {}),
               S("unit_convert", {"value": 375, "from": "°F", "to": "°C"}, {"value": 375, "from": {"re": "f"}, "to": {"re": "c"}})],
        fixtures={"@codes": "Bake at 375°F for 25 min"}, auto_facts=False, facts=[["190", "191"]]),
      "es-US", ["code-switching"], "cookie box QR oven temp to celsius",
      "QR text holds a Fahrenheit temperature fed to unit conversion"),

    # ------------------------------------------------------------------ follow-ups after a history, English
    O(I("multi_step", "en",
        "ok and my sister? she moved out to Phoenix last year",
        steps=[S(["trip_local_time", "timezone_convert"], {"homeZone": "America/Phoenix"},
                 {"homeZone": {"re": "phoenix"}, "to": {"re": "phoenix|arizona"}})],
        history=[("user", "Landed in Madrid yesterday and my brain is still on New York time. How far apart are we right now?"),
                 ("call", "trip_local_time", {"homeZone": "America/New_York"}),
                 ("assistant", "It's 10:30 here in Madrid, 6 hours ahead of New York, where it's 4:30 in the morning.")],
        auto_facts=False, facts=[["2:30", "02:30"]]),
      "en", ["terse", "indirect"], "home time redo for another person's city",
      "follow-up swaps the home zone through a relative ('my sister')"),

    O(I("multi_step", "en",
        "perfect. now I need four more like that for the other test rigs, all caps this time, our database is picky",
        steps=[S("uuid_generator", {"count": 4, "uppercase": True}, {"count": 4, "uppercase": True})],
        history=[("user", "can you give me a UUID? setting up a test device"),
                 ("call", "uuid_generator", {}),
                 ("assistant", "Here's one: 0e85ee29-e0ea-4b8a-a606-90dcbab2e2ca")],
        auto_facts=False),
      "en", ["chatty"], "uuid batch redo uppercase",
      "count and case change from a single earlier id"),

    O(I("multi_step", "en",
        "Cool. Anything on there I could throw a video onto instead? Want to show everyone the wedding clips on a big screen.",
        steps=[S(["cast_targets", "nearby_devices"], {}, {})],
        history=[("user", "Is there a printer on this Wi-Fi? I'm at my in-laws'"),
                 ("call", "find_printer", {}),
                 ("assistant", "Yes, there's one: Office Printer. To print, open what you want, tap Share, then Print, and pick it.")],
        auto_facts=False, facts=[["Living Room"]]),
      "en", ["indirect", "chatty"], "printer search follow-up to cast targets",
      "'on there' points back to the same Wi-Fi network"),

    O(I("multi_step", "en",
        "lol she doesn't drink coffee at all. somewhere for tapas instead?",
        steps=[S("meet_halfway", {"place": "Calle de Fuencarral 70", "what": "tapas"},
                 {"place": "fuencarral", "what": "tapas"})],
        history=[("user", "My friend Irene is at Calle de Fuencarral 70. Where could we meet halfway?"),
                 ("call", "meet_halfway", {"place": "Calle de Fuencarral 70"}),
                 ("assistant", "Halfway between you and Calle de Fuencarral 70 there's Café Comercial, at Glorieta de Bilbao 7.")],
        auto_facts=False, facts=[["Gran Vía 28", "Gran Via 28"]]),
      "en", ["slang", "terse"], "halfway redo with a different kind of place",
      "keeps the friend's address from the history, changes only what to look for"),

    O(I("multi_step", "en",
        "nice, go ahead and open the tidy version",
        steps=[S("open_deep_link", {"url": "https://www.theguardian.com/world/2026/dec/04/story"},
                 {"url": {"re": r"^https://www\.theguardian\.com/world/2026/dec/04/story/?$"}})],
        history=[("user", "strip the tracking junk off this before I send it to my group chat: " + GUARDIAN),
                 ("call", "url_clean", {"url": GUARDIAN}),
                 ("assistant", "Here it is without the tracking tags: https://www.theguardian.com/world/2026/dec/04/story (I removed 3 of them).")],
        auto_facts=False, facts=[["open", "Open"]]),
      "en", ["terse", "indirect"], "open the cleaned link from before",
      "the URL to open is only in the history, and must be the cleaned one"),

    # ------------------------------------------------------------------ follow-ups after a history, Spanish
    O(I("multi_step", "es",
        "Oye, mejor cámbialo a metro, que con el lío que hay en el centro no pienso coger el coche",
        steps=[S("leave_by_alert", {"place": "Museo del Prado", "arriveBy": "16:00", "transport": "transit"},
                 {"place": "prado", "arriveBy": {"re": r"16:00|^16$"}, "transport": "transit"})],
        history=[("user", "Avísame cuándo tengo que salir para llegar al Museo del Prado a las cuatro"),
                 ("call", "leave_by_alert", {"place": "Museo del Prado", "arriveBy": "16:00"}),
                 ("assistant", "Sal a las 15:45 hacia el Museo del Prado (5 min en coche, con 10 min de margen). Te aviso a esa hora.")],
        auto_facts=False, facts=[["15:44"]]),
      "es-ES", ["chatty"], "leave alert redo by metro",
      "same destination and time from the history, only the transport changes"),

    O(I("multi_step", "es",
        "Órale, pero que cuente como batería baja cualquier cosa debajo del 50, y que se fije en las próximas 12 horas, "
        "que hoy ando todo el día fuera",
        steps=[S("charge_before_you_go", {"hours": 12, "below": 50}, {"hours": 12, "below": 50})],
        history=[("user", "¿Me alcanza la pila para lo que tengo hoy o la cargo antes de salir?"),
                 ("call", "charge_before_you_go", {}),
                 ("assistant", "Tu iPhone está al 18%. Te recordaré cargarlo antes de Lunch with Laura.")],
        auto_facts=False, facts=[["18"]]),
      "es-MX", ["chatty", "slang"], "charge check redo with custom threshold",
      "both numeric options changed in a follow-up"),

    O(I("multi_step", "es",
        "¿Y si la meta fuera la de 10 mil que me pidió la cardióloga? ¿Cuánto me faltaría?",
        steps=[S("step_summary", {"goal": 10000}, {"goal": 10000})],
        history=[("user", "¿cómo voy de pasos hoy?"),
                 ("call", "step_summary", {}),
                 ("assistant", "Llevás 6.200 pasos hoy (4,6 km), te faltan 1.800 para tu meta de 8.000. Tu promedio diario esta semana es de 8.775.")],
        auto_facts=False, facts=[["3.800", "3800", "3,800"]]),
      "es-AR", ["indirect"], "step check redo with doctor's goal",
      "goal from a third person, previous goal implied"),

    O(I("multi_step", "es",
        "Listo parce. ¿Y esa misma hora cuánto sería en Lima y en Ciudad de México? Es que la reunión es con los tres equipos",
        steps=[S("timezone_convert", {"time": "15:00", "to": "Lima, Mexico City"},
                 {"time": {"re": r"15|3"}, "to": {"re": r"lima.*m.xico|m.xico.*lima"}})],
        history=[("user", "Si aquí son las 3 de la tarde, ¿qué hora es en Bogotá?"),
                 ("call", "timezone_convert", {"time": "15:00", "to": "Bogotá"}),
                 ("assistant", "Las 15:00 en Madrid son las 9:00 en Bogotá.")],
        auto_facts=False, facts=[["09:00", "9:00", "9 de la mañana", "9 am"], ["08:00", "8:00", "8 de la mañana", "8 am"]]),
      "es-CO", ["slang", "chatty"], "time conversion follow-up to two more cities",
      "'esa misma hora' carries the time from the history"),
]
