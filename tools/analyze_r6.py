"""Re-analyses of existing outputs (Dec 2026); no new model runs.

  outcomes      per open model, on the 3,000 core word items (Words): right value, a well-formed call with a wrong value
                (it would execute), and no usable call; and, over all wrong amounts in the money word categories that are
                numbers, the share off by a factor of 10 or more and the share that would send more than asked
  roman_paired  Roman items whose quantity uses main spellings only vs the Urdu-script item of the same specification,
                all ten word categories, 13 models pooled; bootstrap over specifications, Random(10); and the same on the
                number categories only (D1 excluded), Random(12)
  template_ci   Words intervals when the templates are resampled too (two stages: templates, then the specifications
                of each drawn template; 2,000 draws, Random(11)), next to the specification-only intervals of Table 2;
                and the Gemma 4 E2B minus Qwen3-8B difference under the same scheme
  multiplicity  Holm adjustment over every paired comparison of tools/analyze_diffs.py (results/v1/diffs.json)
  ranks         Kendall tau-b between the 13 open models' Words on the full benchmark and on the 3,900-item subset,
                and between Words (four core categories) and the mean over all ten word categories
  native        value accuracy among native-template replies that call a tool (stl-r3-native, stl-r5-toolnat)

usage: PYTHONIOENCODING=utf-8 PYTHONPATH=src python tools/analyze_r6.py  ->  results/v1/r6.json
"""
import glob, gzip, json, os, random, re, sys
from collections import defaultdict

sys.path.insert(0, "src")
from stl.score import score_one, num_value  # noqa: E402
from stl.lexicon import NUM, WORD  # noqa: E402

