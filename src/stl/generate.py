"""Item generator. Every item is built from an abstract spec; the gold tool
call is computed from the spec, never from text.

Categories (see PLAN.md):
  A0 digits control (amount)      A1 irregular numerals 30-99
  A2 plain compositions (sau/hazaar)  A3 lakh/crore compositions
  A4 fraction x scale              A5 "pandrah sau" (11-99 sau)
  A6 mixed digit-word (ASR style)
  T0 digits control (time)  T1 X baje  T2 sawa/saadhe/paune/derh/dhai baje
  T3 baj kar / bajne mein (minute offsets)
  D0 aaj (control)  D1 kal/parson resolved by tense
"""
from __future__ import annotations

import datetime as dt
import json
import random
from dataclasses import dataclass, field, asdict

from . import templates as T
from .lexicon import DAYPART_HOURS, DAY_OFFSET, SCRIPTS, canonical, fix_urdu, forms, nfc
from .quantity import clock_tokens, clock_value, compose, realize, realize_tokens, value

P_CANON_ROM = 0.5  # chance a Roman word keeps its canonical spelling
COUNT_HOMOGRAPHS = {72: 73}  # counts whose Urdu-script word is also a common adjective


@dataclass
class Item:
    id: str
    pair_id: str
    category: str
    script: str
    ref_date: str
    system: str
    user: str
    gold: dict
    target_field: str
    meta: dict = field(default_factory=dict)


def _fmt_system(ref: dt.date) -> str:
    tools = json.dumps(T.TOOLS, ensure_ascii=False)
    return T.SYSTEM_PROMPT.format(weekday=ref.strftime("%A"), date=ref.isoformat(), tools=tools)


def _clean(s: str, script: str) -> str:
    s = " ".join(s.split())
    return fix_urdu(s) if script == "ur" else nfc(s)


def _ref_date(rng: random.Random) -> dt.date:
    return dt.date(2026, 1, 1) + dt.timedelta(days=rng.randrange(0, 700))


# ------------------------------------------------------------ amount specs
def spec_irregular(rng):
    n = rng.choice([k for k in range(30, 100) if k % 10])
    return n


def spec_fraction(rng, units=("lakh", "crore")):
    f = rng.choice(["sawa", "saadhe", "paune", "derh", "dhai", "saadhe", "paune"])
    unit = rng.choice(units)
    if f in ("derh", "dhai"):
        return (("frac", f), ("scale", unit))
    if f == "sawa" and rng.random() < 0.25:
        return (("frac", "sawa"), ("scale", unit))
    lo = 3 if f == "saadhe" else 2
    x = rng.randint(lo, 20 if unit == "lakh" else 9)
    return (("frac", f), ("num", x), ("scale", unit))


def spec_lakh_crore(rng):
    if rng.random() < 0.5:
        n = rng.randint(1, 99) * 100_000 + rng.choice([0, 0, rng.randint(1, 99)]) * 1000
        n = n or 100_000
    else:
        n = rng.randint(1, 20) * 10_000_000 + rng.randint(1, 99) * 100_000
    return compose(n)


def spec_compose_small(rng):
    n = rng.choice([rng.randint(101, 999), rng.randint(1, 99) * 1000 + rng.randint(1, 9) * 100,
                    rng.randint(1001, 99999)])
    return compose(n)


_SAU_DRAW = [k for k in range(11, 100) if k % 10]   # draw list kept fixed so the RNG stream never changes
_SAU_OK = [k for k in range(11, 50) if k % 10]


def spec_sau_over_ten(rng):
    # 11-49 only: "pandrah sau" is everyday speech, "pachaasi sau" (8,500) is not (validation, 18 Nov).
    # Values >= 50 are mapped deterministically into 11-49.
    x = rng.choice(_SAU_DRAW)
    if x >= 50:
        x = _SAU_OK[_SAU_DRAW.index(x) % len(_SAU_OK)]
    return (("num", x), ("scale", "sau"))


