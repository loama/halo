"""OOD batch b1: single_en, one tool call each (EVAL ONLY: never put these items in a training file)."""
from ood_lib import I, O, S

WRITER = "claude-opus-5-5"
DATE = "2026-12-09"

ITEMS = [
    O(I("single_en", "en",
        "ok so my landlord sent me this wall of text and I just need the emails out of it, can you run "
        "[\\w.]+@[\\w.]+ over it: 'contact maria.p@fincas-sol.es for keys, or backup jorge@fincas-sol.es, "
        "NOT the old one admin@oldmail.com'",
        steps=[S("regex_test", {"pattern": "[\\w.]+@[\\w.]+", "text": "contact maria.p@fincas-sol.es for keys, or backup jorge@fincas-sol.es, NOT the old one admin@oldmail.com"},
                 {"pattern": "@", "text": "fincas"})],
        auto_facts=False, facts=[["maria.p@fincas"], ["jorge@fincas"], ["admin@oldmail"]]),
      "en", ["chatty", "code-in-prose"], "regex extract emails", "regex on a pasted message, request mid-sentence"),

    O(I("single_en", "en",
        "hey so instagram is taking forever to load photos and my sister's are loading fine on her phone "
        "is it my connection or what can you check what I'm on period",
        steps=[S("network_check_iphone", {}, {})], fixtures={"@network": "cellular lowdata"},
        auto_facts=False, facts=[["low data", "datos bajos"], ["cellular", "mobile data", "celular"]]),
      "en", ["dictation", "indirect"], "network diagnosis", "voice dictation with 'period', Low Data Mode fixture"),

    O(I("single_en", "en",
        "this config won't load and I'm losing my mind, where's the mistake? {\"name\": \"duo\", \"retries\": 3,, \"debug\": true}",
        steps=[S("json_format", {"text": "{\"name\": \"duo\", \"retries\": 3,, \"debug\": true}", "mode": "validate"},
                 {"text": "retries"})]),
      "en", ["frustrated", "developer"], "json find syntax error", "validate mode, error position must be reported"),

    O(I("single_en", "en",
        "can u squish this json onto one line for an env var pls\n{\n  \"region\": \"eu-west-1\",\n  \"replicas\": 2\n}",
        steps=[S("json_format", {"text": "{\n  \"region\": \"eu-west-1\",\n  \"replicas\": 2\n}", "mode": "minify"},
                 {"text": "region", "mode": "minify"})],
        auto_facts=False, facts=[["eu-west-1"]]),
      "en", ["typos", "slang"], "json minify", ""),

    O(I("single_en", "en",
        "my coworker left this on a sticky note on my monitor, I think it's base64? aG9sYSBjYWxhYmF6YQ== what does it say",
        steps=[S("base64_codec", {"text": "aG9sYSBjYWxhYmF6YQ==", "mode": "decode"},
                 {"text": "aG9sYSBjYWxhYmF6YQ", "mode": "decode"})],
        auto_facts=False, facts=[["hola calabaza"]]),
      "en", ["chatty", "indirect"], "base64 decode", ""),

    O(I("single_en", "en",
        "I need the url-safe base64 of the string user:pass+temp/1 for a query param",
        steps=[S("base64_codec", {"text": "user:pass+temp/1", "mode": "encode", "url_safe": True},
                 {"text": "user:pass+temp/1", "url_safe": True, "mode": [{"absent": True}, "encode"]})],
        auto_facts=False, facts=[["dXNlcjpwYXNzK3RlbXAvMQ"]]),
      "en", ["terse", "developer"], "base64 encode url-safe", "url_safe flag"),

    O(I("single_en", "en",
        "the brand guide only gives me hex, #1E90FF, and the slide software wants HSL. what's it in hsl?",
        steps=[S("color_convert", {"color": "#1E90FF"}, {"color": "1e90ff"})],
        auto_facts=False, facts=[["210"], ["56"]]),
      "en", ["chatty"], "color hex to hsl", ""),

    O(I("single_en", "en",
        "Would light grey text, #999999, on a plain white background pass accessibility for body copy? "
        "Our designer swears it's fine.",
        steps=[S("contrast_check", {"foreground": "#999999", "background": "#FFFFFF"},
                 {"foreground": "999", "background": ["fff", "white"]})]),
      "en", ["indirect", "formal"], "wcag contrast", "white given as a word"),

    O(I("single_en", "en",
        "turn 'Monthly Revenue By Region' into snake case for my column name",
        steps=[S("case_convert", {"text": "Monthly Revenue By Region", "to": "snake"},
                 {"text": "revenue", "to": "snake"})],
        auto_facts=False, facts=[["monthly_revenue_by_region"]]),
      "en", ["terse"], "case snake", ""),

    O(I("single_en", "en",
        "oye, the blog post is called 'Ten Things I Learned Moving To Madrid' and I need a url slug for it, "
        "porfa make it one",
        steps=[S("case_convert", {"text": "Ten Things I Learned Moving To Madrid", "to": "slug"},
                 {"text": "madrid", "to": ["slug", "kebab"]})],
        auto_facts=False, facts=[["ten-things-i-learned-moving-to-madrid"]]),
      "en", ["code-switching", "chatty"], "case slug", "Spanish fillers"),

    O(I("single_en", "en",
        "pasting from the spreadsheet, can you make it a markdown table for the README?\n"
        "city,team,headcount\nMadrid,Platform,12\nLisbon,Data,7",
        steps=[S("markdown_table", {"text": "city,team,headcount\nMadrid,Platform,12\nLisbon,Data,7"},
                 {"text": "lisbon", "header": [{"absent": True}, True]})],
        auto_facts=False, facts=[["| Madrid"], ["Lisbon"]]),
      "en", ["chatty", "developer"], "csv to markdown", ""),

    O(I("single_en", "en",
        "need three fresh uuids for the test fixtures",
        steps=[S("uuid_generator", {"count": 3}, {"count": 3})],
        auto_facts=False, facts=[]),
      "en", ["terse", "developer"], "uuid batch", ""),

    O(I("single_en", "en",
        "So we finally saw the flat in Lavapiés yesterday, it's small but the light is amazing and the bank already "
        "pre-approved us, the agent was super pushy though and kept saying other people were interested. Anyway "
        "before I get too excited: if we borrow 210000 at 3.1% over 25 years what would we actually pay each month?",
        steps=[S("loan_calculator", {"principal": 210000, "annual_rate": 3.1, "years": 25},
                 {"principal": 210000, "annual_rate": 3.1, "years": 25})]),
      "en", ["long-context", "buried"], "mortgage payment", "request at the end of a story"),

    O(I("single_en", "en",
        "okay quick one my doctor keeps nagging me about walking more which day this week did I actually walk the most "
        "and am I doing better or worse than at the start of the week",
        steps=[S("weekly_activity", {}, {})], auto_facts=False, facts=[["Wed", "Wednesday"], ["12,050", "12050", "12.050"]]),
      "en", ["dictation", "chatty"], "weekly steps best day", "run-on dictation"),

    O(I("single_en", "en",
        "I just copied the link my friend sent for her place. how long would it take me to drive there from here?",
        steps=[S("clipboard_place_eta", {}, {"transport": [{"absent": True}, "auto", "car", "driv"]})],
        fixtures={"@clipboard": "https://maps.apple.com/?ll=40.4113,-3.7077&q=Calle%20de%20Toledo%2015"},
        auto_facts=False, facts=[["4 min", "4 minutes", "four minutes"]]),
      "en", ["indirect"], "clipboard place eta", "destination is in the clipboard"),

    O(I("single_en", "en",
        "whatever I just copied, make it a reminder for tomorrow at 6 in the evening",
        steps=[S("clipboard_to_reminder", {"due": "2026-12-06T18:00"}, {"due": {"re": r"2026-12-06t18"}})],
        fixtures={"@clipboard": "Pick up the dry cleaning, ticket 4471"},
        auto_facts=False, facts=[["dry cleaning"]]),
      "en", ["terse"], "clipboard to reminder", "relative date resolved to a timestamp"),

    O(I("single_en", "en",
        "there's a QR in a screenshot i took of the concert flyer, can you tell me what it is",
        steps=[S("photo_qr_read", {}, {})],
        fixtures={"@codes": "https://entradas.salaclamores.es/t/88213"}),
      "en", ["typos"], "qr from photo", "photo, not the camera"),

    O(I("single_en", "en",
        "the restaurant table has one of those qr codes for the menu, scan it for me and open the link if it is one",
        steps=[S("qr_scan", {"open": True}, {"open": True})],
        fixtures={"@codes": "https://lacasadelmenu.es/carta"}),
      "en", ["chatty"], "qr scan open", "open flag"),

    O(I("single_en", "en",
        "my eyes are wrecked after the night shift, read this out to me in a Spanish voice please: "
        "La reunión del lunes se pasa a las once.",
        steps=[S("read_aloud", {"text": "La reunión del lunes se pasa a las once.", "language": "es-ES"},
                 {"text": "reunion", "language": [{"re": r"^es"}]})],
        auto_facts=False, facts=[]),
      "en", ["code-switching", "chatty"], "read aloud spanish voice", "language arg"),

    O(I("single_en", "en",
        "got my boarding pass on paper at the desk, can you read it and remind me before boarding",
        steps=[S("boarding_pass_scan", {}, {"text": {"absent": True}})],
        fixtures={"@scan": "flight"}),
      "en", ["terse"], "boarding pass scan", "scan fixture"),

    O(I("single_en", "en",
        "I'd like my phone to start keeping track of the places I go, just on the device, nothing in the cloud",
        steps=[S("start_place_tracking", {"on": True}, {"on": [{"absent": True}, True]})],
        auto_facts=False, facts=[]),
      "en", ["formal", "indirect"], "place tracking on", ""),

    O(I("single_en", "en",
        "how much have I spent in receipts so far this month? the december ones",
        steps=[S("receipt_to_expense", {"action": "summary", "month": "2026-12"},
                 {"action": "summary", "month": [{"absent": True}, "2026-12"]})],
        fixtures={"@store.receipt_to_expense": {"log": [
            {"merchant": "MERCADONA", "date": "2026-12-04", "total": 12.4, "currency": "EUR"},
            {"merchant": "FARMACIA SOL", "date": "2026-12-02", "total": 8.75, "currency": "EUR"},
            {"merchant": "EL CORTE INGLES", "date": "2026-11-28", "total": 46.9, "currency": "EUR"}]}},
        auto_facts=False, facts=[["21.15", "21,15"]]),
      "en", ["chatty"], "expense month summary", "stored expenses fixture"),

    O(I("single_en", "en",
        "Groceries receipt in hand, log it as an expense for me before I lose it",
        steps=[S("receipt_to_expense", {"action": "scan"}, {"action": [{"absent": True}, "scan"]})],
        fixtures={"@scan": "receipt"}),
      "en", ["terse"], "receipt scan expense", ""),

    O(I("single_en", "en",
        "flight's not in my calendar but it leaves in about 3 hours from Barajas, sort out the whole leaving-for-the-airport thing",
        steps=[S("travel_day_pack", {"departsInMinutes": 180}, {"departsInMinutes": 180})],
        auto_facts=False, facts=[["10:54"]]),
      "en", ["chatty", "slang"], "travel day pack", "hours given, minutes needed"),

    O(I("single_en", "en",
        "I'm terrible with birthdays. anyone in my contacts with one in the next week? set reminders for them",
        steps=[S("birthday_reminders", {"days": 7}, {"days": 7})]),
      "en", ["chatty", "self-deprecating"], "birthday reminders", "days arg from 'next week'"),

    O(I("single_en", "en",
        "Battery's looking grim and I've got plans later today. Can you nudge me to plug it in before I have to head out for the first one?",
        steps=[S("charge_before_you_go", {}, {})], auto_facts=False, facts=[["18"], ["Lunch with Laura", "lunch"]]),
      "en", ["indirect", "chatty"], "charge before event", ""),

    O(I("single_en", "en",
        "the airbnb host taped a wifi QR to the fridge, can you get me the password off it",
        steps=[S("wifi_qr_password", {}, {})], fixtures={"@codes": "WIFI:S:Casa;T:WPA;P:secret123;;"}),
      "en", ["chatty"], "wifi qr password", ""),

    O(I("single_en", "en",
        "there's a flamenco poster at the bar, I typed out what it says, can you put it in my calendar?\n"
        "NOCHE FLAMENCA\nTaberna El Cardenal\n11/12/2026 21:30",
        steps=[S("scan_event_to_calendar", {"text": "NOCHE FLAMENCA\nTaberna El Cardenal\n11/12/2026 21:30"},
                 {"text": "flamenca"})],
        auto_facts=False, facts=[["flamenca"], ["11", "December"]]),
      "en", ["chatty", "code-switching"], "poster to calendar", "text given instead of scan"),

    O(I("single_en", "en",
        "pick out the text from that photo of the whiteboard and put it on my clipboard",
        steps=[S("photo_text_extract", {}, {"copy": [{"absent": True}, True]})], auto_facts=False, facts=[["Hello from Duo"]]),
      "en", ["terse"], "photo ocr", ""),

    O(I("single_en", "en",
        "my uber driver keeps calling saying he can't find me 🙄 copy where I am so I can paste it to him",
        steps=[S("copy_my_address", {}, {})]),
      "en", ["chatty", "emoji"], "copy address", ""),

    O(I("single_en", "en",
        "Hola! I'm at the checkout with the paper receipt and my flatmate wants the details in our group chat. "
        "Let me point the camera at it and grab the text for me so I can paste it there, please.",
        steps=[S("scan_to_text", {}, {})], auto_facts=False, facts=[["MERCADONA", "Mercadona"]]),
      "en", ["code-switching", "chatty"], "camera text to clipboard", "receipt text, not an expense"),

    O(I("single_en", "en",
        "be honest with me, over the last two days how much of my time was I actually walking versus sitting around",
        steps=[S("activity_breakdown", {"hours": 48}, {"hours": 48})]),
      "en", ["chatty", "indirect"], "activity breakdown", "hours from 'two days'"),

    O(I("single_en", "en",
        "is the hue bridge even showing up on the network? check what smart home stuff is on the wifi",
        steps=[S("smart_home_hubs", {}, {})]),
      "en", ["chatty"], "smart home discovery", ""),

    O(I("single_en", "en",
        "where did I spend my time since yesterday morning, like which places and how long",
        steps=[S("visit_timeline", {"hours": 24}, {})]),
      "en", ["indirect"], "visit timeline", ""),

    O(I("single_en", "en",
        "my mum lives in new york and i never remember the difference, whats the time here and how far ahead "
        "am i compared to new york time",
        steps=[S("trip_local_time", {"homeZone": "America/New_York"}, {"homeZone": "new_york"})],
        auto_facts=False, facts=[["10:30"], ["6 h", "6 hours", "six hours", "6-hour"]]),
      "en", ["typos", "chatty"], "local time vs home zone", "homeZone that isn't Madrid"),

    O(I("single_en", "en",
        "my friend's coming from Atocha, find us a cafe halfway so neither of us walks more than the other",
        steps=[S("meet_halfway", {"place": "Atocha", "what": "cafe"}, {"place": "atocha"})]),
      "en", ["chatty"], "meet halfway", ""),
]
