"""Recompute the numbers in paper/main.tex from the raw files and compare.

usage (from the paper folder):
    PYTHONIOENCODING=utf-8 PYTHONPATH=src uv run python tools/check_paper_numbers.py

Every line says OK or DIFF. Nothing here is copied from the paper: the script reads
the raw model outputs, the items, the judge files and the paper's table, and recomputes.
"""
import collections
import datetime as dt
import hashlib
import gzip
import json
import re
import subprocess
import sys

sys.path.insert(0, "src")
from stl.score import main as score_files, date_value, WORD_CATS, DIGIT_CATS  # noqa: E402

KT = "data/killtest.jsonl"
R = "results/raw/"
# Table 2 rows (label, size as printed in the paper) -> raw output files of the diagnostic run
FILES = {
    ("Qalb-1.0 (Urdu)", "8B"): [R + "v4/out_enstazao__Qalb-1.0-8B-Instruct.jsonl"],
    ("Qwen3", "8B"): [R + "v1/out_Qwen__Qwen3-8B.jsonl"],
    ("Qwen3.5", "9B"): [R + "v2/out_Qwen__Qwen3.5-9B.jsonl"],
    ("Gemma 4", "E4B"): [R + "v2/out_google__gemma-4-E4B-it.jsonl"],
    ("Qwen3.8", "27B"): [R + "api/out_groq__qwen__qwen3.8-27b.jsonl"],
    ("gpt-oss (low reasoning)", "120B MoE"): [R + "api/out_groq__openai__gpt-oss-120b.jsonl"],
    ("Gemma 4", "12B"): [R + "v2/out_google__gemma-4-12B-it.jsonl", R + "v4/out_google__gemma-4-12B-it.jsonl"],
    ("Gemma 4", "31B"): [R + "api/out_gemini__gemma-4-31b-it.jsonl"],
    ("Gemini 3.5 Flash-Lite", "API"): [R + "api/out_gemini__gemini-3.5-flash-lite.jsonl"],
    ("gpt-5.4-mini (low reasoning)", "API"): [R + "api/out_openai__gpt-5.4-mini.jsonl"],
    ("Gemini 3.6 Flash (thinking)", "API"): [R + "api/out_kaggle__google__gemini-3.6-flash.jsonl"],
}
n_ok = n_diff = 0


def check(what, paper, computed, tol=0.051):
    global n_ok, n_diff
    good = abs(float(paper) - float(computed)) < tol
    n_ok += good
    n_diff += not good
    print(f"  {'OK  ' if good else 'DIFF'} {what}: paper {paper} | recomputed {computed}")


def pct(xs):
    return round(100 * sum(xs) / len(xs), 1) if xs else float("nan")


tex = open("paper/main.tex", encoding="utf-8").read()

print("1. Table 2 (diagnostic set), every cell")
body = tex.split(r"\label{tab:main}")[0].split(r"\midrule")[-1].split(r"\bottomrule")[0]
for line in body.strip().splitlines():
    cells = [c.strip() for c in line.rstrip("\\ ").split("&")]
    label, size, nums = cells[0], cells[1], cells[2:]
    rows = score_files(KT, FILES[(label, size)])
    w = [r["value_ok"] for r in rows if r["category"] in WORD_CATS]
    d = [r["value_ok"] for r in rows if r["category"] in DIGIT_CATS]
    by = {s: [r["value_ok"] for r in rows if r["category"] in WORD_CATS and r["script"] == s] for s in ("ur", "rom", "hi")}
    got = [pct(w), pct(by["ur"]), pct(by["rom"]), pct(by["hi"]), pct(d)]
    print(f"{label} {size}  (word items scored: {len(w)}, digit items: {len(d)})")
    for name, p, g in zip(["Words", "Urdu", "Roman", "Devanagari", "Digits"], nums, got):
        check(name, p, g)

print("\n2. Deixis: past-tense kal read as tomorrow")
items = {json.loads(l)["id"]: json.loads(l) for l in open(KT, encoding="utf-8")}
for key, paper_k in ((("Qwen3", "8B"), 26), (("Gemma 4", "E4B"), 23)):
    rows = [r for r in score_files(KT, FILES[key]) if r["category"] == "D1_deixis_tense"
            and r["meta"].get("day") == "kal" and r["meta"].get("tense") == "past"]
    tomorrow = sum(date_value(r["pred"]) == (dt.date.fromisoformat(items[r["id"]]["ref_date"]) + dt.timedelta(days=1)).isoformat()
                   for r in rows)
    check(f"{key[0]} {key[1]} past-kal items -> tomorrow (out of {len(rows)}; paper says of 39)", paper_k, tomorrow)