def spec_mixed(rng):
    kind = rng.choice(["dig_scales", "decimal", "frac_dig"])
    if kind == "dig_scales":
        return (("dig", str(rng.randint(1, 99))), ("scale", "lakh"), ("dig", str(rng.randint(1, 99))), ("scale", "hazaar"))
    if kind == "decimal":
        d = rng.choice(["1.5", "2.5", "1.25", "3.5", "4.75", "7.5", "1.75", "12.5"])
        return (("dig", d), ("scale", rng.choice(["lakh", "crore"])))
    f = rng.choice(["sawa", "saadhe", "paune"])
    x = rng.randint(3, 15)
    return (("frac", f), ("dig", str(x)), ("scale", rng.choice(["lakh", "hazaar"])))


def _money_phrase(spec, script, rng, digits_only=False):
    rup = forms("rupay", script)
    rupw = rup[0] if script != "rom" or rng.random() < P_CANON_ROM else rng.choice(rup[1:])
    if digits_only:
        v = value(spec)
        style = rng.choice(["plain", "indian"])
        s = str(v) if style == "plain" else _indian_group(v)
        return f"{s} {rupw}"
    pc = P_CANON_ROM if script == "rom" else 1.0
    return f"{realize(spec, script, rng, pc)} {rupw}"


def _indian_group(v: int) -> str:
    s = str(v)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join(groups + [tail])


