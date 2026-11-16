import datetime as dt
import random
import re

import pytest

from stl.generate import build_full, build_killtest, _indian_group
from stl.lexicon import NUM, WORD, SCRIPTS
from stl.normalize import parse_amount, parse_time, parse_time_digits, tokenize
from stl.quantity import clock_value, compose, realize, value


# ------------------------------------------------------------ lexicon sanity
def test_lexicon_complete():
    assert sorted(NUM) == list(range(1, 100))
    for n, by in NUM.items():
        for sc in SCRIPTS:
            assert by[sc], (n, sc)


def test_urdu_uses_urdu_letters():
    bad = "يىكه"  # Arabic yeh, alef maksura, kaf, heh
    for table in (NUM, WORD):
        for key, by in table.items():
            for f in by["ur"]:
                assert not any(c in bad for c in f), (key, f)
                assert re.fullmatch(r"[؀-ۿ ]+", f), (key, f)


def test_hindi_is_devanagari():
    for table in (NUM, WORD):
        for key, by in table.items():
            for f in by["hi"]:
                assert re.fullmatch(r"[ऀ-ॿ ]+", f), (key, f)


def test_roman_is_ascii():
    for table in (NUM, WORD):
        for key, by in table.items():
            for f in by["rom"]:
                assert re.fullmatch(r"[a-z ]+", f), (key, f)


# ------------------------------------------------------- value by construction
@pytest.mark.parametrize("spec,expected", [
    ((("frac", "paune"), ("num", 2), ("scale", "lakh")), 175_000),
    ((("frac", "saadhe"), ("num", 3), ("scale", "lakh")), 350_000),
    ((("frac", "derh"), ("scale", "sau")), 150),
    ((("frac", "dhai"), ("scale", "crore")), 25_000_000),
    ((("frac", "sawa"), ("scale", "lakh")), 125_000),
    ((("frac", "sawa"), ("num", 4), ("scale", "sau")), 425),
    ((("num", 39),), 39),
    ((("num", 15), ("scale", "sau")), 1500),
    ((("num", 3), ("scale", "sau"), ("num", 50)), 350),
    ((("num", 2), ("scale", "lakh"), ("num", 25), ("scale", "hazaar")), 225_000),
    ((("num", 1), ("scale", "crore"), ("num", 20), ("scale", "lakh")), 12_000_000),
    ((("dig", "2.5"), ("scale", "lakh")), 250_000),
    ((("frac", "saadhe"), ("dig", "3"), ("scale", "lakh")), 350_000),
    ((("dig", "3"), ("scale", "lakh"), ("dig", "50"), ("scale", "hazaar")), 350_000),
])
def test_value(spec, expected):
    assert value(spec) == expected


def test_saadhe_needs_three():
    with pytest.raises(ValueError):
        value((("frac", "saadhe"), ("num", 2), ("scale", "lakh")))


@pytest.mark.parametrize("dp,kind,h,m,expected", [
    ("dopahar", "saadhe", 3, 0, "15:30"),
    ("shaam", "paune", 7, 0, "18:45"),
    ("dopahar", "paune", 1, 0, "12:45"),
    ("dopahar", "derh", 0, 0, "13:30"),
    ("dopahar", "dhai", 0, 0, "14:30"),
    ("subah", "sawa", 9, 0, "09:15"),
    ("raat", "paune", 12, 0, "23:45"),
    ("subah", "bajne_mein", 3 + 5, 10, "07:50"),
    ("raat", "bajkar", 9, 5, "21:05"),
])
def test_clock(dp, kind, h, m, expected):
    assert clock_value(dp, kind, h, m) == expected


def test_clock_rejects_contested_dayparts():
    with pytest.raises(ValueError):
        clock_value("raat", "plain", 12)  # raat barah baje: midnight, excluded
    with pytest.raises(ValueError):
        clock_value("raat", "paune", 8)  # 7:45 is not raat in our convention


# ------------------------------------------ independent parser cross-checks
@pytest.mark.parametrize("script", SCRIPTS)
def test_compose_roundtrip_all_scripts(script):
    rng = random.Random(1)
    ns = list(range(1, 2000)) + [rng.randint(1, 999_999_999) for _ in range(3000)]
    for n in ns:
        spec = compose(n)
        assert value(spec) == n
        for _ in range(2):
            s = realize(spec, script, rng, p_canonical=0.3)
            assert parse_amount(s) == n, (n, s)


def test_indian_grouping():
    assert _indian_group(350000) == "3,50,000"
    assert _indian_group(12500000) == "1,25,00,000"
    assert _indian_group(999) == "999"


@pytest.fixture(scope="module")
def full():
    return build_full(seed=11, per_cat=60)


def test_every_item_reparses(full):
    """Gold (from spec) must equal what the separate parser reads from the text."""
    for it in full:
        q = it.meta["quantity"]
        if it.target_field == "amount":
            assert parse_amount(q) == it.gold["arguments"]["amount"], (it.id, q)
        elif it.target_field == "count":
            assert parse_amount(q) == it.gold["arguments"]["count"], (it.id, q)
        elif it.target_field == "time":
            f = parse_time_digits if it.meta["digits"] else parse_time
            assert f(q) == it.gold["arguments"]["time"], (it.id, q)


def test_dates_follow_tense(full):
    for it in full:
        if it.target_field != "date":
            continue
        ref = dt.date.fromisoformat(it.ref_date)
        gold = dt.date.fromisoformat(it.gold["arguments"]["date"])
        off = {"aaj": 0, "kal": 1, "parson": 2}[it.meta["day"]]
        sign = -1 if it.meta["tense"] == "past" else 1
        assert (gold - ref).days == sign * off


def test_items_are_paired_across_scripts(full):
    by_pair = {}
    for it in full:
        by_pair.setdefault(it.pair_id, []).append(it)
    for pid, its in by_pair.items():
        assert sorted(i.script for i in its) == sorted(SCRIPTS)
        assert len({str(i.gold) for i in its}) == 1, pid
        assert len({i.ref_date for i in its}) == 1, pid


def test_killtest_shape():
    items = build_killtest()
    assert len(items) == 750
    cats = {}
    for it in items:
        cats[it.category] = cats.get(it.category, 0) + 1
    assert cats == {"A4_frac_scale": 150, "A1_irregular": 150, "T2_frac_clock": 150,
                    "D1_deixis_tense": 150, "A0_digits": 75, "T0_digits": 75}


def test_deterministic():
    a = [i.user for i in build_killtest(seed=5)]
    b = [i.user for i in build_killtest(seed=5)]
    assert a == b


def test_no_unknown_tokens_in_quantities(full):
    for it in full:
        q = it.meta["quantity"]
        if it.target_field in ("amount", "count") and not re.search(r"\d", q):
            assert not any(isinstance(t, tuple) for t in tokenize(q)), (it.id, q)
