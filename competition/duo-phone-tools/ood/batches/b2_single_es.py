from ood_lib import I, S, O

WRITER = "claude-opus-5-5"
DATE = "2026-12-09"

ITEMS = [
    # ------------------------------------------------------------------------------------------- Spain
    O(I("single_es", "es",
        "Tengo este churro de texto que me ha pasado el de la gestoría y necesito sacar solo los códigos postales: "
        "\"Oficinas en C/ Mayor 4 28013, Av. de la Constitución 12 41001 y Plaza España 3 50001\". "
        "¿Me pruebas la regex \\b\\d{5}\\b sobre eso y me dices qué pilla?",
        steps=[S("regex_test", {"pattern": r"\b\d{5}\b", "text": "Oficinas en C/ Mayor 4 28013, Av. de la Constitución 12 41001 y Plaza España 3 50001"},
                 {"pattern": {"re": r"d\{5\}"}, "text": "41001"})],
        auto_facts=False, facts=[["28013"], ["41001"], ["50001"]]),
      "es-ES", ["chatty", "technical"], "regex on pasted text", "regex test asked by an office worker, postal codes"),

    O(I("single_es", "es",
        "estoy maquetando el cartel de las fiestas del barrio y la imprenta me pide el azul en rgb, yo solo tengo el hex 1E90FF. me lo pasas?",
        steps=[S("color_convert", {"color": "#1E90FF"}, {"color": "1e90ff"})]),
      "es-ES", ["chatty", "no-accents", "indirect"], "color hex to rgb", "print-shop context, no # on the hex"),

    O(I("single_es", "es",
        "Vale, para la base de datos necesito el nombre de la columna en snake_case: \"fecha de alta del cliente\". Que no se me cuele ninguna mayúscula, porfa.",
        steps=[S("case_convert", {"text": "fecha de alta del cliente", "to": "snake"}, {"text": "fecha de alta", "to": "snake"})],
        facts=[["fecha_de_alta_del_cliente"]]),
      "es-ES", ["technical", "colloquial"], "case conversion for a column name"),

    O(I("single_es", "es",
        "Mi pareja y yo estamos mirando pisos en Carabanchel y el banco nos ofrece 180.000 euros al 3,1 % a 25 años. "
        "Antes de ir el lunes a la sucursal quiero saber cuánto se nos quedaría la cuota al mes y cuánto acabaríamos pagando de intereses.",
        steps=[S("loan_calculator", {"principal": 180000, "annual_rate": 3.1, "years": 25},
                 {"principal": 180000, "annual_rate": 3.1, "years": 25})]),
      "es-ES", ["long-context", "chatty"], "mortgage payment", "Spanish number format 180.000 and 3,1 %"),

    O(I("single_es", "es",
        "tío no me entran los whatsapps ni de coña, ¿el móvil está tirando del wifi o de los datos?",
        steps=[S("network_check_iphone", {}, {})], facts=[["wifi", "wi-fi"]]),
      "es-ES", ["slang", "terse"], "network status check", "slang complaint about messages"),

    O(I("single_es", "es",
        "Desde el jueves por la mañana que no paro. ¿Cuánto rato he pasado andando, en coche y sentado en las últimas 48 horas?",
        steps=[S("activity_breakdown", {"hours": 48}, {"hours": 48})]),
      "es-ES", ["chatty"], "activity minutes by mode"),

    O(I("single_es", "es",
        "Ayer fue un día de locos y no me acuerdo ni de la mitad. ¿Me sacas por qué sitios he estado durante el último día y cuánto rato en cada uno?",
        steps=[S("visit_timeline", {"hours": 24}, {"hours": [24, {"absent": True}]})]),
      "es-ES", ["chatty", "indirect"], "visit timeline"),

    O(I("single_es", "es",
        "He quedado con mi prima pero ella está por Chamartín y yo en Sol, y ninguna quiere cruzarse Madrid entera. "
        "Búscanos una cafetería que nos quede a mitad de camino a las dos.",
        steps=[S("meet_halfway", {"place": "Chamartín", "what": "coffee"},
                 {"place": "chamart", "what": ["caf", "coffee", {"absent": True}]})]),
      "es-ES", ["chatty", "long-context"], "meeting point halfway"),

    O(I("single_es", "es",
        "Llevo la tarjeta de embarque en la mano, ¿me la lees con la cámara y me avisas antes de embarcar?",
        steps=[S("boarding_pass_scan", {}, {})], fixtures={"@scan": "flight"}),
      "es-ES", ["polite"], "boarding pass scan"),

    O(I("single_es", "es",
        "Oye, que me toca hacer cuentas con mi compañero de piso. ¿Cuánto llevo gastado en tickets en noviembre según lo que tengo guardado?",
        steps=[S("receipt_to_expense", {"action": "summary", "month": "2026-11"}, {"action": "summary", "month": "2026-11"})],
        fixtures={"@store.receipt_to_expense": {"log": [
            {"merchant": "MERCADONA", "date": "2026-11-03", "total": 23.45, "currency": "EUR"},
            {"merchant": "Lidl", "date": "2026-11-15", "total": 41.10, "currency": "EUR"},
            {"merchant": "MERCADONA", "date": "2026-11-28", "total": 18.90, "currency": "EUR"},
            {"merchant": "MERCADONA", "date": "2026-12-04", "total": 12.40, "currency": "EUR"}]}}),
      "es-ES", ["chatty", "indirect"], "expense month summary", "summary of a month from a stored expense log"),

    O(I("single_es", "es",
        "estoy en casa de mis suegros y tienen la clave del wifi en un qr pegado en la nevera, me la sacas?",
        steps=[S("wifi_qr_password", {}, {})], facts=[["Casa"]]),
      "es-ES", ["no-accents", "chatty"], "wifi password from QR"),

    O(I("single_es", "es",
        "Siempre se me pasan los cumpleaños y luego quedo fatal. ¿Me pones recordatorios de los que caigan en los próximos 10 días?",
        steps=[S("birthday_reminders", {"days": 10}, {"days": 10})]),
      "es-ES", ["chatty", "indirect"], "birthday reminders"),

    O(I("single_es", "es",
        "Estoy cocinando con las manos llenas de harina, léeme en voz alta esto: \"Precalentar el horno a 200 grados y hornear 25 minutos\".",
        steps=[S("read_aloud", {"text": "Precalentar el horno a 200 grados y hornear 25 minutos", "language": "es-ES"},
                 {"text": "precalentar el horno"})], auto_facts=False),
      "es-ES", ["situational"], "read text aloud"),

    O(I("single_es", "es",
        "Quiero llevar un diario de por dónde me muevo estas vacaciones sin tener que apuntar nada, ¿puedes activar lo de ir guardando los sitios donde paro?",
        steps=[S("start_place_tracking", {"on": True}, {"on": [True, {"absent": True}]})]),
      "es-ES", ["indirect"], "turn on place tracking"),

    # ------------------------------------------------------------------------------------------- Latin America
    O(I("single_es", "es",
        "che fijate si este json esta bien que el back me tira error y no entiendo por que: {\"nombre\": \"Lucía\", \"edad\": 31,}",
        steps=[S("json_format", {"text": "{\"nombre\": \"Lucía\", \"edad\": 31,}", "mode": "validate"},
                 {"text": "edad", "mode": ["validate", "pretty", {"absent": True}]})],
        auto_facts=False, facts=[["32", "coma", "comma"]]),
      "es-AR", ["voseo", "no-accents", "technical"], "validate JSON"),

    O(I("single_es", "es",
        "Oye, un compa me mandó este código raro por el chat: SG9sYSBkZXNkZSBHdWFkYWxhamFyYQ== dice que es base64, ¿qué dice?",
        steps=[S("base64_codec", {"text": "SG9sYSBkZXNkZSBHdWFkYWxhamFyYQ==", "mode": "decode"},
                 {"text": "SG9sYSBkZXNkZSBH", "mode": "decode"})],
        facts=[["Hola desde Guadalajara"]]),
      "es-MX", ["chatty"], "decode base64"),

    O(I("single_es", "es",
        "Parce, estoy diseñando el botón de la app y quiero el texto blanco sobre amarillo #FFCC00. ¿Eso pasa accesibilidad o se ve fatal?",
        steps=[S("contrast_check", {"foreground": "#FFFFFF", "background": "#FFCC00"},
                 {"foreground": ["fff", "white", "blanco", "255"], "background": "ffcc00"})],
        auto_facts=False, facts=[["1.51", "1,51"]]),
      "es-CO", ["slang", "technical"], "WCAG contrast check"),

    O(I("single_es", "es",
        "Oye, pásame esto a tabla markdown pa pegarlo en el Notion al tiro:\nproducto,precio,stock\npalta,1990,40\nmarraqueta,150,200",
        steps=[S("markdown_table", {"text": "producto,precio,stock\npalta,1990,40\nmarraqueta,150,200"},
                 {"text": "marraqueta", "header": [True, {"absent": True}]})]),
      "es-CL", ["slang", "technical"], "CSV to markdown table"),

    O(I("single_es", "es",
        "Para las pruebas del sistema necesito tres identificadores únicos UUID, ¿me los generas porfa?",
        steps=[S("uuid_generator", {"count": 3}, {"count": 3})], auto_facts=False),
      "es-PE", ["polite"], "generate UUIDs"),

    O(I("single_es", "es",
        "I'm in Madrid for work pero mi familia está en Los Ángeles. ¿Qué hora es allá ahorita y cuántas horas les llevo?",
        steps=[S("trip_local_time", {"homeZone": "America/Los_Angeles"}, {"homeZone": "angeles"})]),
      "es-US", ["spanglish"], "local time vs home zone", "Spanglish, home zone in the US"),

    O(I("single_es", "es",
        "Mi doctora me dijo que caminara más. ¿Esta semana he caminado más o menos que antes? ¿Cuál fue mi mejor día?",
        steps=[S("weekly_activity", {}, {})]),
      "es-CO", ["indirect"], "weekly steps"),

    O(I("single_es", "es",
        "Compré unas ampolletas Philips Hue y no sé si el puente quedó conectado a la red. ¿Puedes buscar qué aparatos de casa inteligente hay en el wifi?",
        steps=[S("smart_home_hubs", {}, {})], facts=[["Hue"]]),
      "es-CL", ["chatty"], "smart home discovery", "Chilean 'ampolletas'"),

    O(I("single_es", "es",
        "voy a pedir un DiDi y no sé ni dónde estoy parada, cópiame la dirección pa pegarla en la app",
        steps=[S("copy_my_address", {}, {})], facts=[["Puerta del Sol", "Sol"]]),
      "es-MX", ["no-accents", "terse"], "copy current address"),

    O(I("single_es", "es",
        "che, copié la dirección del cumple de mi sobrino, ¿cuánto tardo en auto desde acá?",
        steps=[S("clipboard_place_eta", {"transport": "automobile"}, {"transport": ["auto", {"absent": True}]})],
        fixtures={"@clipboard": "Calle de Fuencarral 78"}, auto_facts=False, facts=[["3 min", "tres min"]]),
      "es-AR", ["voseo", "terse"], "ETA to copied address"),

    O(I("single_es", "es",
        "Tengo una captura de pantalla con un código QR que me mandaron por correo para la entrada, ¿me dices qué tiene?",
        steps=[S("photo_qr_read", {}, {})], fixtures={"@codes": "https://entradas.teleticket.pe/e/88213"},
        facts=[["teleticket"]]),
      "es-PE", ["polite"], "QR from screenshot"),

    O(I("single_es", "es",
        "Mira, en la mesa del restaurante hay un QR con el menú, escanéalo y si es un link ábrelo de una vez",
        steps=[S("qr_scan", {"open": True}, {"open": True})], fixtures={"@codes": "https://menu.lacasona.com/carta"},
        facts=[["lacasona", "abiert", "abri"]]),
      "es-VE", ["colloquial"], "scan and open QR link"),

    O(I("single_es", "es",
        "Tengo el libro de la facultad acá y quiero copiar un párrafo sin tipearlo, ¿abrís la cámara así lo selecciono?",
        steps=[S("scan_to_text", {}, {})], fixtures={"@scan": "plain"},
        auto_facts=False, facts=[["copi", "portapapeles"]]),
      "es-UY", ["voseo"], "camera text to clipboard"),

    O(I("single_es", "es",
        "Hoy tengo almuerzo y después pádel y me voy a pasar el día afuera. ¿Me avisás si tengo que cargar el celu antes de salir?",
        steps=[S("charge_before_you_go", {}, {})]),
      "es-AR", ["voseo", "chatty"], "charge before leaving"),

    O(I("single_es", "es",
        "Pucha, vi un afiche en la U y no quiero que se me pase: \"Muestra de cine chileno - viernes 11 de diciembre de 2026, 19:00\". ¿Me lo agregai al calendario?",
        steps=[S("scan_event_to_calendar",
                 {"text": "Muestra de cine chileno - viernes 11 de diciembre de 2026, 19:00"},
                 {"text": "cine chileno"})]),
      "es-CL", ["slang"], "poster text to calendar", "event text given instead of scanning"),

    O(I("single_es", "es",
        "ay no, me acabo de acordar que mi vuelo sale en 4 horas y no he hecho nada, ayúdame a organizarme para el aeropuerto: cuándo salir, la batería y lo que tengo que empacar",
        steps=[S("travel_day_pack", {"departsInMinutes": 240}, {"departsInMinutes": 240})]),
      "es-MX", ["dictation", "no-accents"], "travel day pack"),
]
