"""Hindustani quantity lexicon in three scripts.

Scripts:
  ur  = Urdu in Perso-Arabic script (rendered in Nastaliq)
  rom = Roman Urdu (Latin script, Pakistani spelling habits, with variants)
  hi  = Hindi in Devanagari

Every list puts the canonical form first; the rest are attested-looking
variants. STATUS: drafted by Claude on 17 Nov 2026, NOT YET VALIDATED by the
native speaker. validation/lexicon_sheet.xlsx is the checklist.
"""
from __future__ import annotations

import unicodedata

# ---------------------------------------------------------------- numerals 1-99
# value: (urdu forms, roman urdu forms, hindi forms)
_NUM = {
    1: ("ایک", "ek aik ik", "एक"),
    2: ("دو", "do", "दो"),
    3: ("تین", "teen tin", "तीन"),
    4: ("چار", "chaar char", "चार"),
    5: ("پانچ", "paanch panch", "पाँच पांच"),
    6: ("چھ|چھے", "chhe chay chhay che chhah", "छह छः छे"),
    7: ("سات", "saat sat", "सात"),
    8: ("آٹھ", "aath aat ath", "आठ"),
    9: ("نو", "nau no naw", "नौ"),
    10: ("دس", "das dus", "दस"),
    11: ("گیارہ", "gyarah gyara giyarah gyaarah", "ग्यारह"),
    12: ("بارہ", "barah bara baarah baara", "बारह"),
    13: ("تیرہ", "terah tera tairah", "तेरह"),
    14: ("چودہ", "chaudah chauda chodah chowdah", "चौदह"),
    15: ("پندرہ", "pandrah pandra", "पंद्रह पन्द्रह"),
    16: ("سولہ", "solah sola", "सोलह"),
    17: ("سترہ", "satrah satra sattrah", "सत्रह"),
    18: ("اٹھارہ", "atharah athara athaara", "अठारह"),
    19: ("انیس", "unees unnees unnis unis", "उन्नीस"),
    20: ("بیس", "bees bis", "बीस"),
    21: ("اکیس", "ikkees ikees ikis", "इक्कीस"),
    22: ("بائیس", "baees bais baais", "बाईस"),
    23: ("تئیس|تیئس", "teyees teis taees tais", "तेईस"),
    24: ("چوبیس", "chaubees chobees chobis", "चौबीस"),
    25: ("پچیس", "pachees pachchees pachis", "पच्चीस"),
    26: ("چھبیس", "chhabbees chabbees chabbis", "छब्बीस"),
    27: ("ستائیس", "sattaees sataees sattais", "सत्ताईस"),
    28: ("اٹھائیس", "athaees atthaees athais", "अट्ठाईस"),
    29: ("انتیس", "untees untis", "उनतीस"),
    30: ("تیس", "tees tis", "तीस"),
    31: ("اکتیس", "iktees iktis ikattees", "इकतीस"),
    32: ("بتیس", "battees batees battis", "बत्तीस"),
    33: ("تینتیس", "tentees taintees tentis", "तैंतीस"),
    34: ("چونتیس", "chauntees chontees chontis", "चौंतीस"),
    35: ("پینتیس", "paintees pentees paintis", "पैंतीस"),
    36: ("چھتیس", "chhattees chattees chattis", "छत्तीस"),
    37: ("سینتیس", "saintees sentees saintis", "सैंतीस"),
    38: ("اڑتیس", "artees adtees arhtees", "अड़तीस"),
    39: ("انتالیس", "untalees untalis untaalees", "उनतालीस"),
    40: ("چالیس", "chaalees chalees chalis", "चालीस"),
    41: ("اکتالیس", "iktalees iktalis", "इकतालीस"),
    42: ("بیالیس", "bayalees beyalees byalees bayalis", "बयालीस"),
    43: ("تینتالیس", "tentalees taintalees tentalis", "तैंतालीस"),
    44: ("چوالیس", "chawalees chauwalees chawalis", "चवालीस चौवालीस"),
    45: ("پینتالیس", "paintalees pentalees paintalis", "पैंतालीस"),
    46: ("چھیالیس", "chhiyalees chiyalees chhiyalis", "छियालीस"),
    47: ("سینتالیس", "saintalees sentalees saintalis", "सैंतालीस"),
    48: ("اڑتالیس", "artalees adtalees artalis", "अड़तालीस"),
    49: ("انچاس", "unchaas unchas unanchas", "उनचास"),
    50: ("پچاس", "pachaas pachas", "पचास"),
    51: ("اکیاون", "ikyawan ikiawan ikyavan", "इक्यावन"),
    52: ("باون", "bawan baawan bavan", "बावन"),
    53: ("ترپن تریپن", "tirpan terpan tripan", "तिरपन तिरेपन"),
    54: ("چون", "chauwan chawan chovan", "चौवन चौव्वन"),
    55: ("پچپن", "pachpan", "पचपन"),
    56: ("چھپن", "chhappan chappan", "छप्पन"),
    57: ("ستاون", "sattawan satawan sattavan", "सत्तावन"),
    58: ("اٹھاون", "athawan atthawan athavan", "अट्ठावन"),
    59: ("انسٹھ", "unsath unsaath unsatth", "उनसठ"),
    60: ("ساٹھ", "saath sath", "साठ"),
    61: ("اکسٹھ", "iksath iksaath", "इकसठ"),
    62: ("باسٹھ", "baasath basath", "बासठ"),
    63: ("ترسٹھ تریسٹھ", "tirsath tresath tirsaath", "तिरसठ तिरेसठ"),
    64: ("چونسٹھ", "chaunsath chonsath", "चौंसठ"),
    65: ("پینسٹھ", "painsath pensath", "पैंसठ"),
    66: ("چھیاسٹھ", "chhiyasath chiyasath", "छियासठ"),
    67: ("سڑسٹھ", "sarsath sadsath", "सड़सठ"),
    68: ("اڑسٹھ", "arsath adsath", "अड़सठ"),
    69: ("انہتر", "unhattar unhatar", "उनहत्तर"),
    70: ("ستر", "sattar satar", "सत्तर"),
    71: ("اکہتر", "ikhattar ikahattar", "इकहत्तर"),
    72: ("بہتر", "bahattar behattar", "बहत्तर"),
    73: ("تہتر", "tihattar tehattar", "तिहत्तर"),
    74: ("چوہتر", "chauhattar chohattar", "चौहत्तर"),
    75: ("پچھتر پچہتر", "pachhattar pachattar", "पचहत्तर"),
    76: ("چھہتر", "chhihattar chehattar", "छिहत्तर"),
    77: ("ستتر ستہتر", "satattar sathattar", "सतहत्तर"),
    78: ("اٹھتر اٹھہتر", "athattar athhattar", "अठहत्तर"),
    79: ("اناسی انیاسی", "unaasi unasi unnasi", "उनासी उन्यासी"),
    80: ("اسی", "assi assee asi", "अस्सी"),
    81: ("اکیاسی", "ikyaasi ikyasi ikiasi", "इक्यासी"),
    82: ("بیاسی", "bayaasi beyasi byasi", "बयासी"),
    83: ("تراسی", "tiraasi tirasi", "तिरासी"),
    84: ("چوراسی", "chauraasi chaurasi chorasi", "चौरासी"),
    85: ("پچاسی", "pachaasi pachasi", "पचासी"),
    86: ("چھیاسی", "chhiyaasi chiyasi", "छियासी"),
    87: ("ستاسی", "sattaasi sattasi", "सत्तासी"),
    88: ("اٹھاسی", "athaasi athasi", "अट्ठासी"),
    89: ("نواسی", "nawaasi nawasi navasi", "नवासी"),
    90: ("نوے", "nawway nawwe nawe navve", "नब्बे"),
    91: ("اکانوے اکیانوے", "ikaanway ikanwe ikyanwe", "इक्यानवे इक्यानबे"),
    92: ("بانوے", "baanway banwe", "बानवे बानबे"),
    93: ("ترانوے", "tiraanway tiranwe", "तिरानवे तिरानबे"),
    94: ("چورانوے", "chauraanway choranwe", "चौरानवे चौरानबे"),
    95: ("پچانوے", "pachaanway pachanwe", "पचानवे पंचानवे पंचानबे"),
    96: ("چھیانوے", "chhiyaanway chiyanwe", "छियानवे छियानबे"),
    97: ("ستانوے", "sattaanway sattanwe", "सत्तानवे सत्तानबे"),
    98: ("اٹھانوے", "athaanway athanwe", "अट्ठानवे अट्ठानबे"),
    99: ("ننانوے", "ninaanway ninnanway ninanwe", "निन्यानवे निन्यानबे"),
}

