"""Extra analyses asked for by the round-0 reviewer (1 Dec 2026), all from the raw outputs of the complete open-model
runs (results/raw/v1full), no new model calls.

  1. all ten word categories (A1-A6, T1-T3, D1) next to the four-category "Words" headline (W3)
  2. answer validity: valid JSON, right tool, right value with the wrong tool, empty/unparsable answers (W8)
  3. 12-hour slips: time answers that are exactly 12 h off the gold, and a lenient time score (W8)
  4. digit controls by format: A0 with Indian comma grouping (2,50,000) vs plain digits (250000) (W3)
  5. Roman Urdu: items whose quantity words are all main (canonical) spellings vs items with a variant (W6)
  6. templates: accuracy per sentence template on word items, spread across templates (W5)
  7. statistics: 95% CIs for the Words score clustered by specification (the three scripts of one item share a
     specification) next to the plain Wilson interval, and paired McNemar tests for adjacent models (W9)

usage: PYTHONPATH=src python3 tools/analyze_extra.py  ->  results/v1/extra.md + extra.json
"""
import collections
import glob
import gzip
import json
import math
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, "src")
from stl.score import score_one, extract_call, _args, time_value, wilson, WORD_CATS  # noqa: E402
from stl.lexicon import NUM, WORD  # noqa: E402

