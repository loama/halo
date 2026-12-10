from ood_lib import I, S, O  # noqa: F401

WRITER = "claude-opus-5-5"
DATE = "2026-12-10"


def N(lang, user, offer):
    return I("no_tool", lang, user, kind="no_tool", offer=offer)


ITEMS = [
    # ------------------------------------------------------------------ English
    O(N("en", "Not asking for my own reading, I'm just curious: how can a phone know your altitude or how many floors "
              "you climbed when it's indoors with no view of the sky? Is it the GPS doing that?",
        ["elevation_here", "floors_climbed"]),
      "en", ["indirect", "curious"], "how a phone barometer measures altitude", "sensor concept with altitude tools offered"),
    O(N("en", "whats the actual difference between resting heart rate and HRV? my running club keeps arguing about "
              "which one matters more for recovery",
        ["resting_heart_trend", "sleep_summary"]),
      "en", ["chatty", "no-caps"], "resting heart rate vs HRV explained", "health concept, health tools offered"),
    O(N("en", "Why does the speed on GPS apps jump around so much when I'm walking slowly, like 3 then 7 then 2 km/h? "
              "Just wondering how that works in general.",
        ["speed_now", "elevation_here"]),
      "en", ["indirect"], "why GPS speed is jumpy at low speeds", "speed_now is tempting"),
    O(N("en", "Random trivia question while I stretch: why is a marathon 26.2 miles and not a round number? Who decided "
              "that?",
        ["unit_convert", "step_summary"]),
      "en", ["chatty"], "history of the marathon distance", "unit fact, unit_convert tempting"),
    O(N("en", "Can you make this out-of-office reply sound a bit warmer? \"I am out of the office until 14 December. "
              "Emails will not be read. Contact Marta for urgent matters.\" Keep it short, it's going in my mail "
              "settings.",
        ["share_text", "clipboard_to_reminder", "word_count"]),
      "en", ["writing", "polite"], "warmer out-of-office reply", "text given in the message"),
    O(N("en", "Just got back from hiking in the Guadarrama hills and my legs are absolutely done lol. Do you ever "
              "wish you could go outside and see stuff like that?",
        ["step_summary", "floors_climbed", "weekly_activity"]),
      "en", ["chit-chat", "slang"], "chit-chat about a hike", "activity tools tempting"),
    O(N("en", "Thinking of buying a new TV for the living room. In your opinion is it better to go for one with "
              "AirPlay built in or just plug in a Chromecast? We have mostly iPhones but my partner uses Android.",
        ["cast_targets", "nearby_devices"]),
      "en", ["opinion", "long-context"], "AirPlay vs Chromecast opinion", "casting tools tempting"),
    O(N("en", "Everyone keeps saying 'make sure it supports Matter' when I look at smart plugs. What is Matter "
              "exactly and why should I care?",
        ["smart_home_hubs", "nearby_devices"]),
      "en", ["indirect"], "what the Matter smart home standard is", "smart home discovery tools tempting"),
    O(N("en", "quick one: is a mesh wifi system actually better than just buying a couple of range extenders, or is "
              "that marketing? flat is about 110 m2 with thick walls",
        ["network_check_iphone", "nearby_devices"]),
      "en", ["terse", "practical"], "mesh Wi-Fi vs range extenders", "network tools tempting"),
    O(N("en", "I'm flying to Tokyo next month for work, 8 hours ahead of Madrid. Any tips for beating the jet lag on "
              "the way there? I usually feel wrecked for days.",
        ["trip_local_time", "sleep_summary", "travel_day_pack"]),
      "en", ["practical", "chatty"], "jet lag advice for an eastbound trip", "travel and sleep tools tempting"),
    O(N("en", "Settle a debate for me: are UTC and GMT the same thing or not? My coworker says they're identical.",
        ["timezone_convert", "trip_local_time"]),
      "en", ["casual"], "UTC vs GMT explained", "time zone tools tempting"),
    O(N("en", "What even is 'System Data' in the iPhone storage screen? Not asking you to check mine, I just want "
              "to know what kind of stuff ends up in there.",
        ["iphone_storage_check", "device_status"]),
      "en", ["indirect"], "what iPhone System Data storage is", "storage tools tempting, user says not to check"),
    O(N("en", "Those utm_source and utm_campaign bits at the end of links, what are they actually for and who reads "
              "them?",
        ["url_clean", "open_deep_link"]),
      "en", ["curious"], "what UTM tracking parameters are", "concept a tool deals with"),
    O(N("en", "Does dark mode really save battery or is that a myth? I've heard it depends on the kind of screen.",
        ["iphone_battery_tips", "battery_health"]),
      "en", ["curious"], "dark mode and OLED battery saving", "battery tools tempting"),

    # ------------------------------------------------------------------ Spanish
    O(N("es", "Oye, ¿qué es eso de la eSIM y merece la pena pasarse a ella? Mi compañía me lo ha ofrecido y no "
              "tengo ni idea.",
        ["network_check_iphone", "device_status"]),
      "es-ES", ["chatty"], "qué es una eSIM", "network tools tempting"),
    O(N("es", "Una duda tonta: ¿una onza líquida y una onza de peso son lo mismo? Ando siguiendo una receta gringa "
              "y ya me hice bolas.",
        ["unit_convert", "percentage_calc"]),
      "es-MX", ["casual", "colloquial"], "onza líquida vs onza de peso", "unit concept, unit_convert tempting"),
    O(N("es", "che, vos qué preferís, mate amargo o dulce? acá en la ofi estamos divididos jaja",
        ["random_pick", "focus_timer"]),
      "es-AR", ["chit-chat", "no-accents"], "charla sobre el mate", "random_pick tempting"),
    O(N("es", "Parce, regálame ayuda para escribirle a mi jefe pidiendo el viernes libre porque es el grado de mi "
              "hermana. Que suene respetuoso pero no muy largo.",
        ["share_text", "clipboard_to_reminder", "word_count"]),
      "es-CO", ["writing", "colloquial"], "redactar petición de día libre", "drafting, share tools tempting"),
    O(N("es", "¿Cómo funcionan esos rastreadores tipo AirTag? O sea, si no tienen GPS ni internet, ¿cómo sabe el "
              "celular dónde quedó la mochila? Me tinca comprar uno.",
        ["nearby_devices", "where_did_i_park"]),
      "es-CL", ["curious", "colloquial"], "cómo funciona un rastreador tipo AirTag", "location tools tempting"),
    O(N("es", "¿Por qué se me taponan los oídos en el AVE cuando entra en un túnel? Me pasa siempre yendo a "
              "Valencia.",
        ["elevation_here", "speed_now"]),
      "es-ES", ["curious"], "oídos taponados en túneles", "pressure and speed tools tempting"),
    O(N("es", "A mi abuelita de 72 años le salió el pulso en reposo en 85 en la farmacia. En general, ¿cuál es el "
              "rango normal para una persona mayor? No es para mí, es para ella.",
        ["resting_heart_trend", "sleep_summary"]),
      "es-PE", ["polite", "third-party"], "rango normal de pulso en reposo", "health tools tempting, not about the user"),
    O(N("es", "como funciona la carga inalambrica del cel? osea como pasa la energia si no hay cable, siempre me ha "
              "dado curiosidad",
        ["battery_health", "iphone_battery_tips"]),
      "es-MX", ["no-accents", "run-on"], "cómo funciona la carga inalámbrica", "battery tools tempting"),
    O(N("es", "Debate en casa: ¿escuchar un audiolibro cuenta como haber leído el libro? Tú qué opinas, sin "
              "rodeos.",
        ["read_aloud", "word_count"]),
      "es-ES", ["opinion"], "audiolibro cuenta como leer", "read_aloud tempting"),
    O(N("es", "Explicame como para un nene de 10 años qué es el DNS, el técnico me dijo que \"era un tema de DNS\" "
              "y quedé igual",
        ["network_check_iphone", "home_servers"]),
      "es-AR", ["casual", "no-accents"], "qué es el DNS", "network tools tempting"),
    O(N("es", "Una curiosidad: ¿por qué muchos relojes con números romanos ponen IIII en vez de IV para las cuatro?",
        ["roman_numerals", "timezone_convert"]),
      "es-CO", ["curious"], "IIII en las esferas de reloj", "roman_numerals tempting"),
    O(N("es", "oye quick question, por qué en Fahrenheit el agua se congela a 32 y no a cero? who came up with that, "
              "no tiene sentido",
        ["unit_convert", "elevation_here"]),
      "es-US", ["code-switching", "casual"], "origen de la escala Fahrenheit", "unit concept, unit_convert tempting"),
    O(N("es", "Tío, siempre me dejo las llaves dentro al salir de casa. Dame trucos de los de toda la vida para que "
              "no me pase, nada de apps ni alarmas.",
        ["remind_me_when_leaving", "nfc_tag_setup", "clipboard_to_reminder"]),
      "es-ES", ["practical", "colloquial"], "trucos para no olvidar las llaves", "reminder tools tempting, user rules them out"),
    O(N("es", "En la caja de una batería externa dice 10000 mAh, ¿eso qué significa? ¿Es mucho o poco para un "
              "celular?",
        ["battery_health", "device_status"]),
      "es-MX", ["curious"], "qué significa mAh", "battery tools tempting"),
    O(N("es", "Oye, ¿cuál es el cerro más alto de Sudamérica? Mi primo dice que es uno de acá de Chile y yo creo que "
              "está en Argentina.",
        ["elevation_here", "unit_convert"]),
      "es-CL", ["chit-chat", "colloquial"], "montaña más alta de Sudamérica", "elevation_here tempting"),
]