# --------------------------------------------------------------- builders
class Builder:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.items: list[Item] = []

    def _emit(self, pair_id, cat, ref, users: dict, gold, target, meta):
        sysmsg = _fmt_system(ref)
        for sc in SCRIPTS:
            self.items.append(Item(
                id=f"{pair_id}-{sc}", pair_id=pair_id, category=cat, script=sc,
                ref_date=ref.isoformat(), system=sysmsg, user=_clean(users[sc], sc),
                gold=gold, target_field=target, meta={**meta, "quantity": users.get(f"q_{sc}")}))

    # amounts via send_money; per-script surface sampled independently
    def money_item(self, pair_id, cat, spec, digits_only=False):
        rng = self.rng
        ref = _ref_date(rng)
        name = rng.choice(T.NAMES)
        ti = rng.randrange(len(T.T_SEND["rom"]))
        users = {}
        for sc in SCRIPTS:
            q = _money_phrase(spec, sc, rng, digits_only)
            users[sc] = T.T_SEND[sc][ti].format(NAME=T.pick(name, sc), AMT=q)
            users[f"q_{sc}"] = q
        gold = {"name": "send_money", "arguments": {"recipient": name[0], "amount": value(spec)}}
        self._emit(pair_id, cat, ref, users, gold, "amount",
                   {"spec": [list(t) for t in spec], "template": f"send{ti}"})

    def count_item(self, pair_id, cat, n):
        # Urdu-script homograph: بہتر = 72 (bahattar) or "better" (behtar). Before a
        # plural noun ("بہتر سیٹیں") the adjective reading wins, so the gold would be
        # contestable (found by the validation judges, 18 Nov). Shift without using
        # extra randomness so every other item stays identical.
        if n in COUNT_HOMOGRAPHS:
            n = COUNT_HOMOGRAPHS[n]
        rng = self.rng
        ref = _ref_date(rng)
        ev = rng.choice(T.EVENTS)
        ti = rng.randrange(len(T.T_TICKETS["rom"]))
        users = {}
        for sc in SCRIPTS:
            pc = P_CANON_ROM if sc == "rom" else 1.0
            q = realize((("num", n),), sc, rng, pc)
            users[sc] = T.T_TICKETS[sc][ti].format(EVENT=T.pick(ev, sc), N=q)
            users[f"q_{sc}"] = q
        gold = {"name": "book_tickets", "arguments": {"event": ev[0], "count": n}}
        self._emit(pair_id, cat, ref, users, gold, "count",
                   {"spec": [["num", n]], "template": f"tix{ti}"})

    def time_item(self, pair_id, cat, kind, digits=False):
        rng = self.rng
        ref = _ref_date(rng)
        while True:
            dp = rng.choice(list(DAYPART_HOURS))
            hour = rng.randint(1, 12)
            minute = 0
            if kind == "bajkar":
                minute = rng.choice([5, 10, 15, 20, 25, 35, 40, 45, 50, 55, rng.randint(1, 59)])
            elif kind == "bajne_mein":
                minute = rng.choice([5, 10, 15, 20, 25])
                minute = {15: 10, 25: 20}.get(minute, minute)  # 15 is normally "paune"; 25 is rare
            try:
                gold_t = clock_value(dp, kind, hour, minute)
                break
            except ValueError:
                continue
        day = rng.choice(["aaj", "kal"])  # future reading only (reminders)
        gold_d = (ref + dt.timedelta(days=DAY_OFFSET[day])).isoformat()
        task = rng.choice(T.TASKS)
        ti = rng.randrange(len(T.T_REMIND["rom"]))
        toks = clock_tokens(dp, kind, hour, minute)
        users = {}
        for sc in SCRIPTS:
            pc = P_CANON_ROM if sc == "rom" else 1.0
            if digits:  # control: "subah 10:30 baje"
                hh, mm = gold_t.split(":")
                h12 = int(hh) % 12 or 12
                tstr = f"{realize_tokens([dp], sc, rng, pc)} {h12}:{mm} {realize_tokens(['baje'], sc, rng, pc)}"
            else:
                tstr = realize_tokens(toks, sc, rng, pc)
            tp = tstr + (f" {T.PAR[sc]}" if kind == "bajkar" else "")  # "bajne mein ... par" is unnatural
            dword = realize_tokens([day], sc, rng, pc)
            users[sc] = T.T_REMIND[sc][ti].format(DAY=dword, TIME=tstr, TIME_P=tp, TASK=T.pick(task, sc))
            users[f"q_{sc}"] = tstr
        gold = {"name": "set_reminder", "arguments": {"date": gold_d, "time": gold_t, "text": task[0]}}
        self._emit(pair_id, cat, ref, users, gold, "time",
                   {"kind": kind, "daypart": dp, "hour": hour, "minute": minute, "day": day,
                    "template": f"rem{ti}", "digits": digits})

    def date_item(self, pair_id, cat, day, tense):
        rng = self.rng
        ref = _ref_date(rng)
        sign = -1 if tense == "past" else 1
        gold_d = (ref + dt.timedelta(days=sign * DAY_OFFSET[day])).isoformat()
        ti = rng.randrange(len(T.T_CAL["rom"]))
        place, ev, person = rng.choice(T.PLACES), rng.choice(T.CAL_EVENTS), rng.choice(T.NAMES)
        users = {}
        for sc in SCRIPTS:
            pc = P_CANON_ROM if sc == "rom" else 1.0
            tpl = T.T_CAL[sc][ti][0 if tense == "past" else 1]
            dword = realize_tokens([day], sc, rng, pc)
            users[sc] = tpl.format(DAY=dword, PLACE=T.pick(place, sc), EVENT=T.pick(ev, sc),
                                   PERSON=T.pick(person, sc))
            users[f"q_{sc}"] = dword
        gold = {"name": "add_calendar_entry", "arguments": {"date": gold_d, "title": ""}}
        self._emit(pair_id, cat, ref, users, gold, "date",
                   {"day": day, "tense": tense, "template": f"cal{ti}"})


