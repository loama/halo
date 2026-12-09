from ood_lib import I, S, O  # noqa: F401

WRITER = "claude-opus-5-5"
DATE = "2026-12-09"


def N(lang, user, offer, variant, style, family, note=""):
    return O(I("no_tool", lang, user, kind="no_tool", offer=offer), variant, style, family, note)


ITEMS = [
    # ------------------------------------------------------------------ English (14)
    N("en", "ok I think that's everything for now, I'm off to wander round the Rastro before it gets packed. catch you later!",
      ["remind_me_when_leaving", "where_am_i", "commute_time"], "en", ["chatty", "casual"], "goodbye",
      "a goodbye that mentions leaving a place, with leaving and location tools offered"),
    N("en", "Random question while I'm on the plane later: how does GPS keep working when I've got no mobile data at all? "
      "Does the satellite need internet?",
      ["where_am_i", "network_check_iphone", "speed_now"], "en", ["indirect", "curious"], "how GPS works without data"),
    N("en", "Why do phone batteries die so much faster when it's freezing outside? Is the cold actually damaging them or does "
      "the charge come back once they warm up?",
      ["battery_health", "iphone_battery_tips"], "en", ["curious"], "battery and cold weather"),
    N("en", "what's actually the difference between 5G and 4G LTE in day to day use? like is it just faster or is there more to it",
      ["network_check_iphone", "device_status"], "en", ["casual", "no-punctuation"], "5G vs LTE explained"),
    N("en", "My nephew says a password made of four random everyday words is stronger than something like P@ssw0rd!. "
      "That sounds backwards to me. Who's right, and why?",
      ["passphrase_generator", "password_generator"], "en", ["chatty", "skeptical"], "passphrase vs password concept",
      "asks about the idea behind a tool, not to generate one"),
    N("en", "What does Low Power Mode on an iPhone actually switch off behind the scenes? I've never really understood it.",
      ["low_power_shortcut", "iphone_battery_tips", "run_shortcut"], "en", ["curious"], "low power mode explained"),
    N("en", "Can you explain the Pomodoro technique to me? Everyone at work swears by it but I don't get why short breaks would help.",
      ["focus_timer", "timer"], "en", ["indirect"], "pomodoro explained"),
    N("en", "Could you make this card message sound a bit warmer? It's for my grandma's 90th: \"Happy birthday. Hope you have a "
      "good day. Love, Tom.\" Feels way too stiff.",
      ["word_count", "case_convert"], "en", ["polite", "writing"], "warm up a card message",
      "rewrite to add warmth, text given inline"),
    N("en", "I'm literally standing next to that plaque on the ground at Puerta del Sol. Why is this spot called kilometre zero?",
      ["where_am_i", "elevation_here", "copy_my_address"], "en", ["chatty", "context-heavy"], "history of km 0",
      "the user's location is mentioned, but the question is general knowledge"),
    N("en", "honest opinion: is a NAS worth it for family photos or am I better off just paying for more iCloud? we've got "
      "like 15 years of pictures and I don't really want to babysit hardware",
      ["home_servers", "iphone_storage_check", "nearby_devices"], "en", ["opinion", "casual", "long"], "NAS vs cloud opinion"),
    N("en", "How does NFC work, and why do I have to hold the phone right up against the tag? Bluetooth works from across the room.",
      ["nfc_read_tag", "nfc_tag_action"], "en", ["curious"], "how NFC works"),
    N("en", "Is 10,000 steps a day an actual medical recommendation or did someone just make it up?",
      ["step_summary", "weekly_activity"], "en", ["skeptical"], "origin of 10k steps"),
    N("en", "Something I've always wondered: why do so many clock faces show IIII for four instead of IV?",
      ["roman_numerals", "number_to_words"], "en", ["indirect", "trivia"], "IIII on clock faces"),
    N("en", "AirPlay vs Chromecast, what's the real difference? Thinking about which TV stick to get my parents.",
      ["cast_targets", "nearby_devices"], "en", ["terse", "opinion"], "AirPlay vs Chromecast explained"),
    # ------------------------------------------------------------------ Spanish (15)
    N("es", "Venga, me piro que he quedado a comer con mis suegros y como llegue tarde me la lían. Hasta luego, majo!",
      ["remind_me_when_leaving", "commute_time"], "es-ES", ["chatty", "slang"], "despedida"),
    N("es", "oye por que el celular se pone bien caliente cuando lo cargo y al mismo tiempo estoy jugando? es malo?",
      ["device_status", "battery_health", "iphone_battery_tips"], "es-MX", ["no-accents", "casual"], "calor al cargar"),
    N("es", "che, ¿vos qué pensás, vale la pena cambiar el router por uno con wifi 6 o es puro marketing? En casa somos tres "
      "y usamos el celu y una notebook nomás.",
      ["network_check_iphone", "nearby_devices"], "es-AR", ["opinion", "voseo"], "opinión wifi 6"),
    N("es", "Parce, ¿qué es eso de AirPrint? ¿Toda impresora sirve para imprimir desde el iPhone o tiene que ser especial?",
      ["find_printer", "nearby_devices"], "es-CO", ["slang", "curious"], "qué es AirPrint"),
    N("es", "corrígeme las faltas porfa, que lo voy a mandar al grupo de la oficina: \"haber si quedamos el finde, a echo "
      "mucho que no nos vemos y tengo ganas de veros\"",
      ["word_count", "case_convert"], "es-ES", ["writing", "casual"], "corregir ortografía",
      "spelling fix of a short text given inline"),
    N("es", "Oye, ¿por qué existen los años bisiestos? Mi hija me preguntó y quedé pa' la foto, no cachaba bien.",
      ["date_diff", "add_event_quick"], "es-CL", ["chatty", "slang"], "por qué hay años bisiestos"),
    N("es", "Siempre me olvido algo cuando voy al súper. No quiero instalar nada ni que me crees recordatorios, solo dame "
      "unos consejos para armar una buena lista de compras, por favor.",
      ["scan_to_reminders", "clipboard_to_reminder"], "es-PE", ["polite", "explicit-no-tool"], "consejos lista de compras"),
    N("es", "una duda, ¿cómo sabe el celular cuántos pisos subí por la escalera si no tiene como medir los escalones?",
      ["floors_climbed", "elevation_here"], "es-MX", ["curious", "no-accents"], "cómo se cuentan los pisos",
      "asks how the barometer works, not for today's floors"),
    N("es", "Tú qué opinas, ¿es de mala educación sacar el móvil en una cena con amigos? Mi pareja dice que sí y yo que depende.",
      ["focus_timer", "run_shortcut"], "es-ES", ["opinion", "chatty"], "móvil en la mesa"),
    N("es", "oye quick question, what's the difference entre el cycle count y la maximum capacity de la batería? no entiendo "
      "cuál de los dos importa más",
      ["battery_health", "device_status"], "es-US", ["code-switching", "casual"], "ciclos vs capacidad máxima",
      "concept question about what a tool reports"),
    N("es", "¿Por qué en los cheques hay que escribir el monto en letras además de en números? Nunca lo entendí.",
      ["number_to_words", "percentage_calc"], "es-AR", ["curious"], "monto en letras en cheques"),
    N("es", "Una curiosidad que me ronda: si España está más al oeste que Londres, ¿por qué tenemos la hora de Berlín?",
      ["trip_local_time", "timezone_convert"], "es-ES", ["indirect", "trivia"], "huso horario de España"),
    N("es", "Regálame una idea para el asunto de un correo donde le pido a mi jefa vacaciones la última semana de diciembre. "
      "Que suene profesional pero no tan acartonado.",
      ["case_convert", "word_count"], "es-CO", ["writing", "polite"], "asunto de correo"),
    N("es", "¿Para qué sirve el modo de datos bajos? ¿Ahorra batería o solo megas?",
      ["network_check_iphone", "device_status"], "es-MX", ["terse", "curious"], "modo datos bajos explicado"),
    N("es", "jaja ya po, me hiciste reír. Oye, ¿tú tenís nombre o te digo Duo nomás?",
      ["random_pick", "read_aloud"], "es-CL", ["slang", "chit-chat"], "charla sobre el asistente"),
]
