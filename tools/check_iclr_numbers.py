"""Check every full-benchmark number written in the TEXT of paper-iclr/main.tex against a fresh
recomputation from the raw outputs (tables are generated, so they are not checked here).

usage: PYTHONIOENCODING=utf-8 PYTHONPATH=src uv run --with matplotlib python tools/check_iclr_numbers.py
Runs tools/analyze_v1.py first (raw outputs -> results/v1/analysis.json), then compares.
A DIFF means the text must be updated (e.g. after a new model run was added).
"""
import importlib.util
import io
import contextlib
import json

spec = importlib.util.spec_from_file_location("an", "tools/analyze_v1.py")
an = importlib.util.module_from_spec(spec)
spec.loader.exec_module(an)
with contextlib.redirect_stdout(io.StringIO()):
    an.main()
r = json.load(open("results/v1/analysis.json", encoding="utf-8"))
C, S = r["complete"], r["subset"]
n_ok = n_diff = 0


def check(what, paper, got, tol=0.051):
    global n_ok, n_diff
    good = abs(float(paper) - float(got)) < tol
    n_ok += good
    n_diff += not good
    print(f"  {'OK  ' if good else 'DIFF'} {what}: paper {paper} | recomputed {got}")


def cat_mean(c):
    return sum(sum(C[m]["cells"][f"{c}|{s}"] for s in ("ur", "rom", "hi")) / 3 for m in C) / len(C)


def tax(which, c, e):
    t = r[which].get(c, {})
    return 100 * t.get(e, 0) / sum(t.values()) if t else float("nan")


print(f"complete open-model runs: {len(C)} ({', '.join(sorted(C))})")
check("number of complete open models ('eleven')", 11, len(C), 0.5)
dig = [v["digits"] for v in C.values()]
wor = [v["words"] for v in C.values()]
gap = [v["gap"] for v in C.values()]
check("digits min (79)", 79, round(min(dig)), 0.5); check("digits max (98)", 98, round(max(dig)), 0.5)
check("words min (3)", 3, round(min(wor)), 0.5); check("words max (62)", 62, round(max(wor)), 0.5)
check("gap min (37)", 37, round(min(gap)), 0.5); check("gap max (89)", 89, round(max(gap)), 0.5)
urdu = [C[m]["words"] for m in C if m.startswith(("enstazao", "large-traversaal"))]
check("Urdu-adapted min (11.5)", 11.5, round(min(urdu), 1)); check("Urdu-adapted max (11.8)", 11.8, round(max(urdu), 1))
check("Urdu-adapted digits min (79)", 79, round(min(C[m]["digits"] for m in C if m.startswith(("enstazao", "large-traversaal")))), 0.5)
check("Urdu-adapted digits max (82)", 82, round(max(C[m]["digits"] for m in C if m.startswith(("enstazao", "large-traversaal")))), 0.5)
check("Qwen3.5-9B words (23.1)", 23.1, round(C["Qwen/Qwen3.5-9B"]["words"], 1))
check("Qwen3-8B words (25.6)", 25.6, round(C["Qwen/Qwen3-8B"]["words"], 1))
check("Qwen3-4B words (10.4)", 10.4, round(C["Qwen/Qwen3-4B"]["words"], 1))
check("Qwen3-4B is the best general model of half the size of the Urdu 8Bs (10.4 = max of 4B/2B/1.7B)", 10.4, round(max(C[m]["words"] for m in C if any(x in m for x in ("-4B", "-2B", "-1.7B"))), 1))
check("Urdu-adapted max < half of Qwen3-8B (1 = true)", 1, int(max(urdu) < C["Qwen/Qwen3-8B"]["words"] / 2), 0.5)
check("Qwen3-8B Urdu script (31.0)", 31.0, round(C["Qwen/Qwen3-8B"]["by_script"]["ur"], 1))
check("Gemma 4 E2B Urdu script (27.0)", 27.0, round(C["google/gemma-4-E2B-it"]["by_script"]["ur"], 1))
check("Qwen3-8B is third in Urdu script, after 12B and E4B (1 = true)", 1, int(sorted(C, key=lambda m: -C[m]["by_script"]["ur"])[:3] == ["google/gemma-4-12B-it", "google/gemma-4-E4B-it", "Qwen/Qwen3-8B"]), 0.5)
check("Gemma 4 E2B words (30.1)", 30.1, round(C["google/gemma-4-E2B-it"]["words"], 1))
check("Gemma 4 12B is the best complete model (1 = true)", 1, int(max(C, key=lambda m: C[m]["words"]) == "google/gemma-4-12B-it"), 0.5)
check("Gemma 4 12B words (61.6)", 61.6, round(C["google/gemma-4-12B-it"]["words"], 1))
check("Gemma 4 12B Urdu script (58.6)", 58.6, round(C["google/gemma-4-12B-it"]["by_script"]["ur"], 1))
check("Gemma 4 12B gap (36.8)", 36.8, round(C["google/gemma-4-12B-it"]["gap"], 1))
check("E4B and E2B ahead of Qwen3-8B and Qwen3.5-9B (1 = true)", 1, int(min(C[m]["words"] for m in ("google/gemma-4-E4B-it", "google/gemma-4-E2B-it")) > max(C[m]["words"] for m in ("Qwen/Qwen3-8B", "Qwen/Qwen3.5-9B"))), 0.5)
check("Gemma 4 E4B words (41.6)", 41.6, round(C["google/gemma-4-E4B-it"]["words"], 1))
check("Gemma 4 E4B Urdu script (36.0)", 36.0, round(C["google/gemma-4-E4B-it"]["by_script"]["ur"], 1))
best_hi = sum(max(v["by_script"], key=v["by_script"].get) == "hi" for v in C.values())
worst_rom = sum(min(v["by_script"], key=v["by_script"].get) == "rom" for v in C.values())
check("Devanagari best for all", len(C), best_hi, 0.5)
check("Roman worst for ten", 10, worst_rom, 0.5)
rom_exc = [m for m, v in C.items() if min(v["by_script"], key=v["by_script"].get) != "rom"]
check("Roman exception is Qwen3.5-2B (1 = true)", 1, int(rom_exc == ["Qwen/Qwen3.5-2B"]), 0.5)
for c, p, nd in (("D0_aaj", 99, 0), ("T0_digits", 94, 0), ("T1_plain_clock", 72, 0), ("A1_irregular", 10, 0),
                 ("T2_frac_clock", 23, 0), ("A3_lakh_crore", 11, 0), ("A4_frac_scale", 19.0, 1), ("A6_mixed", 47.1, 1), ("A0_digits", 84, 0)):
    check(f"category mean {c}", p, round(cat_mean(c), nd), 0.5 if nd == 0 else 0.051)