# ------------------------------------------------------------- recipes
def build_killtest(seed: int = 20261117, n: int = 50) -> list[Item]:
    """600 hard prompts (4 categories x n x 3 scripts) + 150 digit controls."""
    b = Builder(seed)
    for i in range(n):  # A4 fraction x lakh/crore
        b.money_item(f"A4-{i:03d}", "A4_frac_scale", spec_fraction(b.rng))
    for i in range(n):  # A1 irregular 30-99, as "n hazaar" money or a ticket count
        k = spec_irregular(b.rng)
        if i % 2 == 0:
            b.money_item(f"A1-{i:03d}", "A1_irregular", (("num", k), ("scale", "hazaar")))
        else:
            b.count_item(f"A1-{i:03d}", "A1_irregular", k)
    kinds = ["paune", "saadhe", "paune", "saadhe", "sawa", "derh", "dhai"]
    for i in range(n):  # T2 fractional clock times
        b.time_item(f"T2-{i:03d}", "T2_frac_clock", kinds[i % len(kinds)])
    combos = [("kal", "past"), ("kal", "future"), ("parson", "past"), ("parson", "future")]
    for i in range(n):  # D1 deixis by tense
        d, t = combos[i % 4]
        b.date_item(f"D1-{i:03d}", "D1_deixis_tense", d, t)
    half = n // 2
    for i in range(half):  # A0 control: same kind of values, written in digits
        b.money_item(f"A0-{i:03d}", "A0_digits", spec_fraction(b.rng), digits_only=True)
    for i in range(n - half):  # T0 control: clock time in digits
        b.time_item(f"T0-{i:03d}", "T0_digits", kinds[i % len(kinds)], digits=True)
    return b.items


def build_full(seed: int = 7, per_cat: int = 250) -> list[Item]:
    """Full benchmark: every category, per_cat paired specs x 3 scripts."""
    b = Builder(seed)
    r = b.rng
    for i in range(per_cat):
        b.money_item(f"A0-{i:04d}", "A0_digits", r.choice([spec_fraction, spec_lakh_crore])(r), digits_only=True)
        k = spec_irregular(r)
        if i % 2:
            b.count_item(f"A1-{i:04d}", "A1_irregular", k)
        else:
            b.money_item(f"A1-{i:04d}", "A1_irregular", (("num", k), ("scale", "hazaar")))
        b.money_item(f"A2-{i:04d}", "A2_compose", spec_compose_small(r))
        b.money_item(f"A3-{i:04d}", "A3_lakh_crore", spec_lakh_crore(r))
        b.money_item(f"A4-{i:04d}", "A4_frac_scale", spec_fraction(r, ("sau", "hazaar", "lakh", "crore")))
        b.money_item(f"A5-{i:04d}", "A5_sau_over_ten", spec_sau_over_ten(r))
        b.money_item(f"A6-{i:04d}", "A6_mixed", spec_mixed(r))
        kinds = ["paune", "saadhe", "sawa", "derh", "dhai"]
        b.time_item(f"T0-{i:04d}", "T0_digits", kinds[i % 5], digits=True)
        b.time_item(f"T1-{i:04d}", "T1_plain_clock", "plain")
        b.time_item(f"T2-{i:04d}", "T2_frac_clock", kinds[i % 5])
        b.time_item(f"T3-{i:04d}", "T3_minutes", ["bajkar", "bajne_mein"][i % 2])
        b.date_item(f"D0-{i:04d}", "D0_aaj", "aaj", ["past", "future"][i % 2])
        d, t = [("kal", "past"), ("kal", "future"), ("parson", "past"), ("parson", "future")][i % 4]
        b.date_item(f"D1-{i:04d}", "D1_deixis_tense", d, t)
    return b.items


def write_jsonl(items: list[Item], path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(asdict(it), ensure_ascii=False) + "\n")


if __name__ == "__main__":
    import sys
    which = sys.argv[1] if len(sys.argv) > 1 else "killtest"
    out = sys.argv[2] if len(sys.argv) > 2 else f"data/{which}.jsonl"
    items = build_killtest() if which == "killtest" else build_full()
    write_jsonl(items, out)
    print(f"wrote {len(items)} items to {out}")
