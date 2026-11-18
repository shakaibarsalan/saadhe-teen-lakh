"""Deterministic normalizer: Hindustani quantity text -> exact value.

Written separately from quantity.value() so the two can cross-check each
other in tests. It is also the core of the "normalizer as an MCP tool" fix.
Works on the quantity span (e.g. "paune do lakh"), in any of the 3 scripts.
"""
from __future__ import annotations

import re
from fractions import Fraction

from .lexicon import DAYPART_HOURS, EXTRA_ROMAN, NUM, WORD, fix_urdu, nfc

_DELTA = {"sawa": Fraction(1, 4), "saadhe": Fraction(1, 2), "paune": Fraction(-1, 4)}
_ABS = {"derh": Fraction(3, 2), "dhai": Fraction(5, 2)}
_SCALE = {"hazaar": 1000, "lakh": 100_000, "crore": 10_000_000}


def _build_reverse():
    rev: dict[str, object] = {}
    for table in (NUM, WORD):
        for key, by_script in table.items():
            for fs in by_script.values():
                for f in fs:
                    f = f.lower()
                    if f in rev and rev[f] != key:
                        raise ValueError(f"lexicon collision: {f!r} -> {rev[f]} and {key}")
                    rev[f] = key
    for key, extra in EXTRA_ROMAN.items():
        for f in extra:
            if f in rev and rev[f] != key:
                raise ValueError(f"extra form collision: {f!r}")
            rev[f] = key
    return rev


REVERSE = _build_reverse()
_MAXW = max(len(k.split()) for k in REVERSE)
_DIG = re.compile(r"^\d[\d,]*(\.\d+)?$")


def tokenize(text: str) -> list:
    text = fix_urdu(text) if re.search(r"[؀-ۿ]", text) else nfc(text)
    words = re.findall(r"\d[\d,]*(?:\.\d+)?|[^\s\d،,.!?:;]+", text.lower())
    out, i = [], 0
    while i < len(words):
        for w in range(min(_MAXW, len(words) - i), 0, -1):
            cand = " ".join(words[i:i + w])
            if cand in REVERSE:
                out.append(REVERSE[cand])
                i += w
                break
            if w == 1 and _DIG.match(cand):
                out.append(Fraction(cand.replace(",", "")))
                i += 1
                break
        else:
            out.append(("?", words[i]))
            i += 1
    return out


def _is_num(t) -> bool:
    return isinstance(t, (int, Fraction)) and not isinstance(t, bool)


def parse_amount(text: str) -> int:
    toks = [t for t in tokenize(text) if t != "rupay"]
    total, group, mult = Fraction(0), Fraction(0), None
    i = 0
    while i < len(toks):
        t = toks[i]
        if t in _ABS:
            mult = _ABS[t]
        elif t in _DELTA:
            nxt = toks[i + 1] if i + 1 < len(toks) else None
            if _is_num(nxt):
                mult = Fraction(nxt) + _DELTA[t]
                i += 1
            else:
                mult = 1 + _DELTA[t]
        elif _is_num(t):
            mult = (mult or 0) + Fraction(t)
        elif t == "sau":
            group += (mult if mult is not None else 1) * 100
            mult = None
        elif t in _SCALE:
            s = group + (mult or 0)
            total += (s if s else 1) * _SCALE[t]
            group, mult = Fraction(0), None
        else:
            raise ValueError(f"unexpected token {t!r} in {text!r}")
        i += 1
    total += group + (mult or 0)
    if total.denominator != 1:
        raise ValueError(f"non-integer {total}")
    return int(total)


def parse_time(text: str) -> str:
    """'shaam paune saat baje' -> '18:45'. Needs a day-part word."""
    toks = [t for t in tokenize(text) if t not in ("baje", "minute") and not (isinstance(t, tuple))]
    dp = next(t for t in toks if t in DAYPART_HOURS)
    rest = [t for t in toks if t != dp]
    if rest and rest[0] in _ABS:
        h, m = (1, 30) if rest[0] == "derh" else (2, 30)
    elif rest and rest[0] in _DELTA:
        x = int(rest[1])
        h, m = {"sawa": (x, 15), "saadhe": (x, 30), "paune": ((x - 1) or 12, 45)}[rest[0]]
    elif "bajkar" in rest:
        h, m = int(rest[0]), int(rest[2])
    elif "bajne_mein" in rest:
        h, m = (int(rest[0]) - 1) or 12, 60 - int(rest[2])
    else:
        h, m = int(rest[0]), 0
    return f"{DAYPART_HOURS[dp][h]:02d}:{m:02d}"


def parse_time_digits(text: str) -> str:
    """'subah 10:30 baje' -> '10:30' using the day-part word."""
    m = re.search(r"(\d{1,2}):(\d{2})", text)
    toks = tokenize(text.replace(m.group(0), " "))
    dp = next(t for t in toks if t in DAYPART_HOURS)
    return f"{DAYPART_HOURS[dp][int(m.group(1))]:02d}:{m.group(2)}"
