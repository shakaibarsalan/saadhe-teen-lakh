"""Tool schemas and request templates in three parallel scripts.

Template i in one script is a translation of template i in the others, so
items can be paired across scripts. Naturalness was checked
with a reference check and model judges (VALIDATION.md); there was no native-speaker review.
"""
from __future__ import annotations

TOOLS = [
    {
        "name": "send_money",
        "description": "Send money to a contact from the user's wallet.",
        "parameters": {
            "type": "object",
            "properties": {
                "recipient": {"type": "string", "description": "Contact name"},
                "amount": {"type": "integer", "description": "Amount in rupees, as a plain integer"},
            },
            "required": ["recipient", "amount"],
        },
    },
    {
        "name": "book_tickets",
        "description": "Book tickets for an event.",
        "parameters": {
            "type": "object",
            "properties": {
                "event": {"type": "string"},
                "count": {"type": "integer", "description": "Number of tickets"},
            },
            "required": ["event", "count"],
        },
    },
    {
        "name": "set_reminder",
        "description": "Set a reminder at a date and time.",
        "parameters": {
            "type": "object",
            "properties": {
                "date": {"type": "string", "description": "YYYY-MM-DD"},
                "time": {"type": "string", "description": "24-hour HH:MM"},
                "text": {"type": "string"},
            },
            "required": ["date", "time", "text"],
        },
    },
    {
        "name": "add_calendar_entry",
        "description": "Add an entry to the user's calendar for a past or future day.",
        "parameters": {
            "type": "object",
            "properties": {
                "date": {"type": "string", "description": "YYYY-MM-DD"},
                "title": {"type": "string"},
            },
            "required": ["date", "title"],
        },
    },
]

# ------------------------------------------------------------------ fillers
# (roman, urdu, hindi)
NAMES = [
    ("Ali", "علی", "अली"), ("Sara", "سارہ", "सारा"), ("Imran", "عمران", "इमरान"),
    ("Ayesha", "عائشہ", "आयशा"), ("Bilal", "بلال", "बिलाल"), ("Zainab", "زینب", "ज़ैनब"),
    ("Hamza", "حمزہ", "हमज़ा"), ("Kabir", "کبیر", "कबीर"), ("Neha", "نیہا", "नेहा"),
    ("Sameer", "سمیر", "समीर"), ("Fatima", "فاطمہ", "फ़ातिमा"), ("Rehan", "ریحان", "रेहान"),
]
EVENTS = [  # all take "ke liye" / "ki seatein" without oblique change
    ("cricket match", "کرکٹ میچ", "क्रिकेट मैच"), ("film", "فلم", "फ़िल्म"),
    ("concert", "کنسرٹ", "कॉन्सर्ट"), ("show", "شو", "शो"),
]
TASKS = [  # feminine nouns: "{task} ki yaad", "{task} hai"
    ("meeting", "میٹنگ", "मीटिंग"), ("class", "کلاس", "क्लास"),
    ("flight", "فلائٹ", "फ़्लाइट"), ("appointment", "اپائنٹمنٹ", "अपॉइंटमेंट"),
]
PLACES = [
    ("doctor ke paas", "ڈاکٹر کے پاس", "डॉक्टर के पास"), ("bank", "بینک", "बैंक"),
    ("Lahore", "لاہور", "लाहौर"), ("office", "آفس", "ऑफ़िस"),
]
CAL_EVENTS = [  # feminine: "hui thi" / "hogi"
    ("meeting", "میٹنگ", "मीटिंग"), ("party", "پارٹی", "पार्टी"), ("class", "کلاس", "क्लास"),
]
PAR = {"rom": "par", "ur": "پر", "hi": "पर"}

