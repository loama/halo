from ood_lib import I, S, O

WRITER = "claude-opus-5-5"
DATE = "2026-12-09"

PARK = {"@store.where_did_i_park": '{"spot":{"lat":40.4155,"lon":-3.7074,"at":1796454000}}'}
HOME = {"@store.commute_time": '{"home":{"lat":40.4189,"lon":-3.6735}}'}

TOAST = ("Buenas noches a todos. Cuando conocí a Daniela en la prepa nunca me imaginé que algún día iba a estar "
         "aquí, con un micrófono en la mano, brindando por ella y por Rodrigo. Rodrigo, cuídala mucho, que vale oro. "
         "Daniela, gracias por enseñarme que la amistad de verdad aguanta mudanzas, exámenes y hasta mis chistes malos. "
         "¡Salud por los novios!")
ABSTRACT = ("Este trabajo analiza el impacto del teletrabajo en la conciliación familiar de los empleados del sector "
            "bancario en la Comunidad de Madrid entre 2020 y 2025. A partir de una encuesta a 412 trabajadores y de "
            "doce entrevistas en profundidad, se observa que la flexibilidad horaria mejora la satisfacción, aunque "
            "aumenta la sensación de disponibilidad permanente. Se proponen medidas de desconexión digital.")

ITEMS = [
    # ------------------------------------------------------------------ scan_to_reminders
    O(I("single_es", "es",
        "Mi abuela me ha dejado en un papel, con su letra de siempre, todo lo que tengo que hacer antes de Nochebuena. "
        "¿Me lo escaneas y me lo metes en recordatorios, cada cosa por separado? Que la conozco y luego me pregunta.",
        steps=[S("scan_to_reminders", {}, {"list": {"absent": True}})], facts=[["9", "nueve"]], auto_facts=False),
      "es-ES", ["chatty", "indirect"], "handwritten to-do list to reminders", "scan_to_reminders, never used"),
    O(I("single_es", "es",
        "che me dieron impresa la lista de utiles del liceo del gurí, escaneala y pasala a la lista Shopping de "
        "recordatorios asi voy tachando cuando compro",
        steps=[S("scan_to_reminders", {"list": "Shopping"}, {"list": "shopping"})], facts=[["9", "nueve"]],
        auto_facts=False),
      "es-UY", ["typos", "no-accents", "slang"], "printed school supply list to a named reminders list",
      "scan_to_reminders with a list name, Uruguayan voseo"),
    O(I("single_es", "es",
        "bueno mira soy la secretaria de la junta de condominio y en la pizarra quedaron anotados todos los pendientes "
        "de la reunion entonces escaneala y ponme cada punto como un recordatorio porfa que si no se me pasan",
        steps=[S("scan_to_reminders", {}, {})], facts=[["9", "nueve"]], auto_facts=False),
      "es-VE", ["dictation", "run-on", "no-accents"], "whiteboard action items to reminders",
      "scan_to_reminders from a meeting whiteboard, voice dictation"),
    # ------------------------------------------------------------------ dates and numbers
    O(I("single_es", "es",
        "oye cuantos dias me quedan para el examen de la oposicion? es el 14 de junio y estoy de los nervios",
        steps=[S("date_diff", {"from": "today", "to": "2027-06-14"}, {"to": {"re": r"2027-06-14"}})]),
      "es-ES", ["typos", "no-accents", "chatty"], "countdown to an exam date", "date_diff, never used"),
    O(I("single_es", "es",
        "Tengo que llenar un cheque de 18,750 pesos pa' pagar el alquiler del local y nunca sé cómo se escribe eso en "
        "letras, ayúdame con eso mi amor",
        steps=[S("number_to_words", {"number": 18750, "language": "es"}, {"number": 18750})],
        facts=[["dieciocho mil setecientos cincuenta"]]),
      "es-DO", ["chatty", "slang"], "amount in words for a cheque", "number_to_words, never used"),
    O(I("single_es", "es",
        "Asere, mi tía me mandó una foto del edificio donde nació en La Habana y arriba de la puerta dice MDCCCXCVIII. "
        "¿Qué año es ese?",
        steps=[S("roman_numerals", {"value": "MDCCCXCVIII"}, {"value": "mdcccxcviii"})], facts=[["1898"]]),
      "es-CU", ["chatty", "slang"], "Roman numerals on a building to a year", "roman_numerals back to a number"),
    O(I("single_es", "es",
        "Estamos en la sobremesa y la cuenta son 86,40 €. Queremos dejar un 12 por ciento de propina, ¿cuánto sería "
        "eso?",
        steps=[S("percentage_calc", {"mode": "of", "a": 12, "b": 86.4}, {"mode": "of", "a": 12, "b": 86.4})],
        facts=[["10.37", "10,37", "10.368", "10,368", "10,4", "10.4"]], auto_facts=False),
      "es-ES", ["chatty"], "tip as a percent of a bill", "percentage_calc mode of"),
    # ------------------------------------------------------------------ text
    O(I("single_es", "es",
        "Soy el padrino de la boda de mi mejor amiga y me dieron máximo un minuto para el brindis, ¿cuánto me tardaría "
        "en decir esto en voz alta? " + TOAST,
        steps=[S("word_count", {"text": TOAST}, {"text": "Daniela"})], facts=[["24"]], auto_facts=False),
      "es-MX", ["long-context", "chatty"], "how long a toast takes to say", "word_count, never used"),
    O(I("single_es", "es",
        "El resumen del TFG no puede pasar de 150 palabras y no me fío de contar a ojo. ¿Cuántas lleva este? " + ABSTRACT,
        steps=[S("word_count", {"text": ABSTRACT}, {"text": "teletrabajo"})], facts=[["62"]], auto_facts=False),
      "es-ES", ["long-context"], "word count of a thesis abstract against a limit", "word_count"),
    O(I("single_es", "es",
        "Estoy chambeando en un programita y necesito el nombre de la variable en camelCase para 'fecha de entrega del pedido'",
        steps=[S("case_convert", {"text": "fecha de entrega del pedido", "to": "camel"},
                 {"text": "entrega", "to": "camel"})], facts=[["fechaDeEntregaDelPedido"]]),
      "es-PE", ["terse"], "Spanish phrase to a camelCase variable name", "case_convert to camel in Spanish"),
    # ------------------------------------------------------------------ generators and random
    O(I("single_es", "es",
        "Parce, regálame una contraseña de 14 caracteres pa'l wifi nuevo, pero sin símbolos raros que mi mamá la "
        "tiene que escribir con el control del televisor",
        steps=[S("password_generator", {"length": 14, "symbols": False}, {"length": 14, "symbols": False})],
        auto_facts=False),
      "es-CO", ["slang", "chatty"], "password without symbols for a TV", "password_generator, never used"),
    O(I("single_es", "es",
        "oye, necesito un passphrase para la cuenta nueva del banco, like 4 palabras separadas con puntos, nothing "
        "too complicated",
        steps=[S("passphrase_generator", {"words": 4, "separator": "."}, {"words": 4, "separator": "."})],
        auto_facts=False),
      "es-US", ["code-switching", "Spanglish"], "short dotted passphrase", "passphrase_generator, never used"),
    O(I("single_es", "es",
        "Somos cuatro hermanos, Wara, Mateo, Ximena y Rodrigo, y nunca nos ponemos de acuerdo en quién lava los "
        "platos el domingo. Elige uno al azar pues, así ya no hay pelea.",
        steps=[S("random_pick", {"mode": "pick", "items": "Wara, Mateo, Ximena, Rodrigo"},
                 {"mode": "pick", "items": "wara"})],
        facts=[["Wara", "Mateo", "Ximena", "Rodrigo"]], auto_facts=False),
      "es-BO", ["chatty"], "pick a sibling for the dishes", "random_pick, never used"),
    # ------------------------------------------------------------------ phone and places
    O(I("single_es", "es",
        "Se fue la luz en toda la colonia y no encuentro las candelas, prendé la linterna del cel pero bajita para "
        "no gastar tanta batería",
        steps=[S("flashlight", {"on": True, "level": 0.3}, {"on": [True, {"absent": True}], "level": {"re": r"^0?\.[1-5]"}})],
        facts=[["linterna"]], auto_facts=False),
      "es-GT", ["chatty", "slang"], "flashlight at low brightness in a power cut", "flashlight, never used"),
    O(I("single_es", "es",
        "Acabo de dejar el coche en el parking de Plaza Mayor, planta -3, plaza 117, al lado del ascensor. Guárdamelo, "
        "que luego no me acuerdo ni de mi nombre.",
        steps=[S("park_here", {"note": "plaza 117, al lado del ascensor", "level": "-3"}, {"level": "3"})]),
      "es-ES", ["chatty"], "save the parking spot with level and note", "park_here, never used"),
    O(I("single_es", "es",
        "Ya salí del museo y la neta no tengo idea de dónde dejé el carro, ¿me dices qué tan lejos quedó?",
        steps=[S("where_did_i_park", {}, {"save": [{"absent": True}, False]})], fixtures=PARK),
      "es-MX", ["slang", "indirect"], "find the saved car spot", "where_did_i_park, never used"),
    O(I("single_es", "es",
        "Tengo que estar en casa para cuando venga el del butano. ¿Cuánto tardo desde aquí, en coche o en metro?",
        steps=[S("commute_time", {"to": "home"}, {"to": [{"absent": True}, "home"], "setHere": {"absent": True}})],
        fixtures=HOME, facts=[["9 min"], ["11 min"]], auto_facts=False),
      "es-ES", ["indirect"], "time to get home by car or transit", "commute_time, never used"),
    O(I("single_es", "es",
        "Oye, ¿cachai cuántos pisos he subido hoy? Mi depto es un quinto sin ascensor y quiero saber si cuenta como "
        "ejercicio jaja",
        steps=[S("floors_climbed", {}, {})], fixtures={"@steps": "8100,9400,7700,10200,6900,8800,9600"},
        facts=[["6", "seis"]], auto_facts=False),
      "es-CL", ["slang", "chatty"], "floors climbed today", "floors_climbed, never used"),
    O(I("single_es", "es",
        "Mañana grabo en 4K el concierto de mi sobrino y voy a necesitar unos 30 GB libres. ¿Tengo hueco en el móvil "
        "o me toca borrar cosas?",
        steps=[S("iphone_storage_check", {"minimumGB": 30}, {"minimumGB": 30})], facts=[["12.4", "12,4"]],
        auto_facts=False),
      "es-ES", ["indirect"], "enough free storage for a video", "iphone_storage_check with a threshold"),
    O(I("single_es", "es",
        "Estoy en la oficina un sábado, para variar, y tengo que imprimir el contrato. ¿Hay alguna impresora en esta "
        "red?",
        steps=[S("find_printer", {}, {})], facts=[["Office Printer"]]),
      "es-ES", ["chatty"], "find a printer on the office Wi-Fi", "find_printer, never used"),
    O(I("single_es", "es",
        "Hey, quiero castear la movie a la TV de la sala, ¿which devices can I play to aquí?",
        steps=[S("cast_targets", {}, {})], facts=[["Living Room"]]),
      "es-US", ["code-switching", "Spanglish"], "devices to cast to", "cast_targets, never used"),
    O(I("single_es", "es",
        "Me he encontrado un llavero con una pegatina NFC en la mesa del coworking. ¿Qué lleva grabado? Solo quiero "
        "leerlo, no que haga nada.",
        steps=[S("nfc_read_tag", {}, {})], facts=[["with-duo.com/t/desk"]]),
      "es-ES", ["chatty"], "read an unknown NFC tag", "nfc_read_tag, never used"),
    O(I("single_es", "es",
        "agendame la cita de la pediatra del niño el jueves 10 a las 4 y media de la tarde, dura como 40 minutos",
        steps=[S("add_event_quick", {"title": "Pediatra", "start": "2026-12-10T16:30", "minutes": 40},
                 {"start": {"re": r"2026-12-10t16:30"}, "minutes": 40})], facts=[["16:30", "4:30", "4 y media", "cuatro y media"]], auto_facts=False),
      "es-VE", ["dictation", "no-accents"], "add a pediatrician appointment", "add_event_quick, never used"),
    O(I("single_es", "es",
        "Estoy de visita en Madrid y quiero llamar a mi mamá a La Paz sin despertarla. ¿Qué hora es allá ahorita?",
        steps=[S("trip_local_time", {"homeZone": "America/La_Paz"}, {"homeZone": "la_paz"})], facts=[["5:30"]],
        auto_facts=False),
      "es-BO", ["indirect"], "home time in La Paz while travelling", "trip_local_time with a non-default home zone"),
    O(I("single_es", "es",
        "Voy al 18% y me queda toda la tarde fuera. Tengo un atajo que se llama Ahorro que pone el modo de bajo "
        "consumo, ¿me lo lanzas?",
        steps=[S("low_power_shortcut", {"shortcut": "Ahorro", "turn": "on"},
                 {"shortcut": "ahorro", "turn": [{"absent": True}, "on"]})], facts=[["Ahorro"]], auto_facts=False),
      "es-ES", ["chatty"], "run a named Low Power Mode shortcut", "low_power_shortcut, never used"),
    O(I("single_es", "es",
        "¿A qué hora me toca salir para lo próximo que tengo fuera de casa? Y de paso hazme el check-in cuando llegue.",
        steps=[S("meeting_checkin", {}, {})], facts=[["12:14"]], auto_facts=False),
      "es-ES", ["terse"], "leave time and check-in for the next meeting", "meeting_checkin, never used"),
    O(I("single_es", "es",
        "Voy en el AVE tirando de datos y el móvil va raro. Dame un repaso general: batería, espacio libre, red y si "
        "está caliente.",
        steps=[S("device_status", {}, {})], fixtures={"@network": "cellular lowdata"}),
      "es-ES", ["chatty"], "one-look phone status on mobile data", "device_status, never used, Low Data Mode"),
    O(I("single_es", "es",
        "Mi celular está calientísimo y la batería se me va volando, ¿qué hago para que me aguante hasta la noche?",
        steps=[S("iphone_battery_tips", {}, {})], fixtures={"@battery": "35 unplugged hot"},
        facts=[["35"], ["funda", "caliente", "calor"]], auto_facts=False),
      "es-EC", ["indirect", "chatty"], "battery advice on a hot phone", "iphone_battery_tips, never used, hot phone"),
    O(I("single_es", "es",
        "che, ¿qué aparatos se ven en este wifi? quiero saber si aparecen la tele y el NAS antes de ponerme a "
        "configurar todo",
        steps=[S("nearby_devices", {}, {})], facts=[["NAS"], ["Living Room"]], auto_facts=False),
      "es-AR", ["slang", "no-caps"], "devices on the Wi-Fi before a setup", "nearby_devices, never used"),
    O(I("single_es", "es",
        "Tengo una pegatina NFC en la entrada de casa que dejé configurada para cuando llego. Léela y haz lo que "
        "tenga puesto, que hoy la automatización no ha saltado sola.",
        steps=[S("nfc_tag_action", {}, {"label": {"absent": True}, "action": {"absent": True}})],
        fixtures={"@tag": "shortcuts://run-shortcut?name=Llegada"}, facts=[["Llegada"]], auto_facts=False),
      "es-ES", ["chatty", "long-context"], "run the action on a home NFC tag", "nfc_tag_action, never used"),
]