print("\n3. What breaks frontier models (paper: paune x lakh/crore 22-40% error, sawa x crore 11-44%, irregular 5-16%)")
for key in (("gpt-5.4-mini (low reasoning)", "API"), ("Gemini 3.5 Flash-Lite", "API")):
    rows = score_files(KT, FILES[key])
    print(f"{key[0]}:")
    for frac in ("paune", "sawa"):
        for scale in ("lakh", "crore"):
            sel = [r for r in rows if r["category"] == "A4_frac_scale" and ["frac", frac] in r["meta"]["spec"] and ["scale", scale] in r["meta"]["spec"]]
            if sel:
                print(f"     {frac} x {scale}: error {100 - pct([r['value_ok'] for r in sel]):.1f}% (n={len(sel)})")
    a1 = [r for r in rows if r["category"] == "A1_irregular"]
    print(f"     irregular numerals (A1): error {100 - pct([r['value_ok'] for r in a1]):.1f}% (n={len(a1)}); "
          + "money / count: " + " / ".join(f"{100 - pct([r['value_ok'] for r in a1 if items[r['id']]['target_field'] == f]):.1f}%" for f in ("amount", "count"))
          + "; by script: " + ", ".join(f"{s} {100 - pct([r['value_ok'] for r in a1 if r['script'] == s]):.1f}%" for s in ("ur", "rom", "hi")))
print("  (compare these by eye with the ranges in the Results section)")

print("\n4. Validation numbers")
agg = json.load(open("validation/agg_items.json", encoding="utf-8"))
check("sample size", 507, len(agg), 0.5)
check("gpt-5.4 recovered gold", 506, sum(bool(x["agree"].get("gpt-5.4")) for x in agg), 0.5)
check("Flash-Lite recovered gold", 503, sum(bool(x["agree"].get("gemini-3.5-flash-lite")) for x in agg), 0.5)
check("both judges", 502, sum(bool(x["agree"].get("gpt-5.4")) and bool(x["agree"].get("gemini-3.5-flash-lite")) for x in agg), 0.5)
st = collections.Counter(x["status"] for x in agg)
check("accepted by tie-breaker (2 of 3)", 3, st["accept_2of3"], 0.5)
nat = [v for x in agg for v in x["natural"] if v is not None]
check("naturalness mean (1-3)", 2.96, round(sum(nat) / len(nat), 2), 0.006)
ref = json.load(open("validation/refcheck.json", encoding="utf-8"))
check("CLDR Urdu main forms match, v1 (run validation/refcheck.py first)", 95, sum(r["ur_canon_match"] for r in ref), 0.5)
check("CLDR Hindi main forms match", 86, sum(r["hi_canon_match"] for r in ref), 0.5)
old = json.loads(subprocess.run(["git", "show", "7a228d3:validation/refcheck.json"], capture_output=True, text=True, encoding="utf-8").stdout)
check("CLDR Urdu main forms match, initially (git 7a228d3)", 92, sum(r["ur_canon_match"] for r in old), 0.5)

print("\n5. Benchmark size and file integrity")
v1 = [json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")]
check("v1 items", 9750, len(v1), 0.5)
cats = collections.Counter(x["category"] for x in v1)
check("categories", 13, len(cats), 0.5)
check("items per category (min)", 750, min(cats.values()), 0.5)
man = json.load(open("data/v1/MANIFEST.json", encoding="utf-8"))
sha = hashlib.sha256(gzip.open("data/v1/items.jsonl.gz").read()).hexdigest()
want = json.dumps(man)
print(f"  {'OK  ' if sha[:8] in want else 'DIFF'} sha256 of items.jsonl = {sha[:16]}... (MANIFEST has it: {sha[:8] in want})")
kt = collections.Counter(x["category"] for x in items.values())
check("diagnostic set size", 750, len(items), 0.5)

print(f"\nSUMMARY: {n_ok} OK, {n_diff} DIFF")