ITEMS = {json.loads(l)["id"]: json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")}
CORE = ("A1", "A4", "T2", "D1")
WORD10 = ("A1", "A2", "A3", "A4", "A5", "A6", "T1", "T2", "T3", "D1")
B = 2000


def load(paths):
    out = defaultdict(dict)
    for p in paths:
        for line in open(p, encoding="utf-8"):
            if line.strip():
                o = json.loads(line)
                if o["id"] in ITEMS:
                    out[o["model"]][o["id"]] = o["out"]
    return out


runs = load(sorted(p for p in glob.glob("results/raw/v1full/*/out_*.jsonl") if "__recheck" not in p))
MODELS = sorted(m for m, o in runs.items() if len(o) == len(ITEMS))
assert len(MODELS) == 13, len(MODELS)
S = {m: {i: score_one(ITEMS[i], runs[m][i]) for i in ITEMS} for m in MODELS}
res = {"models": MODELS}

# 1. outcomes
core_ids = [i for i in ITEMS if i[:2] in CORE]
money_ids = [i for i in ITEMS if i[:2] in WORD10 and ITEMS[i]["target_field"] == "amount"]
res["outcomes"] = {}
for m in MODELS:
    ok = sum(S[m][i]["value_ok"] for i in core_ids)
    wrong_call = sum(S[m][i]["valid_json"] and not S[m][i]["value_ok"] for i in core_ids)
    no_call = sum(not S[m][i]["valid_json"] for i in core_ids)
    wrong_amounts = []
    for i in money_ids:
        s = S[m][i]
        if s["valid_json"] and not s["value_ok"]:
            v = num_value(s["pred"])
            if v is not None and v > 0:
                wrong_amounts.append(v / ITEMS[i]["gold"]["arguments"]["amount"])
    n = len(core_ids)
    res["outcomes"][m] = {
        "n": n, "right": 100.0 * ok / n, "wrong_call": 100.0 * wrong_call / n, "no_call": 100.0 * no_call / n,
        "wrong_share_of_errors": 100.0 * wrong_call / max(1, n - ok),
        "money_wrong_n": len(wrong_amounts),
        "money_x10": 100.0 * sum(r >= 10 or r <= 0.1 for r in wrong_amounts) / max(1, len(wrong_amounts)),
        "money_over": 100.0 * sum(r > 1 for r in wrong_amounts) / max(1, len(wrong_amounts)),
        "money_over2": 100.0 * sum(r >= 2 for r in wrong_amounts) / max(1, len(wrong_amounts)),
    }

# 2. Roman main spellings only vs Urdu script, same specification
MAIN = {v["rom"][0].lower() for t in (NUM, WORD) for v in t.values()}
ALLF = {f.lower() for t in (NUM, WORD) for v in t.values() for f in v["rom"]}
VARIANT = ALLF - MAIN
pairs = []   # (pair_id, rom_id, ur_id, hi_id)
for i, it in ITEMS.items():
    if it["script"] == "rom" and it["id"][:2] in WORD10 and it["meta"].get("quantity"):
        words = re.findall(r"[a-z]+", it["meta"]["quantity"].lower())
        if not any(w in VARIANT for w in words):
            pid = it["pair_id"]
            pairs.append((pid, i, pid + "-ur", pid + "-hi"))
rng = random.Random(10)
def pooled(sel):
    r = sum(S[m][x[1]]["value_ok"] for x in sel for m in MODELS)
    u = sum(S[m][x[2]]["value_ok"] for x in sel for m in MODELS)
    h = sum(S[m][x[3]]["value_ok"] for x in sel for m in MODELS)
    k = len(sel) * len(MODELS)
    return 100.0 * r / k, 100.0 * u / k, 100.0 * h / k
rom, ur, hi = pooled(pairs)
draws = []
for _ in range(B):
    sel = [pairs[rng.randrange(len(pairs))] for _ in pairs]
    a, b, _ = pooled(sel)
    draws.append(a - b)
draws.sort()
per_model = {m: (100.0 * sum(S[m][x[1]]["value_ok"] for x in pairs) / len(pairs), 100.0 * sum(S[m][x[2]]["value_ok"] for x in pairs) / len(pairs)) for m in MODELS}
# the same comparison on the number categories only (D1 day words excluded), Random(12)
num = [x for x in pairs if x[0][:2] != "D1"]
nr, nu, _ = pooled(num)
rng = random.Random(12); nd = []
for _ in range(B):
    sel = [num[rng.randrange(len(num))] for _ in num]
    x, y, _ = pooled(sel)
    nd.append(x - y)
nd.sort()
res["roman_paired_numbers"] = {"n_specs": len(num), "n_d1": len(pairs) - len(num), "rom_main": nr, "ur": nu, "diff": nr - nu,
                               "lo": nd[int(0.025 * B)], "hi_ci": nd[int(0.975 * B) - 1]}
# Roman items WITH at least one variant vs the same specifications in Urdu script, number categories only, Random(13)
vpairs = []
for i, it in ITEMS.items():
    if it["script"] == "rom" and it["id"][:2] in WORD10 and it["id"][:2] != "D1" and it["meta"].get("quantity"):
        words = re.findall(r"[a-z]+", it["meta"]["quantity"].lower())
        if any(w in VARIANT for w in words):
            pid = it["pair_id"]; vpairs.append((pid, i, pid + "-ur", pid + "-hi"))
vr, vu, _ = pooled(vpairs)
rng = random.Random(13); vd = []
for _ in range(B):
    sel = [vpairs[rng.randrange(len(vpairs))] for _ in vpairs]
    x, y, _ = pooled(sel)
    vd.append(x - y)
vd.sort()
res["roman_paired_variants"] = {"n_specs": len(vpairs), "rom": vr, "ur": vu, "diff": vr - vu, "lo": vd[int(0.025 * B)], "hi_ci": vd[int(0.975 * B) - 1]}
res["roman_paired"] = {"n_specs": len(pairs), "rom_main": rom, "ur": ur, "hi": hi, "diff": rom - ur,
                       "lo": draws[int(0.025 * B)], "hi_ci": draws[int(0.975 * B) - 1],
                       "models_rom_below_ur": sum(r < u for r, u in per_model.values()),
                       "per_model": per_model}

# 3. two-stage bootstrap (templates, then specifications) for Words
spec_of = defaultdict(list)          # pair_id -> core item ids (3 scripts)
tpl_specs = defaultdict(list)        # template -> pair_ids
for i in core_ids:
    spec_of[ITEMS[i]["pair_id"]].append(i)
for pid, ids in spec_of.items():
    tpl_specs[ITEMS[ids[0]]["meta"]["template"]].append(pid)
tpls = sorted(tpl_specs)
rng = random.Random(11)
def words(m, pids):
    ids = [i for p in pids for i in spec_of[p]]
    return 100.0 * sum(S[m][i]["value_ok"] for i in ids) / len(ids)
samples = []
for _ in range(B):
    pids = []
    for t in (tpls[rng.randrange(len(tpls))] for _ in tpls):
        ps = tpl_specs[t]
        pids += [ps[rng.randrange(len(ps))] for _ in ps]
    samples.append(pids)
extra = json.load(open("results/v1/extra.json", encoding="utf-8"))
res["template_ci"] = {"n_templates": len(tpls), "models": {}}
for m in MODELS:
    v = sorted(words(m, p) for p in samples)
    lo, hi_ = v[int(0.025 * B)], v[int(0.975 * B) - 1]
    clo, chi = extra["ci"][m]["cluster"]
    res["template_ci"]["models"][m] = {"words": 100.0 * sum(S[m][i]["value_ok"] for i in core_ids) / len(core_ids),
                                        "lo": lo, "hi": hi_, "spec_lo": clo, "spec_hi": chi,
                                        "ratio": (hi_ - lo) / (chi - clo)}
e2b, q8 = "google/gemma-4-E2B-it", "Qwen/Qwen3-8B"
d = sorted(words(e2b, p) - words(q8, p) for p in samples)
res["template_ci"]["e2b_minus_qwen3_8b"] = {"diff": words(e2b, list(spec_of)) - words(q8, list(spec_of)), "lo": d[int(0.025 * B)], "hi": d[int(0.975 * B) - 1]}
ratios = [v["ratio"] for v in res["template_ci"]["models"].values()]
res["template_ci"]["ratio_min"], res["template_ci"]["ratio_max"] = min(ratios), max(ratios)

# 4. Holm over the paired comparisons of analyze_diffs
DF = json.load(open("results/v1/diffs.json", encoding="utf-8"))
rows = sorted(((k, v["p"]) for k, v in DF.items() if isinstance(v, dict) and "p" in v), key=lambda kv: kv[1])
holm, running = {}, 0.0
for r, (k, p) in enumerate(rows):
    running = max(running, min(1.0, (len(rows) - r) * p))
    holm[k] = running
excl = [k for k, v in DF.items() if isinstance(v, dict) and "lo" in v and (v["lo"] > 0 or v["hi"] < 0)]
SKIP = ("+table vs plain (A1)", "+table vs plain (A4)", "+table vs plain (T2)", "+table vs plain (D1)",
        "+short table vs +table (A4)", "+short table vs +table (T2)", "+short table vs +table (D1)")   # as in analyze_diffs.py
shown = [k for k, _ in rows if not any(k.endswith(x) for x in SKIP)]
excl_shown = [k for k in shown if k in excl]
res["multiplicity_table"] = {"n": len(shown), "excluding_zero": len(excl_shown), "holm_survive": sum(holm[k] < 0.05 for k in excl_shown)}
res["multiplicity"] = {"n": len(rows), "excluding_zero": len(excl),
                       "holm_survive": sum(holm[k] < 0.05 for k in excl),
                       "lost": sorted(k for k in excl if holm[k] >= 0.05)}

# 5. rank agreement
def tau_b(x, y):
    n = len(x); c = d_ = tx = ty = 0
    for i in range(n):
        for j in range(i + 1, n):
            a, b = x[i] - x[j], y[i] - y[j]
            if a == 0 and b == 0: continue
            if a == 0: tx += 1
            elif b == 0: ty += 1
            elif a * b > 0: c += 1
            else: d_ += 1
    return (c - d_) / (((c + d_ + tx) * (c + d_ + ty)) ** 0.5)
A = json.load(open("results/v1/analysis.json", encoding="utf-8"))
full = [A["complete"][m]["words"] for m in MODELS]
sub = [A["subset"][m]["words"] for m in MODELS]
w10 = [extra["all_word"][m]["words10"] for m in MODELS]
res["ranks"] = {"tau_full_subset": tau_b(full, sub), "tau_words4_words10": tau_b(full, w10),
                "max_abs_full_subset": max(abs(a - b) for a, b in zip(full, sub))}

# 6. native templates: on the items where the native-template reply calls a tool, native vs our prompt on the same items
NATIVE = {json.loads(l)["id"].split("#")[0]: json.loads(l) for l in open("kaggle/saturday/items/native.jsonl", encoding="utf-8")}
res["native"] = {}
for p in sorted(glob.glob("results/raw/r3/stl-r3-native/out_*__tools.jsonl")):
    nat = {}
    for line in open(p, encoding="utf-8"):
        if line.strip():
            o = json.loads(line); nat[o["id"].split("#")[0]] = (o["model"], o["out"])
    m = next(iter(nat.values()))[0]
    if m not in S:
        continue
    called = [i for i, (_, t) in nat.items() if i in NATIVE and score_one(NATIVE[i], t)["valid_json"]]
    nv = sum(score_one(NATIVE[i], nat[i][1])["value_ok"] for i in called)
    pv = sum(S[m][i]["value_ok"] for i in called)
    res["native"][m] = {"n": len(nat), "called": len(called), "call_rate": 100.0 * len(called) / len(nat),
                        "native_given_call": 100.0 * nv / len(called), "prompt_same_items": 100.0 * pv / len(called)}
gap = [v["native_given_call"] - v["prompt_same_items"] for v in res["native"].values()]
res["native_gap_min"], res["native_gap_max"] = min(gap), max(gap)

os.makedirs("results/v1", exist_ok=True)
json.dump(res, open("results/v1/r6.json", "w", encoding="utf-8"), indent=1)
o = res["outcomes"]
rng_ = lambda k: (round(min(v[k] for v in o.values()), 1), round(max(v[k] for v in o.values()), 1))
print("outcomes: wrong_call", rng_("wrong_call"), "no_call", rng_("no_call"), "wrong share of errors", rng_("wrong_share_of_errors"),
      "money x10", rng_("money_x10"), "over", rng_("money_over"), "over2", rng_("money_over2"))
rp = res["roman_paired"]
print("roman paired: specs", rp["n_specs"], "rom", round(rp["rom_main"], 1), "ur", round(rp["ur"], 1), "hi", round(rp["hi"], 1),
      "diff", round(rp["diff"], 1), [round(rp["lo"], 1), round(rp["hi_ci"], 1)], "models rom<ur", rp["models_rom_below_ur"])
tc = res["template_ci"]
print("template ci: n_tpl", tc["n_templates"], "ratio", round(tc["ratio_min"], 2), round(tc["ratio_max"], 2), "e2b-q8", {k: round(v, 1) for k, v in tc["e2b_minus_qwen3_8b"].items()})
print("multiplicity:", res["multiplicity"])
print("ranks:", {k: round(v, 3) for k, v in res["ranks"].items()})
print("native:", {m.split("/")[-1]: {k: round(v, 1) for k, v in x.items()} for m, x in res["native"].items()})
