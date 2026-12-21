"""Paired differences with 95% intervals for every comparison quoted in the Fixes section (round-3 reviewers A, B, C:
"confidence intervals only for Table 2"; "'no drop' rests on one run without an interval"). Each interval is a paired
bootstrap over specifications: the three script versions of one specification are resampled together (2,000 draws,
seed 0), and both conditions are scored on exactly the same items. Also: the per-category numbers of the table
condition (quoted in the text but not in Table 6) and the phrase-overlap split of the three-script adapter on the same
1,200 core items as its 94.3% (reviewers A, B: 81% and 94.3% came from different item pools).

usage: PYTHONPATH=src uv run python tools/analyze_diffs.py  ->  results/v1/diffs.md, diffs.json, paper-iclr/tables/diffs.tex,
       paper-iclr/tables/fixes_cats.tex
"""
import glob
import gzip
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, "src")
from stl.score import score_one  # noqa: E402

ITEMS = {json.loads(l)["id"]: json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")}
FIX_ITEMS = {json.loads(l)["id"]: json.loads(l) for l in open("data/v1/fixes/items_fixes.jsonl", encoding="utf-8")}
SUB = set(open("data/v1/frontier_subset_ids.txt", encoding="utf-8").read().split())
CORE = sorted(i for i in SUB if i[:2] in ("A1", "A4", "T2", "D1"))
HELD_TPL = {"send4", "tix2", "rem2", "cal2"}
B, RNG = 2000, random.Random(0)
RNG_SHORT = random.Random(1)


def jl(paths, key="out"):
    out = {}
    for p in paths:
        for line in open(p, encoding="utf-8"):
            if line.strip():
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                out[d["id"]] = d if key is None else d.get(key, "")
    return out


def full(model):
    return jl(p for p in sorted(glob.glob(f"results/raw/v1full/*/out_{model.replace('/', '__')}.jsonl")) if "__recheck" not in p)


def ok(item, text):
    return bool(text is not None and score_one(item, text)["value_ok"])


def paired(a, b, ids, items=ITEMS, pair=lambda i: ITEMS[i]["pair_id"], rng=None):
    """a, b: dicts id -> correct (bool). Returns acc_a, acc_b, diff (b - a) and its 95% interval, n."""
    ids = [i for i in ids if i in a and i in b]
    groups = defaultdict(list)
    for i in ids:
        groups[pair(i)].append((a[i], b[i]))
    keys = list(groups)
    na = sum(x for g in groups.values() for x, _ in g)
    nb = sum(y for g in groups.values() for _, y in g)
    n = len(ids)
    draws = []
    for _ in range(B):
        sa = sb = m = 0
        for k in (keys[(rng or RNG).randrange(len(keys))] for _ in keys):
            for x, y in groups[k]:
                sa += x
                sb += y
                m += 1
        draws.append(100.0 * (sb - sa) / m)
    draws.sort()
    # two-sided bootstrap p-value from the same draws (no extra random numbers, so the intervals are unchanged)
    p = min(1.0, 2 * min(sum(d <= 0 for d in draws), sum(d >= 0 for d in draws)) / B)
    return {"a": 100.0 * na / n, "b": 100.0 * nb / n, "diff": 100.0 * (nb - na) / n,
            "lo": draws[int(0.025 * B)], "hi": draws[int(0.975 * B) - 1], "n": n, "p": p}


res, rows = {}, []


def add(label, a, b, ids, **kw):
    r = paired(a, b, ids, **kw)
    res[label] = r
    rows.append((label, r))
    return r


# 1. Fixes: plain vs +table (A1, A4, T2, D1) and plain vs normaliser (A1, A4, T2), same job, same items
fx = defaultdict(dict)
for p in sorted(glob.glob("results/raw/fixes/out_*.jsonl") + glob.glob("results/raw/fixes/*/out_*.jsonl")):
    for i, d in jl([p], key=None).items():
        fx[d["model"]][i] = d.get("out", "")
NAMES = {"Qwen/Qwen3-8B": "Qwen3-8B", "google/gemma-4-E2B-it": "Gemma 4 E2B", "enstazao/Qalb-1.0-8B-Instruct": "Qalb-1.0 8B"}
fpair = lambda i: FIX_ITEMS[i]["pair_id"]
RW_ITEMS = {json.loads(l)["id"]: json.loads(l) for l in open("kaggle/saturday/items/rows.jsonl", encoding="utf-8")}
rw = defaultdict(dict)
for p in sorted(glob.glob("results/raw/r3/stl-r3-rows*/out_*.jsonl")):
    for i, d in jl([p], key=None).items():
        rw[d["model"]][i] = d.get("out", "")
cats, cats_short = {}, {}
for m in ("google/gemma-4-E2B-it", "Qwen/Qwen3-8B", "enstazao/Qalb-1.0-8B-Instruct"):
    o = fx[m]
    sc = {c: {i.split("#")[0]: ok(FIX_ITEMS[i], o[i]) for i in o if i.endswith("#" + c) and i in FIX_ITEMS} for c in ("plain", "table", "itn")}
    base = sorted(sc["plain"])
    add(f"{NAMES[m]}: +table vs plain (4 core)", sc["plain"], sc["table"], base, pair=lambda i: ITEMS[i]["pair_id"])
    for c in ("A1", "A4", "T2", "D1"):
        r = add(f"{NAMES[m]}: +table vs plain ({c})", sc["plain"], sc["table"], [i for i in base if i[:2] == c], pair=lambda i: ITEMS[i]["pair_id"])
        cats[(m, c)] = r
    add(f"{NAMES[m]}: normaliser vs plain (A1, A4, T2)", sc["plain"], sc["itn"], [i for i in base if i[:2] != "D1"], pair=lambda i: ITEMS[i]["pair_id"])
    # Round 3 (stl-r3-rows): the table with its Numbers line cut to the request's own numerals, same 1,200 base items.
    # Own random stream (RNG_SHORT), so adding these rows leaves every earlier interval unchanged.
    short = {i.split("#")[0]: ok(RW_ITEMS[i], o) for i, o in rw[m].items() if i.endswith("#rows") and i in RW_ITEMS}
    add(f"{NAMES[m]}: +short table vs plain (4 core)", sc["plain"], short, base, pair=lambda i: ITEMS[i]["pair_id"], rng=RNG_SHORT)
    add(f"{NAMES[m]}: +short table vs +table (4 core)", sc["table"], short, base, pair=lambda i: ITEMS[i]["pair_id"], rng=RNG_SHORT)
    for c in ("A1", "A4", "T2", "D1"):
        cats_short[(m, c)] = add(f"{NAMES[m]}: +short table vs +table ({c})", sc["table"], short, [i for i in base if i[:2] == c],
                                 pair=lambda i: ITEMS[i]["pair_id"], rng=RNG_SHORT)
    # D1 items fixed / broken relative to no table, by each table (quoted in the text: "breaks 56, fixes 111 / 120")
    d1 = [i for i in base if i[:2] == "D1" and i in sc["table"] and i in short]
    flips = lambda new: [sum(1 for i in d1 if not sc["plain"][i] and new[i]), sum(1 for i in d1 if sc["plain"][i] and not new[i])]
    res.setdefault("d1_flips", {})[NAMES[m]] = {"table": flips(sc["table"]), "short": flips(short)}

# 2. Thinking: Qwen3 4B / 8B, off (full run, greedy) vs on (sampled)
th = defaultdict(dict)
for p in sorted(glob.glob("results/raw/thinking/*/out_*.jsonl")):
    for i, d in jl([p], key=None).items():
        th[d["model"]][i] = d["out"]
ans = lambda t: t.rsplit("</think>", 1)[1] if "</think>" in t else None
for m, lab in (("Qwen/Qwen3-4B", "Qwen3-4B"), ("Qwen/Qwen3-8B", "Qwen3-8B")):
    off = full(m)
    a = {i: ok(ITEMS[i], off[i]) for i in CORE if i in off}
    b = {i: ok(ITEMS[i], ans(th[m][i])) for i in CORE if i in th[m]}
    add(f"{lab}: thinking on vs off (4 core)", a, b, CORE)
    add(f"{lab}: thinking on vs off (T2)", a, b, [i for i in CORE if i[:2] == "T2"])
    add(f"{lab}: thinking on vs off (D1)", a, b, [i for i in CORE if i[:2] == "D1"])

# 3. Hosted: Flash-Lite off vs high thinking (core), Gemini 3.6 Flash off vs default thinking (subset words)
fl_off = jl(["results/raw/api/out_kaggle__google__gemini-3.5-flash-lite.jsonl"])
fl_on = jl(["results/raw/thinkhosted/out_kaggle__google__gemini-3.5-flash-lite.jsonl"])
add("Gemini 3.5 Flash-Lite: high thinking vs off (4 core)", {i: ok(ITEMS[i], t) for i, t in fl_off.items() if i in ITEMS},
    {i: ok(ITEMS[i], t) for i, t in fl_on.items() if i in ITEMS}, [i for i in CORE if i in fl_on])
f_off = jl(["results/raw/nothink/out_kaggle__google__gemini-3.6-flash.jsonl"])
f_on = jl(["results/raw/v1api/out_kaggle__google__gemini-3.6-flash.jsonl"])
add("Gemini 3.6 Flash: default thinking vs off (4 core)", {i: ok(ITEMS[i], t) for i, t in f_off.items() if i in ITEMS},
    {i: ok(ITEMS[i], t) for i, t in f_on.items() if i in ITEMS}, CORE)

# 4. Adapters
q = lambda pat: jl(sorted(glob.glob(f"results/raw/qlora/*/{pat}")))
base8 = full("Qwen/Qwen3-8B")
runs = {"base": base8, "urhi": q("out_qlora_urhi.jsonl"), "all": q("out_qlora_all.jsonl"), "s1": q("out_qlora_all_s1.jsonl"),
        "allm": q("out_qlora_allm.jsonl"), "tplm": q("out_qlora_tplm.jsonl")}
sco = {k: {i: ok(ITEMS[i], t) for i, t in v.items() if i in ITEMS} for k, v in runs.items()}
add("Qwen3-8B: three-script adapter vs base (4 core)", sco["base"], sco["all"], CORE)
add("Qwen3-8B adapter: all three vs ur+hi, Roman", sco["urhi"], sco["all"], [i for i in CORE if ITEMS[i]["script"] == "rom"])
add("Qwen3-8B adapter: seed 1 vs seed 0 (4 core)", sco["all"], sco["s1"], CORE)
add("Qwen3-8B adapter: all three vs same size, Urdu", sco["allm"], sco["all"], [i for i in CORE if ITEMS[i]["script"] == "ur"])
add("Qwen3-8B adapter: all three vs same size, Devanagari", sco["allm"], sco["all"], [i for i in CORE if ITEMS[i]["script"] == "hi"])
tpl_ids = [i for i in CORE if ITEMS[i]["meta"].get("template") in HELD_TPL]
add("Qwen3-8B adapter: templates held out vs trained (items with those templates)", sco["allm"], sco["tplm"], tpl_ids)

# 5. Ranking claim on the full benchmark (Words): Qwen3.5-9B vs Qwen3-8B, and on all ten word categories
FULL_WORDS = [i for i, it in ITEMS.items() if i[:2] in ("A1", "A4", "T2", "D1")]
ALL10 = [i for i, it in ITEMS.items() if i[:2] not in ("A0", "T0", "D0")]
s8 = {i: ok(ITEMS[i], t) for i, t in base8.items() if i in ITEMS}
q9 = full("Qwen/Qwen3.5-9B")
s9 = {i: ok(ITEMS[i], t) for i, t in q9.items() if i in ITEMS}
e2 = full("google/gemma-4-E2B-it")
se2 = {i: ok(ITEMS[i], t) for i, t in e2.items() if i in ITEMS}
add("Full benchmark Words: Qwen3.5-9B vs Qwen3-8B", s8, s9, FULL_WORDS)
add("Full benchmark all ten: Qwen3.5-9B vs Qwen3-8B", s8, s9, ALL10)
add("Full benchmark Words: Gemma 4 E2B vs Qwen3-8B", s8, se2, FULL_WORDS)
add("Full benchmark all ten: Gemma 4 E2B vs Qwen3-8B", s8, se2, ALL10)

# 6. Phrase overlap of the three-script adapter on the 1,200 core items (same pool as its 94.3%)
train = [json.loads(l) for l in open("data/v1/qlora/train_all.jsonl", encoding="utf-8")]
by_script = defaultdict(list)
for t in train:
    by_script[t["script"]].append(" ".join(t["user"].split()).lower())
ov = defaultdict(lambda: {"seen": [0, 0], "unseen": [0, 0]})
for i in CORE:
    it = ITEMS[i]
    ph = " ".join((it["meta"].get("quantity") or "").split()).lower()
    if not ph or i not in sco["all"]:
        continue
    k = "seen" if any(ph in u for u in by_script[it["script"]]) else "unseen"
    for c in (it["category"][:2], "all"):
        ov[c][k][0] += sco["all"][i]
        ov[c][k][1] += 1
res["overlap_core"] = {c: {k: {"k": v[0], "n": v[1], "acc": 100.0 * v[0] / v[1] if v[1] else None} for k, v in d.items()} for c, d in ov.items()}

# outputs
fmt = lambda r: f"{r['a']:.1f} & {r['b']:.1f} & {r['diff']:+.1f} & [{r['lo']:+.1f}, {r['hi']:+.1f}] & {r['n']}"
# 5. Round 3, NeMo end to end (stl-r3-nemo): NeMo's Hindi ITN output as the model input, vs the raw Devanagari words (full v1
# answers), on the 900 frontier-subset Devanagari items of the nine number categories. Own random stream (RNG_NEMO).
RNG_NEMO = random.Random(2)
NEMO_ITEMS = {json.loads(l)["id"]: json.loads(l) for l in open("kaggle/saturday/items/nemo.jsonl", encoding="utf-8")}
nm = defaultdict(dict)
for p in sorted(glob.glob("results/raw/r3/stl-r3-nemo*/out_*.jsonl")):
    for i, d in jl([p], key=None).items():
        nm[d["model"]][i] = d.get("out", "")
for m in ("google/gemma-4-E2B-it", "Qwen/Qwen3-8B", "enstazao/Qalb-1.0-8B-Instruct"):
    fv = full(m)
    new = {i.split("#")[0]: ok(NEMO_ITEMS[i], o) for i, o in nm[m].items() if i in NEMO_ITEMS}
    old = {i: ok(ITEMS[i], fv[i]) for i in new if i in fv}
    add(f"{NAMES[m]}: NeMo ITN input vs words (Devanagari, 9 number categories)", old, new, sorted(new), rng=RNG_NEMO)

# 6. Round 3, sampled thinking off (stl-r3-sample): thinking off with the thinking runs' sampling, 3 seeds, vs greedy thinking off
# (full v1) on the 1,200 core items. Per item the sampled score is the mean over the seeds. Own random stream (RNG_SAMPLE).
RNG_SAMPLE = random.Random(3)
smp = defaultdict(lambda: defaultdict(dict))
for p in sorted(glob.glob("results/raw/r3/stl-r3-sample*/out_*__sample*.jsonl")):
    for i, d in jl([p], key=None).items():
        smp[d["model"]][d["fmt"]][i] = d.get("out", "")
for m, lab in (("Qwen/Qwen3-4B", "Qwen3-4B"), ("Qwen/Qwen3-8B", "Qwen3-8B")):
    off = full(m)
    seeds = sorted(smp[m])
    assert len(seeds) == 3, (m, seeds)
    g = {i: ok(ITEMS[i], off[i]) for i in CORE if i in off}
    sm = {i: sum(ok(ITEMS[i], smp[m][f][i]) for f in seeds) / 3 for i in CORE if all(i in smp[m][f] for f in seeds)}
    add(f"{lab}: sampled 3-seed mean vs greedy (4 core)", g, sm, CORE, rng=RNG_SAMPLE)

# 7. Round 3, digit twins (stl-r3-twins-b): each frontier-subset item of the nine number categories with its quantity in plain digits,
# vs the same request in words (full v1 answers); Gemma 4 E2B, E4B, 12B. Own random stream (RNG_TWIN).
RNG_TWIN = random.Random(5)
TWIN_ITEMS = {json.loads(l)["id"]: json.loads(l) for l in open("kaggle/saturday/items/twins.jsonl", encoding="utf-8")}
tw = defaultdict(dict)
for p in sorted(glob.glob("results/raw/r3/stl-r3-twins-b*/out_*.jsonl")):
    for i, d in jl([p], key=None).items():
        if i in TWIN_ITEMS:
            tw[d["model"]][i] = d.get("out", "")
for m, lab in (("google/gemma-4-E2B-it", "Gemma 4 E2B"), ("google/gemma-4-E4B-it", "Gemma 4 E4B"), ("google/gemma-4-12B-it", "Gemma 4 12B")):
    fv = full(m)
    new = {i.split("#")[0]: ok(TWIN_ITEMS[i], o) for i, o in tw[m].items()}
    old = {i: ok(ITEMS[i], fv[i]) for i in new if i in fv}
    add(f"{lab}: digit twin vs words (9 number categories)", old, new, sorted(new), rng=RNG_TWIN)

# 7b. Round 3, digit twins for the other ten open models (stl-r3-twins-a, same items). Own random stream (RNG_TWIN_A), so the
# Gemma rows above keep their intervals; skipped while the kernel has no output.
RNG_TWIN_A = random.Random(7)
tw_a = defaultdict(dict)
for p in sorted(glob.glob("results/raw/r3/stl-r3-twins-a*/out_*.jsonl")):
    for i, d in jl([p], key=None).items():
        if i in TWIN_ITEMS:
            tw_a[d["model"]][i] = d.get("out", "")
for m, lab in (("Qwen/Qwen3-1.7B", "Qwen3-1.7B"), ("Qwen/Qwen3-4B", "Qwen3-4B"), ("Qwen/Qwen3-8B", "Qwen3-8B"),
               ("Qwen/Qwen3.5-2B", "Qwen3.5-2B"), ("Qwen/Qwen3.5-4B", "Qwen3.5-4B"), ("Qwen/Qwen3.5-9B", "Qwen3.5-9B"),
               ("unsloth/Llama-3.1-8B-Instruct", "Llama-3.1-8B"), ("enstazao/Qalb-1.0-8B-Instruct", "Qalb-1.0 8B"),
               ("large-traversaal/Alif-1.0-8B-Instruct", "Alif-1.0 8B"), ("nvidia/Nemotron-4-Mini-Hindi-4B-Instruct", "Nemotron-Mini-Hindi 4B")):
    if not tw_a.get(m):
        continue
    fv = full(m)
    new = {i.split("#")[0]: ok(TWIN_ITEMS[i], o) for i, o in tw_a[m].items()}
    old = {i: ok(ITEMS[i], fv[i]) for i in new if i in fv}
    add(f"{lab}: digit twin vs words (9 number categories)", old, new, sorted(new), rng=RNG_TWIN_A)

# 8. Round 3, native tool calling (stl-r3-native): the model's own chat template with the tools as schemas, vs our inline JSON
# prompt (full v1 answers), on the 1,200 core items; a reply without a parsable call counts as wrong. Own random stream (RNG_NATIVE).
RNG_NATIVE = random.Random(6)
NAT_ITEMS = {json.loads(l)["id"]: json.loads(l) for l in open("kaggle/saturday/items/native.jsonl", encoding="utf-8")}
nt = defaultdict(dict)
for p in sorted(glob.glob("results/raw/r3/stl-r3-native*/out_*.jsonl")):
    for i, d in jl([p], key=None).items():
        if i in NAT_ITEMS:
            nt[d["model"]][i] = d.get("out", "")
for m, lab in (("Qwen/Qwen3-8B", "Qwen3-8B"), ("Qwen/Qwen3.5-9B", "Qwen3.5-9B"), ("google/gemma-4-E4B-it", "Gemma 4 E4B"),
               ("nvidia/Nemotron-4-Mini-Hindi-4B-Instruct", "Nemotron-Mini-Hindi 4B"), ("unsloth/Llama-3.1-8B-Instruct", "Llama-3.1-8B")):
    fv = full(m)
    new = {i.split("#")[0]: ok(NAT_ITEMS[i], o) for i, o in nt[m].items()}
    old = {i: ok(ITEMS[i], fv[i]) for i in new if i in fv}
    add(f"{lab}: native tools vs JSON prompt (4 core)", old, new, CORE, rng=RNG_NATIVE)

md = ["# Paired differences (bootstrap over specifications, 2,000 draws)", "", "| comparison | A | B | B - A | 95% CI | n |", "|---|---|---|---|---|---|"]
md += [f"| {l} | {r['a']:.1f} | {r['b']:.1f} | {r['diff']:+.1f} | [{r['lo']:+.1f}, {r['hi']:+.1f}] | {r['n']} |" for l, r in rows]
md += ["", "## Three-script adapter, 1,200 core items: number phrase seen in training or not", "", "| category | seen | unseen |", "|---|---|---|"]
for c in ("A1", "A4", "T2", "D1", "all"):
    d = res["overlap_core"].get(c)
    if d:
        cell = lambda k: f"{d[k]['acc']:.1f} (n={d[k]['n']})" if d[k]["n"] else "-"
        md.append(f"| {c} | {cell('seen')} | {cell('unseen')} |")
num = lambda x: ("$-$" if x < 0 else "$+$") + f"{abs(x):.1f}"
SKIP = ("+table vs plain (A1)", "+table vs plain (A4)", "+table vs plain (T2)", "+table vs plain (D1)",
        "+short table vs +table (A4)", "+short table vs +table (T2)", "+short table vs +table (D1)")
tex = ["\\begin{tabular}{@{}lrrrrr@{}}", "\\toprule", "Comparison: A $\\rightarrow$ B & A & B & B$-$A & 95\\% interval & $n$\\\\", "\\midrule"]
for l, r in rows:
    if any(l.endswith(k) for k in SKIP):
        continue
    m = re.match(r"^(?P<pre>[^:]*: )?(?P<b>.+?) vs (?P<a>.+?)(?P<post> \([^)]*\)|, [A-Za-z]+)?$", l)
    lab = (m["pre"] or "") + m["a"] + " $\\rightarrow$ " + m["b"] + (m["post"] or "") if m else l
    lab = lab.replace("+short table", "+short")
    tex.append(f"{lab} & {r['a']:.1f} & {r['b']:.1f} & {num(r['diff'])} & [{num(r['lo'])}, {num(r['hi'])}] & {r['n']}\\\\")
tex += ["\\bottomrule", "\\end{tabular}"]
Path("paper-iclr/tables/diffs.tex").write_text("\n".join(tex) + "\n", encoding="utf-8")
ct = ["\\begin{tabular}{@{}llrrrr@{}}", "\\toprule", "Model & condition & A1 & A4 & T2 & D1\\\\"]
for m in ("google/gemma-4-E2B-it", "Qwen/Qwen3-8B", "enstazao/Qalb-1.0-8B-Instruct"):
    ct.append("\\midrule")
    ct.append(NAMES[m] + " & plain & " + " & ".join(f"{cats[(m, c)]['a']:.1f}" for c in ("A1", "A4", "T2", "D1")) + "\\\\")
    ct.append(" & +table & " + " & ".join(f"{cats[(m, c)]['b']:.1f}" for c in ("A1", "A4", "T2", "D1")) + "\\\\")
    ct.append(" & +short & " + " & ".join(f"{cats_short[(m, c)]['b']:.1f}" for c in ("A1", "A4", "T2", "D1")) + "\\\\")
ct += ["\\bottomrule", "\\end{tabular}"]
Path("paper-iclr/tables/fixes_cats.tex").write_text("\n".join(ct) + "\n", encoding="utf-8")
Path("results/v1/diffs.md").write_text("\n".join(md) + "\n", encoding="utf-8")
Path("results/v1/diffs.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print("\n".join(md))