ITEMS = {json.loads(l)["id"]: json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")}
ALL_WORD = {c for c in {it["category"] for it in ITEMS.values()} if not c.startswith(("A0", "T0", "D0"))}
SCRIPTS = ("ur", "rom", "hi")


def load(paths):
    out = collections.defaultdict(dict)
    for p in paths:
        for l in open(p, encoding="utf-8"):
            if l.strip():
                o = json.loads(l)
                if o["id"] in ITEMS:
                    out[o["model"]][o["id"]] = o["out"]
    return out


runs = load(sorted(p for p in glob.glob("results/raw/v1full/*/out_*.jsonl") if "__recheck" not in p))
complete = {m: o for m, o in runs.items() if len(o) == len(ITEMS)}
NAMES = {m: m.split("/")[-1] for m in complete}
S = {m: {i: score_one(ITEMS[i], o[i]) for i in ITEMS} for m, o in complete.items()}
pct = lambda k, n: 100.0 * k / n if n else float("nan")
res = {"models": sorted(complete)}
md = ["# Extra analyses (round-0 reviewer)", "", f"Complete open-model runs: {len(complete)}.", ""]

# 1. all word categories
res["all_word"] = {}
md += ["## 1. Words: four headline categories vs all ten word categories", "",
       "| Model | Words (A1, A4, T2, D1) | All 10 word categories | Digits (A0, T0) |", "|---|---|---|---|"]
for m in res["models"]:
    w4 = [S[m][i]["value_ok"] for i, it in ITEMS.items() if it["category"] in WORD_CATS]
    w10 = [S[m][i]["value_ok"] for i, it in ITEMS.items() if it["category"] in ALL_WORD]
    d = [S[m][i]["value_ok"] for i, it in ITEMS.items() if it["category"].startswith(("A0", "T0"))]
    res["all_word"][m] = {"words4": pct(sum(w4), len(w4)), "words10": pct(sum(w10), len(w10)), "digits": pct(sum(d), len(d))}
    r = res["all_word"][m]
    md.append(f"| {NAMES[m]} | {r['words4']:.1f} | {r['words10']:.1f} | {r['digits']:.1f} |")
mean = lambda xs: sum(xs) / len(xs)
res["all_word_mean"] = {k: mean([res["all_word"][m][k] for m in res["models"]]) for k in ("words4", "words10", "digits")}
md += [f"| mean | {res['all_word_mean']['words4']:.1f} | {res['all_word_mean']['words10']:.1f} | {res['all_word_mean']['digits']:.1f} |", ""]

# 1b. Words without deixis (A1, A4, T2: the categories with matched digit twins) and full-call accuracy on word items:
# right tool AND right target value AND, for reminders, the right date too (round-2 reviewers A and C)
from stl.score import extract_call as _xc, _args as _ar, date_value as _dv
res["words3"] = {}
res["call"] = {}
for m in res["models"]:
    w3 = [S[m][i]["value_ok"] for i, it in ITEMS.items() if it["category"][:2] in ("A1", "A4", "T2")]
    res["words3"][m] = pct(sum(w3), len(w3))
    okc = []
    for i, it in ITEMS.items():
        if it["category"] not in WORD_CATS:
            continue
        sc = S[m][i]
        good = sc["value_ok"] and sc["tool_ok"]
        if good and it["gold"]["name"] == "set_reminder":
            good = _dv(_ar(_xc(complete[m][i])).get("date")) == it["gold"]["arguments"]["date"]
        okc.append(good)
    res["call"][m] = pct(sum(okc), len(okc))
res["words3_mean"] = mean(list(res["words3"].values()))
res["call_gap"] = max(res["all_word"][m]["words4"] - res["call"][m] for m in res["models"])

# 2. validity
res["validity"] = {}
md += ["## 2. Answer validity (all 9,750 items)", "",
       "| Model | valid JSON | right tool | right value, wrong tool | no JSON at all |", "|---|---|---|---|---|"]
for m in res["models"]:
    v = S[m].values()
    n = len(ITEMS)
    r = {"valid_json": pct(sum(x["valid_json"] for x in v), n), "tool_ok": pct(sum(x["tool_ok"] for x in v), n),
         "value_ok_tool_wrong": sum(x["value_ok"] and not x["tool_ok"] for x in v),
         "no_json": sum(not x["valid_json"] for x in v)}
    res["validity"][m] = r
    md.append(f"| {NAMES[m]} | {r['valid_json']:.1f} | {r['tool_ok']:.1f} | {r['value_ok_tool_wrong']} | {r['no_json']} |")
md.append("")


# 3. 12-hour slips on time items
def hm(s):
    t = time_value(s)
    if not t:
        return None
    h, mi = t.split(":")
    return int(h), int(mi)


res["twelve_hour"] = {}
md += ["## 3. Time items (T1-T3): answers exactly 12 hours off", "",
       "| Model | time word items | right | 12 h off | lenient (12 h off counted right) |", "|---|---|---|---|---|"]
for m in res["models"]:
    ids = [i for i, it in ITEMS.items() if it["category"][:2] in ("T1", "T2", "T3")]
    ok = off = 0
    for i in ids:
        s = S[m][i]
        if s["value_ok"]:
            ok += 1
            continue
        g, p = hm(ITEMS[i]["gold"]["arguments"]["time"]), hm(s["pred"]) if s["pred"] is not None else None
        if g and p and p[1] == g[1] and (p[0] - g[0]) % 24 == 12:
            off += 1
    res["twelve_hour"][m] = {"n": len(ids), "right": pct(ok, len(ids)), "off12": off, "lenient": pct(ok + off, len(ids))}
    r = res["twelve_hour"][m]
    md.append(f"| {NAMES[m]} | {len(ids)} | {r['right']:.1f} | {off} | {r['lenient']:.1f} |")
md.append("")

# 4. A0 by format
res["a0_format"] = {}
md += ["## 4. Digit controls A0: Indian comma grouping vs plain digits", "",
       "| Model | grouped (2,50,000) | plain (250000) |", "|---|---|---|"]
for m in res["models"]:
    g = [S[m][i]["value_ok"] for i, it in ITEMS.items() if it["category"] == "A0_digits" and "," in it["meta"]["quantity"]]
    p = [S[m][i]["value_ok"] for i, it in ITEMS.items() if it["category"] == "A0_digits" and "," not in it["meta"]["quantity"]]
    res["a0_format"][m] = {"grouped": pct(sum(g), len(g)), "plain": pct(sum(p), len(p)), "n_grouped": len(g), "n_plain": len(p)}
    md.append(f"| {NAMES[m]} | {res['a0_format'][m]['grouped']:.1f} | {res['a0_format'][m]['plain']:.1f} |")
res["a0_format_mean"] = {k: mean([res["a0_format"][m][k] for m in res["models"]]) for k in ("grouped", "plain")}
md += [f"| mean | {res['a0_format_mean']['grouped']:.1f} | {res['a0_format_mean']['plain']:.1f} |", ""]

# 5. Roman canonical vs variant
MAIN = {f[0].lower() for t in (NUM, WORD) for v in t.values() for f in [v["rom"]]}
ALLF = {f.lower() for t in (NUM, WORD) for v in t.values() for f in v["rom"]}
VARIANT = ALLF - MAIN


def roman_kind(it):
    q = (it["meta"].get("quantity") or "").lower()
    words = re.findall(r"[a-z]+", q)
    return "variant" if any(w in VARIANT for w in words) else "canonical"


res["roman_spelling"] = {}
rom_ids = [i for i, it in ITEMS.items() if it["script"] == "rom" and it["category"] in ALL_WORD and it["meta"].get("quantity")]
kinds = {i: roman_kind(ITEMS[i]) for i in rom_ids}
md += ["## 5. Roman word items: all main spellings vs at least one variant spelling", "",
       f"Items: {sum(k == 'canonical' for k in kinds.values())} canonical, {sum(k == 'variant' for k in kinds.values())} with a variant.", "",
       "| Model | Roman, canonical | Roman, variant | Urdu (same categories) | Devanagari (same categories) |", "|---|---|---|---|---|"]
for m in res["models"]:
    c = [S[m][i]["value_ok"] for i in rom_ids if kinds[i] == "canonical"]
    v = [S[m][i]["value_ok"] for i in rom_ids if kinds[i] == "variant"]
    u = [S[m][i]["value_ok"] for i, it in ITEMS.items() if it["script"] == "ur" and it["category"] in ALL_WORD]
    h = [S[m][i]["value_ok"] for i, it in ITEMS.items() if it["script"] == "hi" and it["category"] in ALL_WORD]
    res["roman_spelling"][m] = {"canonical": pct(sum(c), len(c)), "variant": pct(sum(v), len(v)),
                                "ur": pct(sum(u), len(u)), "hi": pct(sum(h), len(h))}
    r = res["roman_spelling"][m]
    md.append(f"| {NAMES[m]} | {r['canonical']:.1f} | {r['variant']:.1f} | {r['ur']:.1f} | {r['hi']:.1f} |")
res["roman_spelling_mean"] = {k: mean([res["roman_spelling"][m][k] for m in res["models"]]) for k in ("canonical", "variant", "ur", "hi")}
res["roman_counts"] = {"canonical": sum(k == "canonical" for k in kinds.values()), "variant": sum(k == "variant" for k in kinds.values())}
# control for length: items with more quantity words are more likely to contain a variant, so compare within
# the same number of quantity words (excluding the currency word) and average the per-length gaps
def nwords(it):
    return len([w for w in re.findall(r"[a-z]+", it["meta"]["quantity"].lower()) if w not in ("rupay", "rupaye", "rupees", "rupee", "rs", "baje", "bajay", "bajey")])


strata = collections.defaultdict(lambda: {"canonical": [], "variant": []})
for i in rom_ids:
    strata[min(nwords(ITEMS[i]), 4)][kinds[i]].append(i)
res["roman_by_length"] = {}
md_len = ["", "Same comparison within the same number of quantity words (4 = four or more), mean over models:", "",
          "| words | canonical items | variant items | canonical acc | variant acc |", "|---|---|---|---|---|"]
for k in sorted(strata):
    c, v = strata[k]["canonical"], strata[k]["variant"]
    if not c or not v:
        continue
    ca = mean([pct(sum(S[m][i]["value_ok"] for i in c), len(c)) for m in res["models"]])
    va = mean([pct(sum(S[m][i]["value_ok"] for i in v), len(v)) for m in res["models"]])
    res["roman_by_length"][k] = {"n_c": len(c), "n_v": len(v), "canonical": ca, "variant": va}
    md_len.append(f"| {k} | {len(c)} | {len(v)} | {ca:.1f} | {va:.1f} |")
rm = res["roman_spelling_mean"]
md += [f"| mean | {rm['canonical']:.1f} | {rm['variant']:.1f} | {rm['ur']:.1f} | {rm['hi']:.1f} |"] + md_len + [""]

# 6. templates
by_t = collections.defaultdict(list)
for i, it in ITEMS.items():
    if it["category"] in ALL_WORD:
        by_t[it["meta"]["template"]].append(i)
res["templates"] = {}
for t, ids in sorted(by_t.items()):
    res["templates"][t] = {"n": len(ids), "acc": mean([pct(sum(S[m][i]["value_ok"] for i in ids), len(ids)) for m in res["models"]])}
tool_of = lambda t: re.sub(r"\d+$", "", t)
md += ["## 6. Word-item accuracy by sentence template (mean over models)", "",
       f"Templates: {len(by_t)}.", "", "| template | items | accuracy |", "|---|---|---|"]
md += [f"| {t} | {v['n']} | {v['acc']:.1f} |" for t, v in res["templates"].items()]
spread = collections.defaultdict(list)
for t, v in res["templates"].items():
    spread[tool_of(t)].append(v["acc"])
res["template_spread"] = {k: [min(v), max(v)] for k, v in spread.items()}
md += ["", "Range within each tool: " + "; ".join(f"{k} {a:.1f}-{b:.1f}" for k, (a, b) in res["template_spread"].items()), ""]

# 7. clustered CIs and paired tests
rng = random.Random(0)
res["ci"] = {}
md += ["## 7. Words (4 categories): Wilson CI vs CI clustered by specification (2,000 bootstrap draws)", "",
       "| Model | Words | Wilson 95% | cluster bootstrap 95% |", "|---|---|---|---|"]
wids = [i for i, it in ITEMS.items() if it["category"] in WORD_CATS]
clusters = collections.defaultdict(list)
for i in wids:
    clusters[ITEMS[i]["pair_id"]].append(i)
keys = sorted(clusters)
for m in res["models"]:
    ok = {i: S[m][i]["value_ok"] for i in wids}
    k = sum(ok.values())
    wl = [100 * x for x in wilson(k, len(wids))]
    cs = [(sum(ok[i] for i in clusters[c]), len(clusters[c])) for c in keys]
    boots = []
    for _ in range(2000):
        draw = [cs[rng.randrange(len(cs))] for _ in cs]
        boots.append(100 * sum(a for a, _ in draw) / sum(b for _, b in draw))
    boots.sort()
    res["ci"][m] = {"words": pct(k, len(wids)), "wilson": wl, "cluster": [boots[49], boots[1949]]}
    r = res["ci"][m]
    md.append(f"| {NAMES[m]} | {r['words']:.1f} | [{wl[0]:.1f}, {wl[1]:.1f}] | [{r['cluster'][0]:.1f}, {r['cluster'][1]:.1f}] |")


def mcnemar(a, b):
    """exact two-sided McNemar on paired booleans"""
    n01 = sum((not x) and y for x, y in zip(a, b))
    n10 = sum(x and (not y) for x, y in zip(a, b))
    n = n01 + n10
    if n == 0:
        return n01, n10, 1.0
    k = min(n01, n10)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return n01, n10, min(1.0, 2 * p)


order = sorted(res["models"], key=lambda m: res["ci"][m]["words"])
res["mcnemar"] = []
md += ["", "## 7b. Paired exact McNemar tests on the 3,000 Words items, neighbouring models by score", "",
       "| lower | higher | only higher right | only lower right | p |", "|---|---|---|---|---|"]
for lo, hi in zip(order, order[1:]):
    a = [S[lo][i]["value_ok"] for i in wids]
    b = [S[hi][i]["value_ok"] for i in wids]
    n01, n10, p = mcnemar(a, b)
    res["mcnemar"].append({"lower": lo, "higher": hi, "only_higher": n01, "only_lower": n10, "p": p})
    md.append(f"| {NAMES[lo]} | {NAMES[hi]} | {n01} | {n10} | {p:.2g} |")

# 8. D1 by tense: where do the answers go? (reviewer W15: per-model deixis breakdown)
import datetime as _dt
res["d1_tense"] = {}
md += ["", "## 8. D1 (kal/parson) by tense: share of answers per resolved day", "",
       "| Model | past: right | past: today | past: future | future: right | future: today | future: past |", "|---|---|---|---|---|---|---|"]
for m in res["models"]:
    cnt = {"past": collections.Counter(), "future": collections.Counter()}
    for i, it in ITEMS.items():
        if not it["category"].startswith("D1"):
            continue
        tense = it["meta"]["tense"]
        s1 = S[m][i]
        if s1["value_ok"]:
            cnt[tense]["right"] += 1
            continue
        try:
            d = (_dt.date.fromisoformat(str(s1["pred"])[:10]) - _dt.date.fromisoformat(it["ref_date"])).days
        except Exception:
            cnt[tense]["other"] += 1
            continue
        cnt[tense]["today" if d == 0 else ("future" if d > 0 else "past")] += 1
    r = {t: {k: 100.0 * v / sum(c.values()) for k, v in c.items()} for t, c in cnt.items()}
    res["d1_tense"][m] = r
    md.append(f"| {NAMES[m]} | {r['past'].get('right', 0):.1f} | {r['past'].get('today', 0):.1f} | {r['past'].get('future', 0):.1f} | "
              f"{r['future'].get('right', 0):.1f} | {r['future'].get('today', 0):.1f} | {r['future'].get('past', 0):.1f} |")
Path("results/v1/extra.md").write_text("\n".join(md) + "\n", encoding="utf-8")
Path("results/v1/extra.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print("\n".join(md))
