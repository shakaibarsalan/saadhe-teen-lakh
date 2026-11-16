"""Abstract quantity specs, their exact values, and surface realisation.

A spec is a tuple of tokens. Tokens:
  ("num", n)        n in 1..99, realised as a number word
  ("dig", "3.5")    digits, realised as-is (ASR-style mixed forms)
  ("frac", name)    sawa | saadhe | paune | derh | dhai
  ("scale", name)   sau | hazaar | lakh | crore

value() computes the gold value from the spec with exact fractions. It never
looks at surface text, so gold labels are correct by construction. The parser
in normalize.py is a separate implementation used to cross-check.
"""
from __future__ import annotations

import random
from fractions import Fraction

from .lexicon import FRACTIONS, SCALES, forms

Spec = tuple


def _frac_mult(name: str, base: Fraction | None) -> Fraction:
    kind, a, b = FRACTIONS[name]
    if kind == "abs":
        if base is not None:
            raise ValueError(f"{name} takes no number")
        return Fraction(a, b)
    if base is None:  # bare "sawa lakh" = 1.25 lakh
        if name != "sawa":
            raise ValueError(f"bare {name} not allowed")
        base = Fraction(1)
    if name == "saadhe" and base < 3:
        raise ValueError("saadhe needs a base of 3 or more")
    if name == "paune" and base < 1:
        raise ValueError("paune needs a base")
    return base + Fraction(a, b)


def value(spec: Spec) -> int:
    """Exact integer value of an amount spec (Hindustani grouping)."""
    total = Fraction(0)
    cur: Fraction | None = None  # multiplier being built
    pending: str | None = None
    for tok in spec:
        kind, x = tok
        if kind == "frac":
            if pending or cur is not None:
                raise ValueError("fraction must start a group")
            pending = x
            if FRACTIONS[x][0] == "abs":
                cur = _frac_mult(x, None)
                pending = None
        elif kind in ("num", "dig"):
            n = Fraction(x) if kind == "dig" else Fraction(int(x))
            if pending:
                cur = _frac_mult(pending, n)
                pending = None
            else:
                cur = n if cur is None else cur + n
        elif kind == "scale":
            if pending:
                cur = _frac_mult(pending, None)
                pending = None
            if cur is None:
                cur = Fraction(1)
            if x == "sau":
                # "teen sau" inside a group: hundreds stay in the running group
                cur = cur * 100
                total_group = cur
                cur = None
                total += total_group
            else:
                # hazaar/lakh/crore multiply everything accumulated since the
                # last bigger scale (handles "do sau hazaar" rarely; not generated)
                total += cur * SCALES[x]
                cur = None
        else:
            raise ValueError(tok)
    if pending:
        raise ValueError("dangling fraction")
    if cur is not None:
        total += cur
    if total.denominator != 1:
        raise ValueError(f"non-integer value {total}")
    return int(total)


def compose(n: int) -> Spec:
    """Plain Hindustani decomposition of n (1 <= n < 100 crore)."""
    if not 0 < n < 1_000_000_000:
        raise ValueError(n)
    parts = []
    for name, size, cap in (("crore", 10_000_000, 99), ("lakh", 100_000, 99),
                            ("hazaar", 1000, 99), ("sau", 100, 9)):
        q, n = divmod(n, size)
        if q:
            parts += [("num", q), ("scale", name)]
    if n:
        parts.append(("num", n))
    return tuple(parts)


def realize(spec: Spec, script: str, rng: random.Random | None = None,
            p_canonical: float = 1.0) -> str:
    """Surface string for a spec. With rng and p_canonical<1, Roman (and the
    few Urdu/Hindi) variants are sampled."""
    out = []
    for kind, x in spec:
        if kind == "dig":
            out.append(str(x))
            continue
        key = x
        fs = forms(key, script)
        if rng is None or len(fs) == 1 or rng.random() < p_canonical:
            out.append(fs[0])
        else:
            out.append(rng.choice(fs[1:]))
    return " ".join(out)


# ------------------------------------------------------------------ clock time
def clock_value(daypart: str, kind: str, hour: int, minute: int = 0) -> str:
    """Gold HH:MM (24h). kind: plain|sawa|saadhe|paune|derh|dhai|bajkar|bajne_mein."""
    from .lexicon import DAYPART_HOURS

    if kind == "plain":
        h, m = hour, 0
    elif kind == "sawa":
        h, m = hour, 15
    elif kind == "saadhe":
        if hour < 3:
            raise ValueError("saadhe needs hour >= 3 (use derh/dhai)")
        h, m = hour, 30
    elif kind == "paune":
        h, m = (hour - 1) or 12, 45
    elif kind == "derh":
        h, m = 1, 30
    elif kind == "dhai":
        h, m = 2, 30
    elif kind == "bajkar":
        h, m = hour, minute
    elif kind == "bajne_mein":
        h, m = (hour - 1) or 12, 60 - minute
    else:
        raise ValueError(kind)
    table = DAYPART_HOURS[daypart]
    if h not in table:
        raise ValueError(f"{h}:{m:02d} is not in {daypart}")
    return f"{table[h]:02d}:{m:02d}"


def clock_tokens(daypart: str, kind: str, hour: int, minute: int = 0) -> list:
    """Word keys / digit strings for a clock phrase, before script choice."""
    toks: list = [daypart]
    if kind in ("derh", "dhai"):
        toks += [kind, "baje"]
    elif kind in ("sawa", "saadhe", "paune"):
        toks += [kind, hour, "baje"]
    elif kind == "plain":
        toks += [hour, "baje"]
    elif kind == "bajkar":
        toks += [hour, "bajkar", minute, "minute"]
    elif kind == "bajne_mein":
        toks += [hour, "bajne_mein", minute, "minute"]
    return toks


def realize_tokens(toks: list, script: str, rng: random.Random | None = None,
                   p_canonical: float = 1.0, digits: set | None = None) -> str:
    """Realise a mixed list of word keys (str) and numbers (int). Ints listed in
    `digits` (by position) are written as digits instead of words."""
    out = []
    for i, t in enumerate(toks):
        if isinstance(t, tuple) and t[0] == "dig":
            out.append(str(t[1]))
            continue
        if digits and i in digits:
            out.append(str(t))
            continue
        fs = forms(t, script)
        if rng is None or len(fs) == 1 or rng.random() < p_canonical:
            out.append(fs[0])
        else:
            out.append(rng.choice(fs[1:]))
    return " ".join(out)