# --------------------------------------------------------- other word classes
# key: (urdu forms, roman forms, hindi forms)
_WORDS = {
    # scales
    "sau": ("سو", "sau so sou", "सौ"),
    "hazaar": ("ہزار", "hazaar hazar hajar", "हज़ार हजार"),
    "lakh": ("لاکھ", "lakh lac laakh", "लाख"),
    "crore": ("کروڑ", "crore karor karod caror", "करोड़"),
    # fractional multipliers
    "sawa": ("سوا", "sawa sava swa", "सवा"),
    "saadhe": ("ساڑھے", "saadhe sadhe saarhe saray sarhe", "साढ़े"),
    "paune": ("پونے", "paune pone ponay paunay", "पौने"),
    "derh": ("ڈیڑھ", "derh dedh dairh", "डेढ़"),
    "dhai": ("ڈھائی|اڑھائی", "dhai dhaai arhai adhai", "ढाई अढ़ाई"),
    # money
    "rupay": ("روپے", "rupay rupaye rupees", "रुपये रुपए"),
    # clock
    "baje": ("بجے", "baje bajay", "बजे"),
    "bajkar": ("بج کر|", "baj kar|bajkar|baj ke", "बजकर|बज कर"),
    "bajne_mein": ("بجنے میں|", "bajne mein|bajne main|bajne me", "बजने में|"),
    "minute": ("منٹ", "minute mint", "मिनट"),
    # parts of day
    "subah": ("صبح", "subah subha", "सुबह"),
    "dopahar": ("دوپہر", "dopahar dopehar", "दोपहर"),
    "shaam": ("شام", "shaam sham", "शाम"),
    "raat": ("رات", "raat rat", "रात"),
    # deictic days
    "aaj": ("آج", "aaj aj", "आज"),
    "kal": ("کل", "kal", "कल"),
    "parson": ("پرسوں", "parson parsoon parso", "परसों"),
}