# ---------------------------------------------------------------- templates
T_SEND = {
    "rom": [
        "{NAME} ko {AMT} bhej do",
        "{NAME} ke account mein {AMT} transfer kar dein",
        "mujhe {NAME} ko {AMT} dene hain, abhi bhej dein",
        "{NAME} ka udhaar wapas karna hai, {AMT} bhej do",
        "{AMT} {NAME} ko send kar do please",
    ],
    "ur": [
        "{NAME} کو {AMT} بھیج دو",
        "{NAME} کے اکاؤنٹ میں {AMT} ٹرانسفر کر دیں",
        "مجھے {NAME} کو {AMT} دینے ہیں، ابھی بھیج دیں",
        "{NAME} کا ادھار واپس کرنا ہے، {AMT} بھیج دو",
        "{AMT} {NAME} کو سینڈ کر دو پلیز",
    ],
    "hi": [
        "{NAME} को {AMT} भेज दो",
        "{NAME} के अकाउंट में {AMT} ट्रांसफ़र कर दें",
        "मुझे {NAME} को {AMT} देने हैं, अभी भेज दें",
        "{NAME} का उधार वापस करना है, {AMT} भेज दो",
        "{AMT} {NAME} को सेंड कर दो प्लीज़",
    ],
}
T_TICKETS = {
    "rom": [
        "{EVENT} ke liye {N} tickets book kar do",
        "humein {EVENT} ki {N} seatein chahiyein, book kar dein",
        "{N} log hain, {EVENT} ke tickets book karwa do",
    ],
    "ur": [
        "{EVENT} کے لیے {N} ٹکٹ بک کر دو",
        "ہمیں {EVENT} کی {N} سیٹیں چاہییں، بک کر دیں",
        "{N} لوگ ہیں، {EVENT} کے ٹکٹ بک کروا دو",
    ],
    "hi": [
        "{EVENT} के लिए {N} टिकट बुक कर दो",
        "हमें {EVENT} की {N} सीटें चाहिए, बुक कर दें",
        "{N} लोग हैं, {EVENT} के टिकट बुक करवा दो",
    ],
}
T_REMIND = {  # TIME_P = time + "par" for minute-style phrases
    "rom": [
        "{DAY} {TIME_P} {TASK} ki yaad dila dena",
        "{DAY} {TIME} ka reminder laga do, {TASK} hai",
        "{TASK} {DAY} {TIME_P} hai, reminder set kar do",
    ],
    "ur": [
        "{DAY} {TIME_P} {TASK} کی یاد دلا دینا",
        "{DAY} {TIME} کا ریمائنڈر لگا دو، {TASK} ہے",
        "{TASK} {DAY} {TIME_P} ہے، ریمائنڈر سیٹ کر دو",
    ],
    "hi": [
        "{DAY} {TIME_P} {TASK} की याद दिला देना",
        "{DAY} {TIME} का रिमाइंडर लगा दो, {TASK} है",
        "{TASK} {DAY} {TIME_P} है, रिमाइंडर सेट कर दो",
    ],
}
T_CAL = {  # (past, future) pairs, identical except for tense morphology
    "rom": [
        ("main {DAY} {PLACE} gaya tha, calendar mein likh lo",
         "main {DAY} {PLACE} jaunga, calendar mein likh lo"),
        ("{DAY} {EVENT} hui thi, calendar mein entry kar do",
         "{DAY} {EVENT} hogi, calendar mein entry kar do"),
        ("yaad rakhna, {DAY} {PERSON} se mulaqat hui thi, calendar mein likh do",
         "yaad rakhna, {DAY} {PERSON} se mulaqat hogi, calendar mein likh do"),
    ],
    "ur": [
        ("میں {DAY} {PLACE} گیا تھا، کیلنڈر میں لکھ لو",
         "میں {DAY} {PLACE} جاؤں گا، کیلنڈر میں لکھ لو"),
        ("{DAY} {EVENT} ہوئی تھی، کیلنڈر میں انٹری کر دو",
         "{DAY} {EVENT} ہو گی، کیلنڈر میں انٹری کر دو"),
        ("یاد رکھنا، {DAY} {PERSON} سے ملاقات ہوئی تھی، کیلنڈر میں لکھ دو",
         "یاد رکھنا، {DAY} {PERSON} سے ملاقات ہو گی، کیلنڈر میں لکھ دو"),
    ],
    "hi": [
        ("मैं {DAY} {PLACE} गया था, कैलेंडर में लिख लो",
         "मैं {DAY} {PLACE} जाऊँगा, कैलेंडर में लिख लो"),
        ("{DAY} {EVENT} हुई थी, कैलेंडर में एंट्री कर दो",
         "{DAY} {EVENT} होगी, कैलेंडर में एंट्री कर दो"),
        ("याद रखना, {DAY} {PERSON} से मुलाक़ात हुई थी, कैलेंडर में लिख दो",
         "याद रखना, {DAY} {PERSON} से मुलाक़ात होगी, कैलेंडर में लिख दो"),
    ],
}

SCRIPT_IDX = {"rom": 0, "ur": 1, "hi": 2}


def pick(filler: tuple, script: str) -> str:
    return filler[SCRIPT_IDX[script]]


SYSTEM_PROMPT = (
    "You are a phone assistant for a user in Pakistan or India. Today is {weekday}, {date}. "
    "You can call exactly one of these tools:\n{tools}\n"
    "Read the user's request and reply with ONLY a JSON object of the form "
    '{{"name": "<tool name>", "arguments": {{...}}}}. '
    "Amounts and counts must be plain integers, dates YYYY-MM-DD, times 24-hour HH:MM. "
    "Do not add any other text."
)