check("A0 errors that are x10^k", 94, round(tax("taxonomy_open", "A0_digits", "scale slip (x10^k)")), 0.5)
check("A1 numeral misread", 92, round(tax("taxonomy_open", "A1_irregular", "numeral misread")), 0.5)
check("A4 fraction dropped", 34, round(tax("taxonomy_open", "A4_frac_scale", "fraction dropped")), 0.5)
check("A4 fraction misread", 48, round(tax("taxonomy_open", "A4_frac_scale", "fraction misread")), 0.5)
check("T2 minutes dropped", 42, round(tax("taxonomy_open", "T2_frac_clock", "minutes dropped (on the hour)")), 0.5)
check("D1 read as today", 53, round(tax("taxonomy_open", "D1_deixis_tense", "read as today")), 0.5)
check("D1 tense flipped", 19, round(tax("taxonomy_open", "D1_deixis_tense", "tense flipped (past<->future)")), 0.5)
check("frontier T3 'bajne mein' as past", 37, round(tax("taxonomy_frontier", "T3_minutes", "'bajne mein' (to) read as past")), 0.5)
# gpt-oss real-date answers on D items of the subset
oss = an.load(["results/raw/api/out_kaggle__gpt-oss-120b.jsonl"])["kaggle:gpt-oss-120b"]
dids = [i for i in an.SUBSET if an.ITEMS[i]["category"].startswith("D")]
check("gpt-oss D answers (600)", 600, len(dids), 0.5)
check("gpt-oss 'ignored the stated today' (58)", 58, sum(an.classify(an.ITEMS[i], oss[i]) == "ignored the stated today" for i in dids), 0.5)
fl, go = S["kaggle:google/gemini-3.5-flash-lite"], S["kaggle:gpt-oss-120b"]
check("subset size (3900)", 3900, len(an.SUBSET), 0.5)
check("Flash-Lite words", 91.0, round(fl["words"], 1)); check("Flash-Lite digits", 99.2, round(fl["digits"], 1))
check("gpt-oss words", 55.5, round(go["words"], 1))
check("Flash-Lite Roman", 82.8, round(fl["by_script"]["rom"], 1)); check("gpt-oss Roman", 37.5, round(go["by_script"]["rom"], 1))
fm = lambda c: round(sum(fl["cells"][f"{c}|{s}"] for s in ("ur", "rom", "hi")) / 3, 1)
check("Flash-Lite A3", 71.0, fm("A3_lakh_crore")); check("Flash-Lite A4", 85.7, fm("A4_frac_scale")); check("Flash-Lite A1", 87.3, fm("A1_irregular"))
g36, g31 = S["kaggle:google/gemini-3.6-flash"], S["gemini:gemma-4-31b-it"]
check("Gemini 3.6 Flash words (99.9)", 99.9, round(g36["words"], 1))
check("Gemma 4 31B words (91.5)", 91.5, round(g31["words"], 1)); check("Gemma 4 31B Roman (85.1)", 85.1, round(g31["by_script"]["rom"], 1))
check("Gemma 4 31B digits (100)", 100, round(g31["digits"]), 0.5)
import sys as _s; _s.path.insert(0, "src")
from stl.score import score_one as _so
_g36 = an.load(["results/raw/v1api/out_kaggle__google__gemini-3.6-flash.jsonl"])["kaggle:google/gemini-3.6-flash"]
check("Gemini 3.6 Flash errors on the subset (4)", 4, sum(not _so(an.ITEMS[i], _g36[i])["value_ok"] for i in an.SUBSET), 0.5)
check("Gemma 4 31B scored items (3895)", 3895, sum(1 for i in an.SUBSET if i in an.load(["results/raw/v1api/out_gemini__gemma-4-31b-it.jsonl"])["gemini:gemma-4-31b-it"]), 0.5)
within = max(abs(S[m]["words"] - C[m]["words"]) for m in C)
check("open models subset vs full: max |diff| <= 1 point (1 = true)", 1, int(within <= 1.0), 0.5)
print(f"\nSUMMARY: {n_ok} OK, {n_diff} DIFF")
