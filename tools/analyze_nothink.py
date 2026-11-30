"""Gemini 3.6 Flash with thinking OFF (reasoning_effort "none" through the Kaggle Benchmarks proxy) vs the same model
with thinking (the paper's frontier run), on the frontier subset (reviewer W7: is it thinking or the model?).

usage: PYTHONPATH=src python3 tools/analyze_nothink.py  ->  results/v1/nothink.md + nothink.json
"""
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, "src")
from stl.score import score_one, WORD_CATS, DIGIT_CATS  # noqa: E402

ITEMS = {json.loads(l)["id"]: json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")}
SUB = set(open("data/v1/frontier_subset_ids.txt", encoding="utf-8").read().split())
runs = {"off": "results/raw/nothink/out_kaggle__google__gemini-3.6-flash.jsonl",
        "on": "results/raw/v1api/out_kaggle__google__gemini-3.6-flash.jsonl"}
res = {}
for k, path in runs.items():
    o = {json.loads(l)["id"]: json.loads(l) for l in open(path, encoding="utf-8")}
    ids = sorted(SUB & set(o))
    sc = {i: score_one(ITEMS[i], o[i]["out"])["value_ok"] for i in ids}
    w = [i for i in ids if ITEMS[i]["category"] in WORD_CATS]
    d = [i for i in ids if ITEMS[i]["category"] in DIGIT_CATS]
    by_s = defaultdict(list)
    by_c = defaultdict(list)
    for i in w:
        by_s[ITEMS[i]["script"]].append(sc[i])
    for i in ids:
        by_c[ITEMS[i]["category"][:2]].append(sc[i])
    tout = sorted(o[i].get("tout", 0) for i in ids)
    res[k] = {"n": len(ids), "words": 100 * sum(sc[i] for i in w) / len(w), "digits": 100 * sum(sc[i] for i in d) / len(d),
              "by_script": {s: 100 * sum(v) / len(v) for s, v in by_s.items()},
              "by_cat": {c: 100 * sum(v) / len(v) for c, v in sorted(by_c.items())},
              "median_out_tokens": tout[len(tout) // 2]}
md = ["# Gemini 3.6 Flash with and without thinking (frontier subset)", "",
      "| thinking | items | Words | Urdu | Roman | Devanagari | Digits | median output tokens |", "|---|---|---|---|---|---|---|---|"]
for k in ("off", "on"):
    r = res[k]
    b = r["by_script"]
    md.append(f"| {k} | {r['n']} | {r['words']:.1f} | {b['ur']:.1f} | {b['rom']:.1f} | {b['hi']:.1f} | {r['digits']:.1f} | {r['median_out_tokens']} |")
md += ["", "| category | off | on |", "|---|---|---|"]
md += [f"| {c} | {res['off']['by_cat'][c]:.1f} | {res['on']['by_cat'][c]:.1f} |" for c in res["off"]["by_cat"]]
# Gemini 3.5 Flash-Lite with high thinking on the 1,200 core word items (A1, A4, T2, D1) vs its no-thinking run
fl_on = {json.loads(l)["id"]: json.loads(l) for l in open("results/raw/thinkhosted/out_kaggle__google__gemini-3.5-flash-lite.jsonl", encoding="utf-8")}
fl_off = {json.loads(l)["id"]: json.loads(l) for l in open("results/raw/api/out_kaggle__google__gemini-3.5-flash-lite.jsonl", encoding="utf-8")}
core = sorted(i for i in fl_on if i in fl_off and i in SUB)
fr = {}
for k, o in (("off", fl_off), ("on", fl_on)):
    ok = {i: score_one(ITEMS[i], o[i]["out"])["value_ok"] for i in core}
    by_s, by_c = defaultdict(list), defaultdict(list)
    for i in core:
        by_s[ITEMS[i]["script"]].append(ok[i]); by_c[ITEMS[i]["category"][:2]].append(ok[i])
    tout = sorted(o[i].get("tout", 0) for i in core)
    fr[k] = {"n": len(core), "words": 100 * sum(ok.values()) / len(core), "by_script": {s_: 100 * sum(v) / len(v) for s_, v in by_s.items()},
             "by_cat": {c: 100 * sum(v) / len(v) for c, v in sorted(by_c.items())}, "median_out_tokens": tout[len(tout) // 2]}
res["flashlite_core"] = fr
md += ["", "## Gemini 3.5 Flash-Lite, 1,200 core word items: thinking off vs high", "",
       "| thinking | Words | Urdu | Roman | Devanagari | A1 | A4 | T2 | D1 | median output tokens |", "|---|---|---|---|---|---|---|---|---|---|"]
for k in ("off", "on"):
    r = fr[k]; b = r["by_script"]; c = r["by_cat"]
    md.append(f"| {k} | {r['words']:.1f} | {b['ur']:.1f} | {b['rom']:.1f} | {b['hi']:.1f} | {c['A1']:.1f} | {c['A4']:.1f} | {c['T2']:.1f} | {c['D1']:.1f} | {r['median_out_tokens']} |")
Path("results/v1/nothink.md").write_text("\n".join(md) + "\n", encoding="utf-8")
Path("results/v1/nothink.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print("\n".join(md))
