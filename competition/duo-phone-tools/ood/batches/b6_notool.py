"""OOD batch b6: no_tool items (answer directly, tempting tools offered) (EVAL ONLY: never put these items in a training file)."""
from ood_lib import I, O

WRITER = "claude-opus-5-5"
DATE = "2026-12-09"


def NT(lang, user, offer):
    return I("no_tool", lang, user, kind="no_tool", offer=offer)


ITEMS = [
    # ------------------------------------------------------------------ English
    O(NT("en", "random question, how do QR codes actually hold information? is it just a link baked into the little "
               "squares or is there more going on",
         ["qr_scan", "photo_qr_read"]),
      "en", ["indirect", "chatty"], "how QR codes work", "general knowledge about a tool's subject, scanner offered"),

    O(NT("en", "whats the difference between APR and the plain interest rate my bank keeps quoting? they're never the "
               "same number and nobody there explains it",
         ["loan_calculator", "percentage_calc"]),
      "en", ["typos", "chatty"], "explain APR", "concept question, no loan figures given"),

    O(NT("en", "Can you make this sound less passive aggressive before I send it to my roommate? \"Per my last "
               "message, the dishes are still in the sink. Just wondering if you saw it.\"",
         ["text_contact", "share_text"]),
      "en", ["writing"], "soften a message", "rewrite only; sending tools offered"),

    O(NT("en", "ok that reminder trick from earlier worked perfectly, you're honestly a lifesaver",
         ["scheduled_reminders", "place_reminders"]),
      "en", ["chit-chat", "thanks"], "thanks", "mentions reminders but only thanks"),

    O(NT("en", "Does leaving Bluetooth on all day really drain a phone's battery, or is that an old myth from the "
               "flip phone days?",
         ["battery_health", "device_status"]),
      "en", ["indirect"], "battery myth", "general phone question, not about this phone's state"),

    O(NT("en", "be honest, is it weird to carry two phones AND wear a smartwatch? my coworker roasts me for it every "
               "single day",
         ["device_status", "weekly_activity"]),
      "en", ["slang", "opinion"], "opinion on gadgets", "asks an opinion"),

    O(NT("en", "Found this in some old code and nobody's around to ask: ^\\d{3}-\\d{4}$ . What does it mean in plain "
               "English?",
         ["regex_test", "json_format"]),
      "en", ["context"], "explain a regex", "explain a pattern, no text to run it on"),

    O(NT("en", "What is base64 actually for? Why don't people just send the raw bytes?",
         ["base64_codec", "uuid_generator"]),
      "en", ["curious"], "explain base64", "concept, nothing to encode"),

    O(NT("en", "I'm repainting my tiny home office and I'm torn on a dark navy wall. Does that make a small room feel "
               "cramped or cozy, in your opinion?",
         ["color_convert", "contrast_check"]),
      "en", ["opinion", "chatty"], "decor advice", "colour advice, colour tools offered"),

    O(NT("en", "giving a talk next week in a big hall, any rule of thumb for slide font size so the back row can "
               "actually read it?",
         ["contrast_check", "read_aloud", "markdown_table"]),
      "en", ["advice"], "presentation advice", "advice; slide/accessibility tools offered"),

    O(NT("en", "I keep waking up around 4am for no reason and then I'm wide awake. Any tips that aren't just 'put "
               "your phone away'?",
         ["sleep_summary", "resting_heart_trend"]),
      "en", ["advice", "chatty"], "sleep advice", "general advice; Health tools offered"),

    O(NT("en", "my dev friend keeps saying \"just slap a UUID on it\" like I'm supposed to know what that means. what "
               "is a UUID and can two of them ever clash?",
         ["uuid_generator", "password_generator"]),
      "en", ["chatty"], "explain UUID", "concept, nothing to generate"),

    O(NT("en", "Help me write a short birthday note for my grandma, she just turned ninety. Warm but not cheesy, "
               "two lines max please.",
         ["birthday_reminders", "text_contact"]),
      "en", ["writing", "polite"], "write a birthday note", "writing only; birthday and sending tools offered"),

    O(NT("en", "is sharing my wifi with a QR code on the fridge any safer than just telling guests the password out "
               "loud? curious what you think",
         ["wifi_qr_password", "qr_scan"]),
      "en", ["opinion", "indirect"], "wifi QR safety", "question about Wi-Fi QR codes, scanner offered"),

    # ------------------------------------------------------------------ Spanish
    O(NT("es", "Oye, una duda tonta: ¿por qué los códigos de barras del súper son rayitas y los QR son cuadraditos? "
               "¿Qué diferencia hay entre uno y otro?",
         ["qr_scan", "photo_qr_read"]),
      "es-ES", ["indirect"], "barcode vs QR", "general knowledge, scanners offered"),

    O(NT("es", "oye y qué onda con el CAT que ponen en los créditos de auto? es lo mismo que la tasa de interés o "
               "q onda",
         ["loan_calculator", "percentage_calc"]),
      "es-MX", ["slang", "no-accents"], "explain CAT", "Mexican loan term, no figures"),

    O(NT("es", "che, ¿me ayudás a que esto suene más formal? Es para mi jefe: 'mañana no voy, me agarró un virus, "
               "después te aviso'",
         ["text_contact", "share_text"]),
      "es-AR", ["writing", "voseo"], "make a message formal", "rewrite only; sending tools offered"),

    O(NT("es", "parce mil gracias por lo de ayer, me salvaste con eso del parqueadero jajaja",
         ["where_did_i_park", "park_here"]),
      "es-CO", ["thanks", "slang"], "thanks", "mentions parking but only thanks"),

    O(NT("es", "¿Es verdad que dejar el móvil cargando toda la noche estropea la batería o eso es un mito?",
         ["battery_health", "iphone_storage_check"]),
      "es-ES", ["indirect"], "overnight charging myth", "general question, not this phone's battery"),

    O(NT("es", "oye siempre me he preguntado, ¿por qué te piden poner el celu en modo avión en el avión? ¿de verdad "
               "interfiere con algo o es puro protocolo, cachai?",
         ["network_check_iphone", "device_status"]),
      "es-CL", ["chatty", "slang"], "airplane mode explained", "how phones work in general"),

    O(NT("es", "ayúdame a escribir un saludo cortito para el grupo de la promo, que nos vamos a juntar después de "
               "diez años y quiero que suene bonito pero sin ser cursi",
         ["text_contact", "share_text", "add_event_quick"]),
      "es-PE", ["writing"], "write a group greeting", "writing only"),

    O(NT("es", "¿qué es un JSON? mi jefe me mandó uno y no le entiendo nada, nomás explícame en general qué es y "
               "para qué sirve",
         ["json_format", "markdown_table"]),
      "es-MX", ["curious"], "explain JSON", "concept, no JSON given"),

    O(NT("es", "¿Tú qué opinas, merece la pena comprarse un reloj inteligente solo para contar pasos o con el móvil "
               "ya vale?",
         ["weekly_activity", "step_summary"]),
      "es-ES", ["opinion"], "smartwatch opinion", "opinion; step tools offered"),

    O(NT("es", "jaja posta que sos más útil que mi cuñado. ¿vos tenés algún apodo o te digo Duo nomás?",
         ["random_pick", "read_aloud"]),
      "es-AR", ["chit-chat", "voseo"], "small talk", "chit-chat about the assistant"),

    O(NT("es", "oye, can you explain qué es eso del contrast ratio que dicen los diseñadores? my boss keeps "
               "mentioning WCAG y yo ni idea",
         ["contrast_check", "color_convert"]),
      "es-US", ["code-switching"], "explain contrast ratio", "concept, no colours given"),

    O(NT("es", "Recórtame esto, que es para un tuit y me paso: 'Hoy he ido al Retiro por primera vez en años y me he "
               "dado cuenta de lo mucho que echaba de menos pasear sin prisa entre los árboles, de verdad'",
         ["word_count", "case_convert", "share_text"]),
      "es-ES", ["writing"], "shorten a text", "rewrite shorter; counting/sharing tools offered"),

    O(NT("es", "regálame unos tips pa no marearme en la buseta cuando voy leyendo, que me pasa siempre",
         ["speed_now", "commute_time"]),
      "es-CO", ["advice", "slang"], "motion sickness advice", "advice; travel tools offered"),

    O(NT("es", "¿y cómo le hace el celular para saber cuántos pisos subí? ¿trae algún sensor especial o adivina?",
         ["floors_climbed", "elevation_here"]),
      "es-MX", ["curious"], "how floor counting works", "how the phone works, not today's floors"),

    O(NT("es", "Una curiosidad: ¿por qué en muchos relojes antiguos el cuatro aparece como IIII y no como IV?",
         ["roman_numerals", "number_to_words"]),
      "es-ES", ["curious"], "clock roman numerals", "history question, converter offered"),
]