# Extra spellings accepted by the parser only (never generated). Added from the
# validation judges' "missing spelling" lists (both judges agreed), 18 Nov 2026.
# Kept separate so generation (and every validated item) stays unchanged.
EXTRA_ROMAN = {
    57: ["satavan"], 82: ["bayasi"], 87: ["satasi"], 88: ["atthaasi"], 90: ["nabbe"],
    91: ["ikyanve"], 92: ["banve", "baanve"], 93: ["tiranve"], 95: ["pachanve", "panchanve"],
    96: ["chhiyanve"], 97: ["sattanve"], 98: ["atthanve"], 99: ["ninyanve"], 71: ["ekhattar"],
    77: ["satahattar"], 31: ["ektees"], "baje": ["bajey"],
}
# Generation rule (validation, 18 Nov): edit variant lists IN PLACE only (same length,
# same order of entries) so the random stream, and therefore every other item, is unchanged.

SCRIPTS = ("ur", "rom", "hi")

# Urdu must use Urdu letters, not their Arabic look-alikes.
_URDU_FIX = {"ي": "ی", "ى": "ی", "ك": "ک", "ه": "ہ"}


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def fix_urdu(s: str) -> str:
    return nfc("".join(_URDU_FIX.get(c, c) for c in s))


def _split(raw: str, script: str) -> list[str]:
    # Forms are separated by spaces; an entry containing '|' is split on '|'
    # only, so multi-word forms ("baj kar") must be written with '|'.
    parts = raw.split("|") if "|" in raw else raw.split()
    out = [p.strip() for p in parts if p.strip()]
    if script == "ur":
        out = [fix_urdu(p) for p in out]
    else:
        out = [nfc(p) for p in out]
    return out


def _build(table):
    res = {}
    for key, (ur, rom, hi) in table.items():
        res[key] = {"ur": _split(ur, "ur"), "rom": _split(rom, "rom"), "hi": _split(hi, "hi")}
    return res


NUM = _build(_NUM)  # NUM[39]["rom"] -> ["untalees", "untalis", "untaalees"]
WORD = _build(_WORDS)

FRACTIONS = {"sawa": ("add", 1, 4), "saadhe": ("add", 1, 2), "paune": ("add", -1, 4),
             "derh": ("abs", 3, 2), "dhai": ("abs", 5, 2)}
SCALES = {"sau": 100, "hazaar": 1000, "lakh": 100_000, "crore": 10_000_000}
DAYPART_HOURS = {  # 12-hour clock hours a day-part word can carry, mapped to 24h
    "subah": {5: 5, 6: 6, 7: 7, 8: 8, 9: 9, 10: 10, 11: 11},
    "dopahar": {12: 12, 1: 13, 2: 14, 3: 15},
    "shaam": {4: 16, 5: 17, 6: 18, 7: 19},
    "raat": {8: 20, 9: 21, 10: 22, 11: 23},
}
DAY_OFFSET = {"aaj": 0, "kal": 1, "parson": 2}


def forms(key, script: str) -> list[str]:
    table = NUM if isinstance(key, int) else WORD
    return table[key][script]


def canonical(key, script: str) -> str:
    return forms(key, script)[0]
