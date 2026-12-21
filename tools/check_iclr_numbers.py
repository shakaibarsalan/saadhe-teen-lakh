"""Check every full-benchmark number written in the TEXT of paper-iclr/main.tex against a fresh
recomputation from the raw outputs (tables are generated, so they are not checked here).

usage: PYTHONIOENCODING=utf-8 PYTHONPATH=src uv run --with matplotlib python tools/check_iclr_numbers.py
Runs tools/analyze_v1.py first (raw outputs -> results/v1/analysis.json), then compares.
A DIFF means the text must be updated (e.g. after a new model run was added).
"""
import importlib.util
import io
import contextlib
import glob
import json
import re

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
check("number of complete open models ('thirteen')", 13, len(C), 0.5)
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
check("Qwen3-4B is the best general model of half the size of the Urdu 8Bs (10.4 = max of 4B/2B/1.7B)", 10.4, round(max(C[m]["words"] for m in C if m.startswith("Qwen/") and any(x in m for x in ("-4B", "-2B", "-1.7B"))), 1))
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
check("Roman worst for eleven", 11, worst_rom, 0.5)
rom_exc = [m for m, v in C.items() if min(v["by_script"], key=v["by_script"].get) != "rom"]
check("Roman exceptions are Qwen3.5-2B and Nemotron (1 = true)", 1, int(sorted(rom_exc) == ["Qwen/Qwen3.5-2B", "nvidia/Nemotron-4-Mini-Hindi-4B-Instruct"]), 0.5)
check("Nemotron weakest script is Urdu (1 = true)", 1, int(min(C["nvidia/Nemotron-4-Mini-Hindi-4B-Instruct"]["by_script"], key=C["nvidia/Nemotron-4-Mini-Hindi-4B-Instruct"]["by_script"].get) == "ur"), 0.5)
for c, p, nd in (("D0_aaj", 98, 0), ("T0_digits", 93, 0), ("T1_plain_clock", 71, 0), ("A1_irregular", 11, 0),
                 ("T2_frac_clock", 22, 0), ("A3_lakh_crore", 12, 0), ("A4_frac_scale", 19.2, 1), ("A6_mixed", 47.3, 1), ("A0_digits", 84, 0)):
    check(f"category mean {c}", p, round(cat_mean(c), nd), 0.5 if nd == 0 else 0.051)
check("A0 errors that are x10^k", 93, round(tax("taxonomy_open", "A0_digits", "scale slip (x10^k)")), 0.5)
check("A1 numeral misread", 91, round(tax("taxonomy_open", "A1_irregular", "numeral misread")), 0.5)
check("A4 fraction dropped", 33, round(tax("taxonomy_open", "A4_frac_scale", "fraction dropped")), 0.5)
check("A4 fraction misread", 46, round(tax("taxonomy_open", "A4_frac_scale", "fraction misread")), 0.5)
check("T2 minutes dropped", 41, round(tax("taxonomy_open", "T2_frac_clock", "minutes dropped (on the hour)")), 0.5)
check("D1 read as today", 52, round(tax("taxonomy_open", "D1_deixis_tense", "read as today")), 0.5)
check("D1 tense flipped", 18, round(tax("taxonomy_open", "D1_deixis_tense", "tense flipped (past<->future)")), 0.5)
check("T3 bajne mein as past, open models (26)", 26, round(tax("taxonomy_open", "T3_minutes", "bajne mein (to) read as past")), 0.5)
check("frontier T3 'bajne mein' as past", 37, round(tax("taxonomy_frontier", "T3_minutes", "bajne mein (to) read as past")), 0.5)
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
check("open models subset vs full: max |diff| (1.2)", 1.2, round(within, 1))
# fixes and thinking (results/v1/fixes.json from tools/analyze_fixes.py, results/v1/thinking.json from tools/analyze_thinking.py)
fx = json.load(open("results/v1/fixes.json", encoding="utf-8"))
th = json.load(open("results/v1/thinking.json", encoding="utf-8"))
E2, Q8, QL = "google/gemma-4-E2B-it", "Qwen/Qwen3-8B", "enstazao/Qalb-1.0-8B-Instruct"
fa = lambda m, k: round(fx[m][k]["acc"], 1)
check("E2B plain (30.2)", 30.2, fa(E2, "all|plain")); check("E2B table (53.4)", 53.4, fa(E2, "all|table"))
check("Qwen3-8B plain (25.5)", 25.5, fa(Q8, "all|plain")); check("Qwen3-8B table (48.2)", 48.2, fa(Q8, "all|table"))
check("Qwen3-8B Roman plain (9.8)", 9.8, fa(Q8, "rom|plain")); check("Qwen3-8B Roman table (44.0)", 44.0, fa(Q8, "rom|table"))
check("Qalb plain (12.1)", 12.1, fa(QL, "all|plain")); check("Qalb table (18.2)", 18.2, fa(QL, "all|table"))
check("Qalb gain (6 points)", 6, round(fx[QL]["all|table"]["acc"] - fx[QL]["all|plain"]["acc"]), 0.5)
check("T2 table min (75)", 75, round(min(fx[m]["T2|table"]["acc"] for m in (E2, Q8))), 0.5); check("T2 table max (78)", 78, round(max(fx[m]["T2|table"]["acc"] for m in (E2, Q8))), 0.5)
check("D1 table min (54)", 54, round(min(fx[m]["D1|table"]["acc"] for m in (E2, Q8))), 0.5); check("D1 table max (76)", 76, round(max(fx[m]["D1|table"]["acc"] for m in (E2, Q8))), 0.5)
check("A1 table < 30 for all three (1 = true)", 1, int(max(fx[m]["A1|table"]["acc"] for m in (E2, Q8, QL)) < 30), 0.5)
check("Qwen3-8B A1 plain (4.3)", 4.3, fa(Q8, "A1|plain")); check("Qwen3-8B A1 table (24.0)", 24.0, fa(Q8, "A1|table"))
check("E2B A1 plain (8.7)", 8.7, fa(E2, "A1|plain")); check("E2B A1 table (28.3)", 28.3, fa(E2, "A1|table"))
check("normaliser min (94)", 94, round(min(fx[m]["all|itn"]["acc"] for m in (E2, Q8, QL))), 0.5); check("normaliser max (100)", 100, round(max(fx[m]["all|itn"]["acc"] for m in (E2, Q8, QL))), 0.5)
check("Qwen3-8B normaliser errors (54)", 54, fx[Q8]["all|itn"]["n"] - fx[Q8]["all|itn"]["k"], 0.5)
check("Qwen3-8B normaliser errors all Roman (1 = true)", 1, int(fx[Q8]["ur|itn"]["k"] == fx[Q8]["ur|itn"]["n"] and fx[Q8]["hi|itn"]["k"] == fx[Q8]["hi|itn"]["n"]), 0.5)
t8 = th[Q8]
check("thinking n (1200)", 1200, t8["all"]["n"], 0.5); check("thinking truncated (0)", 0, t8["all"]["truncated"], 0.5)
check("thinking median chars (919)", 919, t8["median_think_chars"], 0.5)
check("thinking off (25.5)", 25.5, round(t8["all"]["off"], 1)); check("thinking on (29.5)", 29.5, round(t8["all"]["on"], 1))
check("thinking gain (4 points)", 4, round(t8["all"]["on"] - t8["all"]["off"]), 0.5)
check("thinking fixed (89)", 89, t8["flips_fixed"], 0.5); check("thinking broken (41)", 41, t8["flips_broken"], 0.5)
for c, a, b in (("D1", 36.0, 47.7), ("A4", 22.7, 30.0), ("A1", 4.3, 3.7), ("T2", 39.0, 36.7)):
    check(f"thinking {c} off ({a})", a, round(t8[c]["off"], 1)); check(f"thinking {c} on ({b})", b, round(t8[c]["on"], 1))
t4 = th["Qwen/Qwen3-4B"]
check("thinking 4B n (1200)", 1200, t4["all"]["n"], 0.5)
check("thinking truncated 4B+8B (8)", 8, t4["all"]["truncated"] + t8["all"]["truncated"], 0.5)
check("thinking 4B median chars (773)", 773, t4["median_think_chars"], 0.5)
check("thinking 4B off (10.5)", 10.5, round(t4["all"]["off"], 1)); check("thinking 4B on (18.3)", 18.3, round(t4["all"]["on"], 1))
check("thinking gains 4-8 points: min (4)", 4, round(min(t["all"]["on"] - t["all"]["off"] for t in (t4, t8))), 0.5)
check("thinking gains 4-8 points: max (8)", 8, round(max(t["all"]["on"] - t["all"]["off"] for t in (t4, t8))), 0.5)
check("4B thinking below 8B without (1 = true)", 1, int(t4["all"]["on"] < t8["all"]["off"]), 0.5)
for c, a, b in (("D1", 26.0, 40.7), ("T2", 6.0, 20.0), ("A1", 0.3, 0.3)):
    check(f"thinking 4B {c} off ({a})", a, round(t4[c]["off"], 1)); check(f"thinking 4B {c} on ({b})", b, round(t4[c]["on"], 1))
q14, q8s, e2s = S["Qwen/Qwen3-14B"], S["Qwen/Qwen3-8B"], S["google/gemma-4-E2B-it"]
check("Qwen3-14B subset words (30.2)", 30.2, round(q14["words"], 1)); check("Qwen3-14B subset Roman (10.5)", 10.5, round(q14["by_script"]["rom"], 1))
check("Qwen3-14B minus Qwen3-8B on the subset (4.7)", 4.7, round(q14["words"] - q8s["words"], 1))
check("Gemma 4 E2B subset words (30.3)", 30.3, round(e2s["words"], 1))
check("Qwen3-14B subset items (3900)", 3900, q14["n"], 0.5)
ql = json.load(open("results/v1/qlora.json", encoding="utf-8"))   # tools/analyze_qlora.py
qb, qa = ql["Qwen3-8B"], ql["+ adapter (ur+hi)"]
qv = lambda d, k: round(d[k]["acc"], 1)
check("QLoRA base words (25.5)", 25.5, qv(qb, "words")); check("QLoRA adapter words (74.0)", 74.0, qv(qa, "words"))
check("QLoRA Urdu (89.8)", 89.8, qv(qa, "words ur")); check("QLoRA Devanagari (92.2)", 92.2, qv(qa, "words hi"))
check("QLoRA Roman base (9.8)", 9.8, qv(qb, "words rom")); check("QLoRA Roman adapter (40.0)", 40.0, qv(qa, "words rom"))
check("QLoRA above Gemma 4 12B subset (61.4)", 61.4, round(S["google/gemma-4-12B-it"]["words"], 1))
check("QLoRA A4/T2/D1 trained scripts min (98)", 98, round(min(qa[f"cat {c} {sc}"]["acc"] for c in ("A4", "T2", "D1") for sc in ("ur", "hi"))), 0.5)
check("QLoRA A4/T2/D1 trained scripts max (100)", 100, round(max(qa[f"cat {c} {sc}"]["acc"] for c in ("A4", "T2", "D1") for sc in ("ur", "hi"))), 0.5)
check("QLoRA digits base (92.8)", 92.8, qv(qb, "digits")); check("QLoRA digits adapter (96.5)", 96.5, qv(qa, "digits"))
check("QLoRA D0 Roman base (100)", 100, round(qb["cat D0 rom"]["acc"]), 0.5); check("QLoRA D0 Roman adapter (91)", 91, round(qa["cat D0 rom"]["acc"]), 0.5)
check("QLoRA A1 seen (52.4)", 52.4, qv(qa, "A1 seen")); check("QLoRA A1 held (26.7)", 26.7, qv(qa, "A1 held"))
check("QLoRA A1 seen trained scripts min (66)", 66, round(qa["A1 seen ur"]["acc"]), 0.5); check("QLoRA A1 seen trained scripts max (74)", 74, round(qa["A1 seen hi"]["acc"]), 0.5)
check("QLoRA A1 base min (1)", 1, round(qb["A1 held"]["acc"]), 0.5); check("QLoRA A1 base max (4)", 4, round(qb["A1 seen"]["acc"]), 0.5)
check("QLoRA n seen/held (660/90)", 750, qa["A1 seen"]["n"] + qa["A1 held"]["n"], 0.5); check("QLoRA held n (90)", 90, qa["A1 held"]["n"], 0.5)
qs = json.load(open("data/v1/qlora/stats.json", encoding="utf-8"))
check("QLoRA training items (2855)", 2855, qs["train"], 0.5)
check("QLoRA held-out numerals", 1, int(qs["held_out_numerals"] == [31, 38, 45, 52, 59, 66, 73, 87, 94]), 0.5)
q3 = ql["+ adapter (all three)"]
check("QLoRA-all words (94.3)", 94.3, qv(q3, "words")); check("QLoRA-all Roman (91.8)", 91.8, qv(q3, "words rom"))
check("QLoRA-all Urdu (95.0)", 95.0, qv(q3, "words ur")); check("QLoRA-all Devanagari (96.2)", 96.2, qv(q3, "words hi"))
check("QLoRA-all D0 Roman (100)", 100, round(q3["cat D0 rom"]["acc"]), 0.5); check("QLoRA-all digits (100)", 100, round(q3["digits"]["acc"]), 0.5)
check("QLoRA-all A1 seen (83.6)", 83.6, qv(q3, "A1 seen")); check("QLoRA-all A1 held (51.1)", 51.1, qv(q3, "A1 held"))
qm = ql["+ adapter (all three, same size)"]   # size-matched control (stl-qlora-allm)
check("QLoRA-same-size Roman (81.0)", 81.0, qv(qm, "words rom")); check("QLoRA-same-size Urdu (86.5)", 86.5, qv(qm, "words ur"))
check("QLoRA-same-size Devanagari (88.5)", 88.5, qv(qm, "words hi")); check("QLoRA-same-size D0 Roman (100)", 100, round(qm["cat D0 rom"]["acc"]), 0.5)
check("QLoRA-same-size A1 seen (53.2)", 53.2, qv(qm, "A1 seen")); check("QLoRA-same-size A1 held (24.4)", 24.4, qv(qm, "A1 held"))
qsm = json.load(open("data/v1/qlora/stats_allm.json", encoding="utf-8"))
check("QLoRA-same-size items (2855)", 2855, qsm["train"], 0.5); check("QLoRA-same-size Urdu items (917)", 917, qsm["train ur"], 0.5)
check("QLoRA-same-size Devanagari items (919)", 919, qsm["train hi"], 0.5); check("QLoRA-same-size Roman items (1019)", 1019, qsm["train rom"], 0.5)
st = lambda d: int(open(f"results/raw/qlora/{d}/run_log.txt").read().split()[1])   # "train <steps> steps <s>s"
check("QLoRA-same-size steps = ur+hi steps (179)", 179, st("stl-qlora-allm"), 0.5); check("QLoRA ur+hi steps (179)", 179, st("stl-qlora-q8"), 0.5)
urn = sum(1 for l in open("data/v1/qlora/train_urhi.jsonl", encoding="utf-8") if json.loads(l)["script"] == "ur")
check("same-size: about a third fewer Urdu items (36%)", 36, round(100 * (1 - qsm["train ur"] / urn)), 0.5)
check("Gemma 4 31B subset words (91.5)", 91.5, round(S["gemini:gemma-4-31b-it"]["words"], 1)); check("Flash-Lite subset words (91.0)", 91.0, round(S["kaggle:google/gemini-3.5-flash-lite"]["words"], 1))
qs3 = json.load(open("data/v1/qlora/stats_all.json", encoding="utf-8"))
check("QLoRA-all Roman items (1584)", 1584, qs3["train"] - qs["train"], 0.5)
check("QLoRA-all ~55% more items", 55, round(100 * (qs3["train"] / qs["train"] - 1)), 0.5)
check("QLoRA-all includes the ur+hi items (1 = true)", 1, int([json.loads(l) for l in open("data/v1/qlora/train_all.jsonl", encoding="utf-8") if json.loads(l)["script"] != "rom"] == [json.loads(l) for l in open("data/v1/qlora/train_urhi.jsonl", encoding="utf-8")]), 0.5)
qs1 = ql["+ adapter (all three, seed 1)"]   # second training seed (stl-qlora-all-s1)
check("abstract held-out range 23-56: min", 23, round(min(d["A1 held"]["acc"] for d in (qa, q3, qm, qs1, ql["+ adapter (all three, same size, 4 templates held out)"]))), 0.5); check("abstract held-out range 23-56: max", 56, round(max(d["A1 held"]["acc"] for d in (qa, q3, qm, qs1, ql["+ adapter (all three, same size, 4 templates held out)"]))), 0.5)
check("QLoRA-all seed 1 words (94.4)", 94.4, qv(qs1, "words")); check("QLoRA-all seed 1 Roman (91.8)", 91.8, qv(qs1, "words rom"))
check("QLoRA-all seed 1 held-out numerals (55.6)", 55.6, qv(qs1, "A1 held"))
check("seed 1 held-out: four more of 90 items", 4, qs1["A1 held"]["k"] - q3["A1 held"]["k"], 0.5); check("held-out n (90)", 90, qs1["A1 held"]["n"], 0.5)
check("QLoRA-all seed 1 steps = seed 0 steps (278)", 278, st("stl-qlora-all-s1"), 0.5); check("QLoRA-all steps (278)", 278, st("stl-qlora-all"), 0.5)
fsj = json.load(open("results/v1/fewshot.json", encoding="utf-8"))   # tools/analyze_fewshot.py
fsv = fsj["+ 5 examples in prompt"]
check("few-shot answered (1200)", 1200, fsv["answered"], 0.5)
check("few-shot words (39.4)", 39.4, round(fsv["words"]["acc"], 1)); check("few-shot Roman (22.8)", 22.8, round(fsv["words rom"]["acc"], 1))
check("few-shot A1 (11.7)", 11.7, round(fsv["cat A1"]["acc"], 1)); check("few-shot table words (48.2)", 48.2, round(fsj["+ table in prompt"]["words"]["acc"], 1))
check("few-shot base words (25.5)", 25.5, round(fsj["Qwen3-8B"]["words"]["acc"], 1))
check("few-shot k (5)", 5, json.load(open("data/v1/fewshot/stats_fewshot.json"))["k"], 0.5)
fsit = {json.loads(l)["id"].split("#")[0]: json.loads(l) for l in open("data/v1/fewshot/items_fewshot.jsonl", encoding="utf-8")}
fsout = {json.loads(l)["id"].split("#")[0]: json.loads(l)["out"] for l in open("results/raw/fewshot/stl-fewshot-q8/out_Qwen__Qwen3-8B.jsonl", encoding="utf-8")}
fssc = [_so({**fsit[i], "id": i}, o) for i, o in fsout.items()]
check("few-shot valid JSON (100%)", 100, round(100 * sum(x["valid_json"] for x in fssc) / len(fssc), 1), 0.05)
check("few-shot right tool (99.9%)", 99.9, round(100 * sum(x["tool_ok"] for x in fssc) / len(fssc), 1))
g0, g1 = ql["Gemma 4 E2B"], ql["Gemma 4 E2B + adapter (all three)"]   # stl-qlora-g4e2b-full (278 steps) vs Gemma's own full v1 run
check("Gemma E2B base words (30.3)", 30.3, qv(g0, "words")); check("Gemma E2B adapter words (87.7)", 87.7, qv(g1, "words"))
check("Gemma E2B Roman base (13.0)", 13.0, qv(g0, "words rom")); check("Gemma E2B Roman adapter (77.2)", 77.2, qv(g1, "words rom"))
check("Gemma E2B held-out base (4.4)", 4.4, qv(g0, "A1 held")); check("Gemma E2B held-out adapter (44.4)", 44.4, qv(g1, "A1 held"))
check("Gemma E2B conclusion (88)", 88, round(g1["words"]["acc"]), 0.5)
_gl = open("results/raw/qlora/stl-qlora-g4e2b-full/stl-qlora-g4e2b-full.log", encoding="utf-8").read()
check("Gemma full run: all steps done (278)", 278, st("stl-qlora-g4e2b-full"), 0.5); check("Gemma planned steps (278)", 278, int(re.search(r"(\d+) optimizer steps", _gl).group(1)), 0.5)
check("Gemma full run: no train-budget stop (0)", 0, _gl.count("train budget hit"), 0.5)
qt = ql["+ adapter (all three, same size, 4 templates held out)"]   # stl-qlora-tplm
check("tplm held-template items (339)", 339, qt["words tpl held"]["n"], 0.5)
check("tplm on held-out templates (83.8)", 83.8, qv(qt, "words tpl held")); check("same-size on those templates (83.2)", 83.2, qv(qm, "words tpl held"))
check("tplm on the other templates (87.3)", 87.3, qv(qt, "words tpl seen"))
qst = json.load(open("data/v1/qlora/stats_tplm.json", encoding="utf-8"))
check("tplm items (2855)", 2855, qst["train"], 0.5); check("tplm steps (179)", 179, st("stl-qlora-tplm"), 0.5)
check("tplm held-out templates named in the data stats (4)", 4, sum(t in qst["source"] for t in ("send4", "tix2", "rem2", "cal2")), 0.5)
import gzip as _gz
_sub = set(open("data/v1/frontier_subset_ids.txt").read().split())
_tpls = {json.loads(l)["meta"]["template"] for l in _gz.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8") if json.loads(l)["id"] in _sub and json.loads(l)["id"][:2] in ("A1", "A4", "T2", "D1")}
check("sentence templates of the word items (14)", 14, len(_tpls), 0.5)
check("one held-out template per tool (4 tools)", 4, len({t.rstrip("0123456789") for t in ("send4", "tix2", "rem2", "cal2")}), 0.5)
# reviewer-facing additions (29 Nov): "Is the task solved?", abstract, "What the adapter result shows"
check("best hosted no-thinking words wrong: Gemma 4 31B (8.5)", 8.5, round(100 - g31["words"], 1)); check("... Flash-Lite (9.0)", 9.0, round(100 - fl["words"], 1))
check("... Roman wrong, Gemma 4 31B (14.9)", 14.9, round(100 - g31["by_script"]["rom"], 1)); check("... Roman wrong, Flash-Lite (17.2)", 17.2, round(100 - fl["by_script"]["rom"], 1))
check("about one in eleven (9.1% vs 8.5-9.0)", 1, int(8.4 <= 100 / 11 <= 9.2 and abs(100 / 11 - (100 - fl["words"])) < 0.6), 0.5)
check("Gemma 4 31B and Flash-Lite are the best cheaper no-thinking hosted models (1 = true)", 1, int(sorted([g31["words"], fl["words"], go["words"]])[-2:] == sorted([g31["words"], fl["words"]])), 0.5)
check("held-out Qwen range min, five adapters (23.3)", 23.3, round(min(d["A1 held"]["acc"] for d in (qa, q3, qm, qs1, qt)), 1)); check("held-out Qwen range max (55.6)", 55.6, round(max(d["A1 held"]["acc"] for d in (qa, q3, qm, qs1, qt)), 1))
check("words-digits gap range on the full benchmark min (37)", 37, round(min(v["digits"] - v["words"] for v in C.values())), 0.5); check("... max (89)", 89, round(max(v["digits"] - v["words"] for v in C.values())), 0.5)
# round-0 reviewer fixes (1 Dec): judge vs evaluated Flash-Lite, all ten word categories, A0 format, Roman spelling,
# validity, 12-hour slips, templates, clustered CIs, McNemar, diagnostic denominators, month-crossing dates
import runpy as _rp
with contextlib.redirect_stdout(io.StringIO()):
    _rp.run_path("tools/analyze_extra.py"); _rp.run_path("tools/judge_vs_eval.py")
X = json.load(open("results/v1/extra.json", encoding="utf-8")); JV = json.load(open("results/v1/judge_vs_eval.json", encoding="utf-8"))
check("judge vs eval: shared word items (162)", 162, JV["shared_word_items"]["n"], 0.5)
check("... judge right (160)", 160, JV["shared_word_items"]["judge_ok"], 0.5); check("... evaluated right (146)", 146, JV["shared_word_items"]["eval_ok"], 0.5)
check("judge median output tokens (562)", 562, JV["tokens"]["judge_median_out_tokens"], 0.5)
check("all ten word categories, mean over open models (28.2)", 28.2, round(X["all_word_mean"]["words10"], 1))
check("four core categories, mean over open models (21.2)", 21.2, round(X["all_word_mean"]["words4"], 1))
_w10 = {m: X["all_word"][m]["words10"] for m in X["models"]}
check("ten-category order of Qwen3-8B / Qwen3.5-9B / E2B differs from the four-category order (1 = true)", 1,
      int(sorted(["Qwen/Qwen3-8B", "Qwen/Qwen3.5-9B", "google/gemma-4-E2B-it"], key=_w10.get) != sorted(["Qwen/Qwen3-8B", "Qwen/Qwen3.5-9B", "google/gemma-4-E2B-it"], key=lambda m: X["all_word"][m]["words4"])), 0.5)
_mc = {(d["lower"], d["higher"]): d["p"] for d in X["mcnemar"]}
check("McNemar Qwen3.5-9B vs Qwen3-8B, p (0.002)", 0.002, round(_mc[("Qwen/Qwen3.5-9B", "Qwen/Qwen3-8B")], 3), 0.0006)
check("A0 grouped, mean over models (68.0)", 68.0, round(X["a0_format_mean"]["grouped"], 1)); check("A0 plain (99.5)", 99.5, round(X["a0_format_mean"]["plain"], 1))
_gaps = [v["canonical"] - v["variant"] for v in X["roman_by_length"].values()]
check("Roman main-vs-variant gap within length, min (0.9)", 0.9, round(min(_gaps), 1)); check("... max (7.6)", 7.6, round(max(_gaps), 1))
check("Roman raw main spellings (27.6)", 27.6, round(X["roman_spelling_mean"]["canonical"], 1)); check("Roman raw variant (14.5)", 14.5, round(X["roman_spelling_mean"]["variant"], 1))
check("most replies without a tool call (174, Llama-3.1)", 174, max(v["no_json"] for v in X["validity"].values()), 0.5)
check("most right-value-wrong-tool replies (10)", 10, max(v["value_ok_tool_wrong"] for v in X["validity"].values()), 0.5)
check("most 12-hour slips per model (58)", 58, max(v["off12"] for v in X["twelve_hour"].values()), 0.5)
check("largest lenient-time change (2.6)", 2.6, round(max(v["lenient"] - v["right"] for v in X["twelve_hour"].values()), 1))
check("template spread within a tool, max (7.0)", 7.0, round(max(b - a for a, b in X["template_spread"].values()), 1))
_ratio = sum((c["cluster"][1] - c["cluster"][0]) / (c["wilson"][1] - c["wilson"][0]) for c in X["ci"].values()) / len(X["ci"])
check("clustered CI about a third wider (1 = ratio in 1.25-1.40)", 1, int(1.25 <= _ratio <= 1.40), 0.5)
_items = [json.loads(l) for l in _gz.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")]
_d1 = [x for x in _items if x["category"].startswith("D1")]
check("D1 items moving to another month (33)", 33, sum(x["gold"]["arguments"]["date"][:7] != x["ref_date"][:7] for x in _d1), 0.5)
check("... to another year (0)", 0, sum(x["gold"]["arguments"]["date"][:4] != x["ref_date"][:4] for x in _d1), 0.5)
check("first and last 'today' (2026-01-01 .. 2027-12-01; 1 = true)", 1, int(min(x["ref_date"] for x in _items) == "2026-01-01" and max(x["ref_date"] for x in _items) == "2027-12-01"), 0.5)
_kt = {json.loads(l)["id"]: json.loads(l) for l in open("data/killtest.jsonl", encoding="utf-8")}
_g12 = {}
for _f in ("results/raw/v2/out_google__gemma-4-12B-it.jsonl", "results/raw/v4/out_google__gemma-4-12B-it.jsonl"):
    for l in open(_f, encoding="utf-8"):
        _g12[json.loads(l)["id"]] = 1
_g12w = [i for i in _g12 if i in _kt and _kt[i]["category"] in ("A1_irregular", "A4_frac_scale", "T2_frac_clock", "D1_deixis_tense")]
check("diagnostic Gemma 12B word prompts (594)", 594, len(_g12w), 0.5); check("... Roman (194)", 194, sum(_kt[i]["script"] == "rom" for i in _g12w), 0.5)
import datetime as _dt
_q8 = {json.loads(l)["id"]: json.loads(l)["out"] for l in open("results/raw/v1/out_Qwen__Qwen3-8B.jsonl", encoding="utf-8")}
_e4 = {json.loads(l)["id"]: json.loads(l)["out"] for l in open("results/raw/v2/out_google__gemma-4-E4B-it.jsonl", encoding="utf-8")}
def _tom(o):
    ids = [i for i in o if i in _kt and _kt[i]["category"].startswith("D1") and _kt[i]["meta"].get("tense") == "past" and _kt[i]["meta"].get("day") == "kal"]
    n = 0
    for i in ids:
        try:
            n += (_dt.date.fromisoformat(str(_so(_kt[i], o[i])["pred"])[:10]) - _dt.date.fromisoformat(_kt[i]["ref_date"])).days == 1
        except Exception:
            pass
    return len(ids), n
_n, _t = _tom(_q8); check("diagnostic past-tense kal items (39)", 39, _n, 0.5); check("... Qwen3-8B answers tomorrow (26)", 26, _t, 0.5)
check("... Gemma 4 E4B answers tomorrow (23)", 23, _tom(_e4)[1], 0.5)
with contextlib.redirect_stdout(io.StringIO()):
    _rp.run_path("tools/analyze_heldout.py")
HO = json.load(open("results/v1/heldout.json", encoding="utf-8"))
_three = ("+ all three", "+ all three, seed 1", "+ all three (Gemma)")
_ad = [k for k in HO["acc"] if k not in ("Qwen3-8B", "Gemma 4 E2B")]
check("73 and 45 with the three-script adapters, min (75)", 75, round(min(HO["acc"][k][str(n)] if str(n) in HO["acc"][k] else HO["acc"][k][n] for k in _three for n in (73, 45))), 0.5)
check("87 for every adapter, max (13)", 13, round(max(HO["acc"][k].get("87", HO["acc"][k].get(87, 0)) for k in _ad)), 0.5)
check("items per held-out numeral, min (3)", 3, min(HO["n"].values()), 0.5); check("... max (18)", 18, max(HO["n"].values()), 0.5)
FE = json.load(open("results/v1/fertility.json", encoding="utf-8"))   # tools/analyze_fertility.py (needs tokenizers; not rerun here)
check("Qwen3 tokens per Devanagari word (4.67)", 4.67, round(FE["Qwen3"]["hi"], 2), 0.006); check("Qwen3 Roman (2.06)", 2.06, round(FE["Qwen3"]["rom"], 2), 0.006)
check("Llama-3.1 Devanagari (2.71)", 2.71, round(FE["Llama-3.1 (Alif, Qalb)"]["hi"], 2), 0.006); check("Llama-3.1 Roman (2.03)", 2.03, round(FE["Llama-3.1 (Alif, Qalb)"]["rom"], 2), 0.006)
check("Gemma 4 range min (1.54)", 1.54, round(min(FE["Gemma 4"].values()), 2), 0.006); check("Gemma 4 range max (1.85)", 1.85, round(max(FE["Gemma 4"].values()), 2), 0.006)
AT = json.load(open("results/v1/attest_roman.json", encoding="utf-8"))   # tools/attest_roman.py (needs the Aksharantar urd.zip)
check("lexicon entries (120)", 120, AT["entries"], 0.5); check("... in Aksharantar (102)", 102, AT["entries_in_aksharantar"], 0.5)
check("Roman forms of covered entries (271)", 271, AT["forms_in_covered"], 0.5); check("... attested (93)", 93, AT["forms_attested"], 0.5)
check("ek and paanch missing from Aksharantar (1 = true)", 1, int(all(not r["main_attested"] for r in AT["rows"] if r["key"] in (1, 5))), 0.5)
with contextlib.redirect_stdout(io.StringIO()):
    _rp.run_path("tools/analyze_nothink.py")
NT = json.load(open("results/v1/nothink.json", encoding="utf-8"))
check("Gemini 3.6 Flash no thinking, words (98.8)", 98.8, round(NT["off"]["words"], 1)); check("... Roman (97.8)", 97.8, round(NT["off"]["by_script"]["rom"], 1))
check("... median output tokens (32)", 32, NT["off"]["median_out_tokens"], 0.5); check("... items (3900)", 3900, NT["off"]["n"], 0.5)
check("thinking adds about one point (1.1)", 1.1, round(NT["on"]["words"] - NT["off"]["words"], 1), 0.35)
check("subset table has the no-thinking row (1 = true)", 1, int("kaggle:google/gemini-3.6-flash (no thinking)" in S), 0.5)
_d1 = X["d1_tense"]
check("past-tense items answered with a future date, max over models (62)", 62, round(max(v["past"].get("future", 0) for v in _d1.values())), 0.5)
check("future-tense items answered with a past date <= 4% for ten models (10)", 10, sum(v["future"].get("past", 0) <= 4.05 for v in _d1.values()), 0.5)
_ql, _al = "enstazao/Qalb-1.0-8B-Instruct", "large-traversaal/Alif-1.0-8B-Instruct"
check("Urdu models, grouped A0 min (35.6)", 35.6, round(min(X["a0_format"][m]["grouped"] for m in (_ql, _al)), 1)); check("... max (36.4)", 36.4, round(max(X["a0_format"][m]["grouped"] for m in (_ql, _al)), 1))
check("Urdu models, plain A0 min (96.3)", 96.3, round(min(X["a0_format"][m]["plain"] for m in (_ql, _al)), 1)); check("... max (100)", 100, round(max(X["a0_format"][m]["plain"] for m in (_ql, _al)), 1))
check("Gemini 3.6 Flash remaining errors without thinking (1.2)", 1.2, round(100 - NT["off"]["words"], 1)); check("... with thinking (0.1)", 0.1, round(100 - NT["on"]["words"], 1))
with contextlib.redirect_stdout(io.StringIO()):
    _rp.run_path("tools/analyze_itn.py")
IT = json.load(open("results/v1/itn.json", encoding="utf-8"))
check("NeMo Hindi ITN on A1/A4/T2 (97.7)", 97.7, round(IT["core"]["nemo"], 1)); check("our normaliser on A1/A4/T2 Devanagari (100)", 100, round(IT["core"]["own"], 1))
check("NeMo A6 (0)", 0, round(IT["by_cat"]["A6_mixed"]["nemo"], 1)); check("NeMo T3 (50.0)", 50.0, round(IT["by_cat"]["T3_minutes"]["nemo"], 1))
check("NeMo digit controls (100)", 100, round(IT["digits"]["nemo"], 1)); check("NeMo items (2750)", 2750, IT["n_nemo"], 0.5)
check("NeMo rewrites the verb do as 2 (95.8)", 95.8, round(IT["verb_do"]["pct"], 1))
FLC = NT["flashlite_core"]
check("Flash-Lite core items (1200)", 1200, FLC["on"]["n"], 0.5)
check("Flash-Lite core, off (91.0)", 91.0, round(FLC["off"]["words"], 1)); check("... on (98.1)", 98.1, round(FLC["on"]["words"], 1))
check("Flash-Lite A1 off (87.3)", 87.3, round(FLC["off"]["by_cat"]["A1"], 1)); check("... on (95.0)", 95.0, round(FLC["on"]["by_cat"]["A1"], 1))
check("Flash-Lite Roman off (82.8)", 82.8, round(FLC["off"]["by_script"]["rom"], 1)); check("... on (98.2)", 98.2, round(FLC["on"]["by_script"]["rom"], 1))
# Llama-3.1-8B-Instruct and Nemotron-Mini-Hindi-4B (added 1 Dec, reviewer W7)
_ll, _nh = C["unsloth/Llama-3.1-8B-Instruct"], C["nvidia/Nemotron-4-Mini-Hindi-4B-Instruct"]
check("Llama-3.1-8B-Instruct words (21.3)", 21.3, round(_ll["words"], 1)); check("... Urdu script (16.7)", 16.7, round(_ll["by_script"]["ur"], 1))
_ratio_ur = max(C[m]["words"] for m in ("enstazao/Qalb-1.0-8B-Instruct", "large-traversaal/Alif-1.0-8B-Instruct")) / _ll["words"]
check("Urdu adaptation roughly halved words (1 = ratio 0.45-0.6)", 1, int(0.45 <= _ratio_ur <= 0.6), 0.5)
check("Nemotron Devanagari (43.2)", 43.2, round(_nh["by_script"]["hi"], 1)); check("Nemotron Urdu script (8.3)", 8.3, round(_nh["by_script"]["ur"], 1))
_r4 = [_nh["by_script"]["hi"] / C[m]["by_script"]["hi"] for m in ("Qwen/Qwen3-4B", "Qwen/Qwen3.5-4B")]
check("three to four times the general 4B models (1 = all ratios in 3-4)", 1, int(all(3 <= x <= 4 for x in _r4)), 0.5)
check("Devanagari easiest for all thirteen (13)", 13, sum(max(v["by_script"], key=v["by_script"].get) == "hi" for v in C.values()), 0.5)
_t0 = {sc: sum(C[m]["cells"][f"T0_digits|{sc}"] for m in C) / len(C) for sc in ("ur", "rom", "hi")}
check("Roman T0 (86.6)", 86.6, round(_t0["rom"], 1)); check("T0 other scripts min (94.3)", 94.3, round(min(_t0["ur"], _t0["hi"]), 1)); check("... max (97.0)", 97.0, round(max(_t0["ur"], _t0["hi"]), 1))
_runs = {m: o for m, o in an.load(sorted(x for x in __import__("glob").glob("results/raw/v1full/*/out_*.jsonl") if "__recheck" not in x)).items() if len(o) == len(an.ITEMS)}
_rt0 = _h12 = 0
for _m, _o in _runs.items():
    for _i, _it in an.ITEMS.items():
        if _it["category"] == "T0_digits" and _it["script"] == "rom":
            _sc = _so(_it, _o[_i])
            if not _sc["value_ok"]:
                _rt0 += 1
                try:
                    _gh, _gm = map(int, _it["gold"]["arguments"]["time"].split(":")); _ph, _pm = map(int, str(_sc["pred"]).split(":")[:2])
                    _h12 += (_ph - _gh) % 24 == 12 and _pm == _gm
                except Exception:
                    pass
check("Roman T0 errors across open models (436)", 436, _rt0, 0.5); check("... exactly 12 h off (334)", 334, _h12, 0.5)
with contextlib.redirect_stdout(io.StringIO()):
    _rp.run_path("tools/analyze_overlap.py")
OV = json.load(open("results/v1/overlap.json", encoding="utf-8"))["all three"]
check("overlap table: A4 unseen (99.3)", 99.3, round(OV["A4"]["unseen"]["acc"], 1)); check("overlap table: T2 unseen (100)", 100, round(OV["T2"]["unseen"]["acc"], 1))
# round 3: paired intervals and the overlap split on the same 1,200 core items (tools/analyze_diffs.py)
with contextlib.redirect_stdout(io.StringIO()):
    _rp.run_path("tools/analyze_diffs.py")
DF = json.load(open("results/v1/diffs.json", encoding="utf-8"))
_oc = DF["overlap_core"]
check("core items, phrase unseen (88.4)", 88.4, round(_oc["all"]["unseen"]["acc"], 1)); check("... seen (96.7)", 96.7, round(_oc["all"]["seen"]["acc"], 1))
check("... unseen n (345)", 345, _oc["all"]["unseen"]["n"], 0.5); check("... seen n (855)", 855, _oc["all"]["seen"]["n"], 0.5)
check("core A1 unseen (61.4)", 61.4, round(_oc["A1"]["unseen"]["acc"], 1)); check("core A1 seen (87.4)", 87.4, round(_oc["A1"]["seen"]["acc"], 1))
check("core A4 seen (100)", 100, round(_oc["A4"]["seen"]["acc"], 1)); check("core A4 unseen (99.3)", 99.3, round(_oc["A4"]["unseen"]["acc"], 1))
check("core T2 seen (100)", 100, round(_oc["T2"]["seen"]["acc"], 1)); check("core T2 unseen (100)", 100, round(_oc["T2"]["unseen"]["acc"], 1))
check("every D1 phrase occurs in training (unseen n = 0)", 0, _oc["D1"]["unseen"]["n"], 0.5)
_d = lambda k: DF[k]
_e2 = _d("Full benchmark Words: Gemma 4 E2B vs Qwen3-8B")
check("E2B - Qwen3-8B, Words (+4.5)", 4.5, round(_e2["diff"], 1)); check("... interval lo (3.1)", 3.1, round(_e2["lo"], 1)); check("... hi (6.1)", 6.1, round(_e2["hi"], 1))
check("E2B ahead of Qwen3-8B on all ten too (lo > 0: 1)", 1, int(_d("Full benchmark all ten: Gemma 4 E2B vs Qwen3-8B")["lo"] > 0), 0.5)
_q9 = _d("Full benchmark Words: Qwen3.5-9B vs Qwen3-8B"); _q10 = _d("Full benchmark all ten: Qwen3.5-9B vs Qwen3-8B")
check("Qwen3.5-9B - Qwen3-8B, Words (-2.5)", -2.5, round(_q9["diff"], 1)); check("... lo (-4.2)", -4.2, round(_q9["lo"], 1)); check("... hi (-0.7)", -0.7, round(_q9["hi"], 1))
check("... all ten (+3.2)", 3.2, round(_q10["diff"], 1)); check("... lo (2.1)", 2.1, round(_q10["lo"], 1)); check("... hi (4.2)", 4.2, round(_q10["hi"], 1))
_tp = _d("Qwen3-8B adapter: templates held out vs trained (items with those templates)")
check("held-out templates: adapter that trained on them (83.2)", 83.2, round(_tp["a"], 1)); check("... held out (83.8)", 83.8, round(_tp["b"], 1))
check("... n (339)", 339, _tp["n"], 0.5); check("... diff (+0.6)", 0.6, round(_tp["diff"], 1))
check("... interval lo (-3.2)", -3.2, round(_tp["lo"], 1)); check("... interval hi (4.4)", 4.4, round(_tp["hi"], 1))
check("'costs at most about 3 points' (-lo <= 3.3: 1)", 1, int(-_tp["lo"] <= 3.3), 0.5)
check("all three vs same size, Urdu (+8.5)", 8.5, round(_d("Qwen3-8B adapter: all three vs same size, Urdu")["diff"], 1))
check("all three vs same size, Devanagari (+7.8)", 7.8, round(_d("Qwen3-8B adapter: all three vs same size, Devanagari")["diff"], 1))
check("both intervals exclude zero (1)", 1, int(min(_d(f"Qwen3-8B adapter: all three vs same size, {x}")["lo"] for x in ("Urdu", "Devanagari")) > 0), 0.5)
_t8 = _d("Qwen3-8B: thinking on vs off (T2)")
# round 4 (2 Dec)
check("abstract: adapter where the number phrase is new (88)", 88, round(_oc["all"]["unseen"]["acc"]), 0.5)
_fx = {k: v for k, v in DF.items() if "+table vs plain (A4)" in k}
check("table: fraction x scale with the table, min over 3 models (13)", 13, round(min(v["b"] for v in _fx.values())), 0.5)
check("... max (40)", 40, round(max(v["b"] for v in _fx.values())), 0.5)
check("Roman T1, mean over open models (48.8)", 48.8, round(sum(C[m]["cells"]["T1_plain_clock|rom"] for m in C) / len(C), 1))
check("Qwen3-8B fixes plain (25.5) vs full benchmark (25.6): plain", 25.5, round(DF["Qwen3-8B: +table vs plain (4 core)"]["a"], 1))
check("Gemma 4 E2B fixes plain (30.2)", 30.2, round(DF["Gemma 4 E2B: +table vs plain (4 core)"]["a"], 1))
check("thinking at 8B, T2 off (39.0)", 39.0, round(_t8["a"], 1)); check("... on (36.7)", 36.7, round(_t8["b"], 1))
_QJ = json.load(open("results/v1/qlora.json", encoding="utf-8"))
_qa = [k for k in _QJ if k.startswith("+ adapter")]
check("seen numerals, Qwen adapters min (52)", 52, round(min(_QJ[k]["A1 seen"]["acc"] for k in _qa)), 0.5); check("... max (86)", 86, round(max(_QJ[k]["A1 seen"]["acc"] for k in _qa)), 0.5)
check("held-out numerals min (23)", 23, round(min(_QJ[k]["A1 held"]["acc"] for k in _qa)), 0.5); check("... max (56)", 56, round(max(_QJ[k]["A1 held"]["acc"] for k in _qa)), 0.5)
import statistics as _st
_med = lambda f: _st.median(json.loads(l).get("tout", 0) for l in open(f, encoding="utf-8"))
check("Flash-Lite (proxy default) median output tokens (34)", 34, _med("results/raw/api/out_kaggle__google__gemini-3.5-flash-lite.jsonl"), 0.5)
check("Gemini 3.6 Flash (default thinking) median (387)", 387, _med("results/raw/v1api/out_kaggle__google__gemini-3.6-flash.jsonl"), 0.5)
check("gpt-oss-120b (proxy default) median (160)", 160, _med("results/raw/api/out_kaggle__gpt-oss-120b.jsonl"), 0.5)
check("Llama-3.1 Devanagari (37.4)", 37.4, round(_ll["by_script"]["hi"], 1))
check("Urdu models Devanagari min (19.0)", 19.0, round(min(C[m]["by_script"]["hi"] for m in (_ql, _al)), 1)); check("... max (19.2)", 19.2, round(max(C[m]["by_script"]["hi"] for m in (_ql, _al)), 1))
check("Urdu models Urdu script min (10.7)", 10.7, round(min(C[m]["by_script"]["ur"] for m in (_ql, _al)), 1)); check("... max (13.5)", 13.5, round(max(C[m]["by_script"]["ur"] for m in (_ql, _al)), 1))
check("Words without D1, mean (17.4)", 17.4, round(X["words3_mean"], 1)); check("Words mean (21.2) for that sentence", 21.2, round(X["all_word_mean"]["words4"], 1))
check("full-call accuracy costs at most (3.7)", 3.7, round(X["call_gap"], 1))
# round 3 GPU (3 Dec): the short reference table (stl-r3-rows; tools/analyze_diffs.py, kaggle/saturday/items/stats.json)
_s = lambda m, c: DF[f"{m}: +short table vs +table ({c})"]
check("short table: numerals listed per request (1.2)", 1.2, round(json.load(open("kaggle/saturday/items/stats.json", encoding="utf-8"))["rows"]["numerals_listed_mean"], 1))
check("Qwen3-8B irregular numerals, full table (24.0)", 24.0, round(_s("Qwen3-8B", "A1")["a"], 1)); check("... short table (94.7)", 94.7, round(_s("Qwen3-8B", "A1")["b"], 1))
check("Qwen3-8B four categories, full table (48.2)", 48.2, round(_s("Qwen3-8B", "4 core")["a"], 1)); check("... short table (67.8)", 67.8, round(_s("Qwen3-8B", "4 core")["b"], 1))
check("Qalb full table (18.2)", 18.2, round(_s("Qalb-1.0 8B", "4 core")["a"], 1)); check("... short table (35.2)", 35.2, round(_s("Qalb-1.0 8B", "4 core")["b"], 1))
check("Gemma 4 E2B full table (53.4)", 53.4, round(_s("Gemma 4 E2B", "4 core")["a"], 1)); check("... short table (52.7)", 52.7, round(_s("Gemma 4 E2B", "4 core")["b"], 1))
check("... interval lo (-2.8)", -2.8, round(_s("Gemma 4 E2B", "4 core")["lo"], 1)); check("... interval hi (+1.3)", 1.3, round(_s("Gemma 4 E2B", "4 core")["hi"], 1))
check("Gemma 4 E2B irregular numerals, short table (28.3)", 28.3, round(_s("Gemma 4 E2B", "A1")["b"], 1)); check("... full table (28.3)", 28.3, round(_s("Gemma 4 E2B", "A1")["a"], 1))
_a4 = [v for k, v in DF.items() if k.endswith("+short table vs +table (A4)")]
check("fraction x scale with either table, min (13)", 13, round(min(min(v["a"], v["b"]) for v in _a4)), 0.5); check("... max (45)", 45, round(max(max(v["a"], v["b"]) for v in _a4)), 0.5)
_f = DF["d1_flips"]["Qwen3-8B"]
check("Qwen3-8B D1 broken by full table (56)", 56, _f["table"][1], 0.5); check("... by short table (56)", 56, _f["short"][1], 0.5)
check("Qwen3-8B D1 fixed by full table (111)", 111, _f["table"][0], 0.5); check("... by short table (120)", 120, _f["short"][0], 0.5)
# round 3 GPU (3 Dec): NeMo ITN output as the model input (stl-r3-nemo; tools/analyze_r3.py -> results/v1/r3.json)
R3 = json.load(open("results/v1/r3.json", encoding="utf-8"))
_nm = {m.split("|")[0]: v for m, v in R3["nemo"].items()}
_Q, _G, _L = "Qwen/Qwen3-8B", "google/gemma-4-E2B-it", "enstazao/Qalb-1.0-8B-Instruct"
check("NeMo input: gain min (26)", 26, round(min(v["all"]["gap"] for v in _nm.values())), 0.5); check("... max (40)", 40, round(max(v["all"]["gap"] for v in _nm.values())), 0.5)
check("NeMo input: A6 min (0)", 0, round(min(v["A6"]["new"] for v in _nm.values())), 0.5); check("... max (6)", 6, round(max(v["A6"]["new"] for v in _nm.values())), 0.5)
check("NeMo input: items (900)", 900, _nm[_Q]["all"]["n"], 0.5)
for _m, _b, _n in ((_Q, 45.0, 79.7), (_L, 27.2, 67.3), (_G, 49.4, 75.3)):
    check(f"NeMo input {_m}: words ({_b})", _b, round(_nm[_m]["all"]["base"], 1)); check(f"... NeMo ({_n})", _n, round(_nm[_m]["all"]["new"], 1))
for _m, _b, _n in ((_Q, 83.0, 0.0), (_L, 26.0, 6.0), (_G, 34.0, 1.0)):
    check(f"NeMo A6 {_m}: words ({_b})", _b, round(_nm[_m]["A6"]["base"], 1)); check(f"... NeMo ({_n})", _n, round(_nm[_m]["A6"]["new"], 1))
for _m, _b, _n in ((_Q, 48.0, 52.0), (_G, 50.0, 50.0)):
    check(f"NeMo T3 {_m}: words ({_b})", _b, round(_nm[_m]["T3"]["base"], 1)); check(f"... NeMo ({_n})", _n, round(_nm[_m]["T3"]["new"], 1))
import sys as _sys
_sys.path.insert(0, "src")
from stl.score import extract_call as _ec, _args as _ea
def _pow10(path):
    k = 0
    for l in open(path, encoding="utf-8"):
        d = json.loads(l)
        if d["id"].startswith("A6"):
            v = _ea(_ec(d["out"])).get("amount")
            try:
                k += float(v) in (1e3, 1e4, 1e5, 1e6, 1e7)
            except (TypeError, ValueError):
                pass
    return k
check("NeMo A6: Qwen3-8B sends a bare power of ten (86 of 100)", 86, _pow10("results/raw/r3/stl-r3-nemo/out_Qwen__Qwen3-8B.jsonl"), 0.5)
check("... Gemma 4 E2B (64 of 100)", 64, _pow10("results/raw/r3/stl-r3-nemo/out_google__gemma-4-E2B-it.jsonl"), 0.5)
# round 3 GPU (3 Dec): thinking off, sampled like the thinking runs (stl-r3-sample; results/v1/r3.json)
_sm = R3["sample"]
for _m, _sd, _g, _on in (("Qwen/Qwen3-4B", (10.0, 10.5, 10.6), 10.5, 18.3), ("Qwen/Qwen3-8B", (25.3, 25.5, 25.6), 25.5, 29.5)):
    for _x, _y in zip(_sd, sorted(_sm[_m]["all"]["seeds"])):
        check(f"sampled off {_m} seed ({_x})", _x, round(_y, 1))
    check(f"... greedy ({_g})", _g, round(_sm[_m]["all"]["greedy"], 1)); check(f"... thinking on ({_on})", _on, round(_sm[_m]["all"]["on"], 1))
    check(f"... all seeds within a point of greedy (1)", 1, int(max(abs(x - _sm[_m]["all"]["greedy"]) for x in _sm[_m]["all"]["seeds"]) <= 1.0), 0.5)
_dev = max(abs(x - _sm[m][c]["greedy"]) for m in _sm for c in ("A1", "A4", "T2", "D1") for x in _sm[m][c]["seeds"])
check("sampled off: largest category move from greedy (1.0)", 1.0, round(_dev, 1))
# round 3 GPU (3 Dec): one prompt format (stl-r3-oneformat; results/v1/r3.json + raw outputs for the call rate)
_of = {m.split("|")[0]: v for m, v in R3["oneformat"].items()}
_A, _LL = "large-traversaal/Alif-1.0-8B-Instruct", "unsloth/Llama-3.1-8B-Instruct"
check("one format: items (3,900)", 3900, _of[_A]["all"]["n"], 0.5)
check("Alif Alpaca (37.2)", 37.2, round(_of[_A]["all"]["base"], 1)); check("... plain Llama 3 (27.4)", 27.4, round(_of[_A]["all"]["new"], 1))
check("... lost (450)", 450, _of[_A]["all"]["broken"], 0.5); check("... gained (67)", 67, _of[_A]["all"]["fixed"], 0.5)
for _c, _b, _n in (("A0", 69.0, 56.3), ("T0", 95.0, 66.3)):
    check(f"Alif {_c} Alpaca ({_b})", _b, round(_of[_A][_c]["base"], 1)); check(f"... Llama 3 ({_n})", _n, round(_of[_A][_c]["new"], 1))
check("Llama-3.1 plain (41.6)", 41.6, round(_of[_LL]["all"]["base"], 1)); check("... own template (42.2)", 42.2, round(_of[_LL]["all"]["new"], 1))
check("... gained (88)", 88, _of[_LL]["all"]["fixed"], 0.5); check("... lost (66)", 66, _of[_LL]["all"]["broken"], 0.5); check("... McNemar p (0.09)", 0.09, round(_of[_LL]["all"]["p"], 2), 0.006)
def _callrate(paths, ids=None):
    n = k = 0
    for p in paths:
        for l in open(p, encoding="utf-8"):
            if l.strip():
                d = json.loads(l)
                if ids is None or d["id"] in ids:
                    n += 1
                    k += _ec(d["out"]) is not None
    return 100.0 * k / n
_new = "results/raw/r3/stl-r3-oneformat/out_large-traversaal__Alif-1.0-8B-Instruct.jsonl"
_ids = {json.loads(l)["id"] for l in open(_new, encoding="utf-8") if l.strip()}
check("Alif plain Llama 3: replies with a tool call (79.7)", 79.7, round(_callrate([_new]), 1))
check("... Alpaca, same items (100)", 100, round(_callrate([p for p in glob.glob("results/raw/v1full/*/out_large-traversaal__Alif-1.0-8B-Instruct.jsonl") if "__recheck" not in p], _ids), 1), 0.05)
# round 3 GPU (3 Dec): probe set, prompt paraphrases and code-mixed Roman amounts (tools/analyze_probe.py -> results/v1/probe.json)
with contextlib.redirect_stdout(io.StringIO()):
    _rp.run_path("tools/analyze_probe.py")
PB = json.load(open("results/v1/probe.json", encoding="utf-8"))
_pq, _pg = PB["paraphrase"]["Qwen3-8B"], PB["paraphrase"]["google/gemma-4-E2B-it"]
_rw = lambda r: [r[k] for k in ("p1", "p2", "p3")]
check("paraphrase Qwen3-8B min (22.9)", 22.9, round(min(_rw(_pq) + [_pq["p0"]]), 1)); check("... max (26.1)", 26.1, round(max(_rw(_pq) + [_pq["p0"]]), 1))
check("... original (25.5)", 25.5, round(_pq["p0"], 1)); check("... worst wording costs (2.6)", 2.6, round(_pq["p0"] - min(_rw(_pq)), 1))
check("paraphrase Gemma 4 E2B min (29.9)", 29.9, round(min(_rw(_pg) + [_pg["p0"]]), 1)); check("... max (30.5)", 30.5, round(max(_rw(_pg) + [_pg["p0"]]), 1))
check("... original (30.3)", 30.3, round(_pg["p0"], 1))
check("Gemma ahead under all four wordings (1)", 1, int(all(_pg[k] > _pq[k] for k in ("p0", "p1", "p2", "p3"))), 0.5)
check("paraphrase items (1,200)", 1200, _pq["n"], 0.5)
_cq, _cg = PB["codemix"]["Qwen3-8B"], PB["codemix"]["google/gemma-4-E2B-it"]
for _k, _a, _b in (("words (original)", 0.0, 2.5), ("decimal + scale", 94.0, 36.0), ("digits + scale words", 86.0, 53.5), ("English words", 82.5, 65.5)):
    check(f"code-mixed {_k}: Qwen3-8B ({_a})", _a, round(_cq[_k], 1)); check(f"... Gemma 4 E2B ({_b})", _b, round(_cg[_k], 1))
check("code-mixed items (200)", 200, _cq["words (original) n"], 0.5); check("decimal form items (150)", 150, _cq["decimal + scale n"], 0.5)
check("code-mixed: 100 A3 + 100 A4 (100)", 100, sum(1 for l in open("data/v1/codemix/items_codemix.jsonl", encoding="utf-8") if json.loads(l)["id"].startswith("A3") and json.loads(l)["id"].endswith("#cm-dig")), 0.5)
# round 3 GPU (3-4 Dec): digit twins and the English control for every open model that ran (stl-r3-twins-b: Gemma 4 E2B/E4B/12B;
# stl-r3-twins-a*: the other ten; results/v1/r3.json + raw outputs for the D1 directions). TW_N = models with twins in the text.
TW_N = 13
_tw, _en = R3["twins"], R3["english"]
_TM = sorted(_tw)
_rg = lambda xs: (round(min(xs), 1), round(max(xs), 1))
check(f"twins: models ({TW_N})", TW_N, len(_TM), 0.5); check(f"English control: models ({TW_N})", TW_N, len(_en), 0.5)
check("twins: Qalb and Alif included (1)", 1, int(any("Qalb" in m for m in _TM) and any("Alif" in m for m in _TM)), 0.5)
check("twins: items per model, min (2,700)", 2700, min(_tw[m]["all"]["n"] for m in _TM), 0.5); check("... max (2,700)", 2700, max(_tw[m]["all"]["n"] for m in _TM), 0.5)
_w, _d = _rg([_tw[m]["all"]["base"] for m in _TM]), _rg([_tw[m]["all"]["new"] for m in _TM])
check("twins: words min (9.3)", 9.3, _w[0]); check("... words max (62.3)", 62.3, _w[1]); check("... twins min (92.9)", 92.9, _d[0]); check("... twins max (100)", 100, _d[1])
_a = _rg([_tw[m]["amounts"]["new"] for m in _TM])
check("twins: amounts min (97.6)", 97.6, _a[0]); check("... amounts max (100)", 100, _a[1])
check("twins: fixed min (1,019)", 1019, min(_tw[m]["all"]["fixed"] for m in _TM), 0.5); check("... fixed max (2,316)", 2316, max(_tw[m]["all"]["fixed"] for m in _TM), 0.5)
_bk = max(_TM, key=lambda m: _tw[m]["all"]["broken"])
check("twins: broken max (21)", 21, _tw[_bk]["all"]["broken"], 0.5); check("... is Nemotron (1)", 1, int("Nemotron" in _bk), 0.5)
_tt = sorted(_TM, key=lambda m: _tw[m]["times"]["new"])
check("twins times: Nemotron (79.6)", 79.6, round(_tw["nvidia/Nemotron-4-Mini-Hindi-4B-Instruct"]["times"]["new"], 1))
check("... Qwen3-1.7B (80.6)", 80.6, round(_tw["Qwen/Qwen3-1.7B"]["times"]["new"], 1))
check("... these two are the lowest (1)", 1, int(set(_tt[:2]) == {"nvidia/Nemotron-4-Mini-Hindi-4B-Instruct", "Qwen/Qwen3-1.7B"}), 0.5)
_pc = lambda m, c, s: 100.0 * _en[m][c][s]["k"] / _en[m][c][s]["n"]
check("English: specifications per category, min (100)", 100, min(_en[m][c]["en"]["n"] for m in _en for c in ("A1", "A4", "T2", "D1")), 0.5)
check("... max (100)", 100, max(_en[m][c]["en"]["n"] for m in _en for c in ("A1", "A4", "T2", "D1")), 0.5)
_e = _rg([_pc(m, "A1", "en") for m in _en]); _u = _rg([_pc(m, "A1", "ur") for m in _en])
check("English A1 min (98)", 98, _e[0]); check("... max (100)", 100, _e[1]); check("A1 Urdu script min (0)", 0, _u[0]); check("... max (35)", 35, _u[1])
_e = _rg([_pc(m, "A4", "en") for m in _en])
check("English A4 min (50)", 50, _e[0]); check("... max (90)", 90, _e[1])
_t2 = sorted(_en, key=lambda m: _pc(m, "T2", "en"))
check("English T2 Nemotron (22)", 22, round(_pc("nvidia/Nemotron-4-Mini-Hindi-4B-Instruct", "T2", "en"))); check("... Qwen3-1.7B (28)", 28, round(_pc("Qwen/Qwen3-1.7B", "T2", "en")))
check("... these two are the lowest (1)", 1, int(set(_t2[:2]) == {"nvidia/Nemotron-4-Mini-Hindi-4B-Instruct", "Qwen/Qwen3-1.7B"}), 0.5)
_EN = {json.loads(l)["id"]: json.loads(l) for l in open("kaggle/saturday/items/english.jsonl", encoding="utf-8")}
from stl.score import score_one as _so
_dir = {}
for _p in sorted(glob.glob("results/raw/r3/stl-r3-twins-*/out_*.jsonl")):
    for _l in open(_p, encoding="utf-8"):
        _d = json.loads(_l)
        _it = _EN.get(_d["id"])
        if _it and _d["id"].startswith("D1"):
            _k = (_d["model"], _it["gold"]["arguments"]["date"] < _it["ref_date"])
            _dir.setdefault(_k, []).append(_so(_it, _d["out"])["value_ok"])
check("English D1 items per model and direction, min (50)", 50, min(len(v) for v in _dir.values()), 0.5)
_da = {k: 100.0 * sum(v) / len(v) for k, v in _dir.items()}
_both = [m for m in _en if min(_da[(m, True)], _da[(m, False)]) >= 98]
check(f"English D1 right >= 98% both directions: models (9 of {TW_N})", 9, len(_both), 0.5)
check("... their min (98)", 98, round(min(_da[(m, x)] for m in _both for x in (True, False))), 0.5)
check("... their max (100)", 100, round(max(_da[(m, x)] for m in _both for x in (True, False))), 0.5)
_rest = sorted(set(_en) - set(_both))
check("... the others are Qwen3-1.7B, Qwen3.5-2B, Qalb, Nemotron (1)", 1, int(_rest == ["Qwen/Qwen3-1.7B", "Qwen/Qwen3.5-2B", "enstazao/Qalb-1.0-8B-Instruct", "nvidia/Nemotron-4-Mini-Hindi-4B-Instruct"]), 0.5)
check("... Qwen3-1.7B and Nemotron near 50% both ways, all within 45-60 (1)", 1,
      int(all(45 <= _da[(m, x)] <= 60 for m in ("Qwen/Qwen3-1.7B", "nvidia/Nemotron-4-Mini-Hindi-4B-Instruct") for x in (True, False))), 0.5)
check("... Qwen3.5-2B past (92)", 92, round(_da[("Qwen/Qwen3.5-2B", True)]), 0.5); check("... future (70)", 70, round(_da[("Qwen/Qwen3.5-2B", False)]), 0.5)
check("... Qalb past (70)", 70, round(_da[("enstazao/Qalb-1.0-8B-Instruct", True)]), 0.5); check("... future (96)", 96, round(_da[("enstazao/Qalb-1.0-8B-Instruct", False)]), 0.5)
# 19 Dec: trivial D1 baseline (tense ignored, always the future date) vs the open models (results/v1/analysis.json, data/v1/items.jsonl.gz)
_d1 = [it for it in _items if it["id"].startswith("D1")]
check("D1 items in the future tense, % (50)", 50, 100.0 * sum(it["gold"]["arguments"]["date"] > it["ref_date"] for it in _d1) / len(_d1))
_d1m = {m: sum(v["cells"][c] for c in v["cells"] if c.startswith("D1")) / 3 for m, v in r["complete"].items()}
_below = sorted(m for m in _d1m if _d1m[m] < 50)
check("D1: open models below the always-future rule (12)", 12, len(_below), 0.5); check("... of 13 (13)", 13, len(_d1m), 0.5)
check("... their min (9.1)", 9.1, round(min(_d1m[m] for m in _below), 1)); check("... their max (44.3)", 44.3, round(max(_d1m[m] for m in _below), 1))
check("... the one above is Gemma 4 12B at 79.3", 79.3, round(_d1m["google/gemma-4-12B-it"], 1))
# 19 Dec: Words intervals for the subset-table models (tools/analyze_r5.py, results/v1/r5.json)
with contextlib.redirect_stdout(io.StringIO()):
    _rp.run_path("tools/analyze_r5.py", run_name="__main__")
R5 = json.load(open("results/v1/r5.json", encoding="utf-8"))
_sc = R5["subset_ci"]
for _m, _lo, _hi in (("Qwen/Qwen3-14B", 27.0, 33.7), ("gemini:gemma-4-31b-it", 89.6, 93.5), ("kaggle:gpt-oss-120b", 51.4, 59.7),
                     ("kaggle:google/gemini-3.5-flash-lite", 89.2, 92.8), ("kaggle:google/gemini-3.6-flash (no thinking)", 97.9, 99.4),
                     ("kaggle:google/gemini-3.6-flash", 99.8, 100)):
    check(f"subset interval {_m} lo ({_lo})", _lo, round(_sc[_m]["ci"][0], 1)); check(f"... hi ({_hi})", _hi, round(_sc[_m]["ci"][1], 1))
# 19 Dec: function-calling fine-tunes of Llama-3.1-8B-Instruct on the frontier subset (stl-r5-*, results/v1/r5.json)
_T = ("xLAM-2-8b-fc-r", "ToolACE-2-8B", "watt-tool-8B")
check("tool-tuned: base Llama-3.1-8B words on the subset (22.1)", 22.1, round(R5["Llama-3.1-8B-Instruct"]["words"], 1))
check("tool-tuned: words min (17.5)", 17.5, round(min(R5[m]["words"] for m in _T), 1)); check("... max (21.0)", 21.0, round(max(R5[m]["words"] for m in _T), 1))
check("tool-tuned: none beats the base (1)", 1, int(all(R5[m]["words"] < R5["Llama-3.1-8B-Instruct"]["words"] for m in _T)), 0.5)
check("tool-tuned: paired diff, smallest drop (-1.1)", -1.1, round(max(R5[m]["diff_words"] for m in _T), 1)); check("... largest drop (-4.6)", -4.6, round(min(R5[m]["diff_words"] for m in _T), 1))
check("tool-tuned: only ToolACE-2's interval includes zero (1)", 1, int([m for m in _T if R5[m]["diff_ci"][0] <= 0 <= R5[m]["diff_ci"][1]] == ["ToolACE-2-8B"]), 0.5)
check("tool-tuned: digits min (77.8)", 77.8, round(min(R5[m]["digits"] for m in _T), 1)); check("... max (85.7)", 85.7, round(max(R5[m]["digits"] for m in _T), 1))
check("... base digits (85.8)", 85.8, round(R5["Llama-3.1-8B-Instruct"]["digits"], 1))
check("ToolACE-2 Python-style calls (226)", 226, R5["ToolACE-2-8B"]["pycall"], 0.5); check("watt-tool Python-style calls (186)", 186, R5["watt-tool-8B"]["pycall"], 0.5)
check("watt-tool JSON keyed by tool name (507)", 507, R5["watt-tool-8B"]["keyform"], 0.5)
check("... base uses neither (0)", 0, R5["Llama-3.1-8B-Instruct"]["pycall"] + R5["Llama-3.1-8B-Instruct"]["keyform"], 0.5)
check("watt-tool: no tool call, % of items (8.5)", 8.5, round(100 - R5["watt-tool-8B"]["call_rate"], 1))
check("native: xLAM-2 (17.5)", 17.5, round(R5["native"]["xLAM-2-8b-fc-r"]["words"], 1)); check("native: ToolACE-2 (15.3)", 15.3, round(R5["native"]["ToolACE-2-8B"]["words"], 1))
check("native: Llama-3.1-8B (19.8)", 19.8, round(R5["native"]["Llama-3.1-8B-Instruct"]["words"], 1))
check("native templates: models that do no better than our prompt (7 = 5 + 2)", 7, len(R3["native"]) + sum(R5["native"][m]["words"] < R5[m]["words"] for m in ("xLAM-2-8b-fc-r", "ToolACE-2-8B")), 0.5)
_ov = [(a, b) for a in _sc for b in _sc if a < b and _sc[a]["ci"][0] <= _sc[b]["ci"][1] and _sc[b]["ci"][0] <= _sc[a]["ci"][1]]
check("subset intervals: only Gemma 4 31B and Flash-Lite overlap (1)", 1, int(_ov == [("gemini:gemma-4-31b-it", "kaggle:google/gemini-3.5-flash-lite")]), 0.5)
# 22 Dec: outcomes, Roman main spellings, template intervals, multiplicity, ranks, native given a call
with contextlib.redirect_stdout(io.StringIO()):
    _rp.run_path("tools/analyze_r6.py", run_name="__main__")
R6 = json.load(open("results/v1/r6.json", encoding="utf-8"))
_o = R6["outcomes"]; _r = lambda k: (round(min(v[k] for v in _o.values()), 1), round(max(v[k] for v in _o.values()), 1))
check("errors that are well-formed calls, min (97.1)", 97.1, _r("wrong_share_of_errors")[0]); check("... max (100)", 100, _r("wrong_share_of_errors")[1])
check("items without a usable call, min (0)", 0, _r("no_call")[0]); check("... max (2.3)", 2.3, _r("no_call")[1])
check("wrong amounts off by 10x or more, min (17.5)", 17.5, _r("money_x10")[0]); check("... max (42.1)", 42.1, _r("money_x10")[1])
check("wrong amounts sending more, min (19.0)", 19.0, _r("money_over")[0]); check("... max (42.6)", 42.6, _r("money_over")[1])
check("wrong amounts at least twice, min (3.6)", 3.6, _r("money_over2")[0]); check("... max (30.2)", 30.2, _r("money_over2")[1])
_rp6 = R6["roman_paired"]
check("Roman main-spelling specifications (445)", 445, _rp6["n_specs"], 0.5)
check("... Roman (27.6)", 27.6, round(_rp6["rom_main"], 1)); check("... Urdu (27.2)", 27.2, round(_rp6["ur"], 1)); check("... Devanagari (44.9)", 44.9, round(_rp6["hi"], 1))
check("... Roman minus Urdu (+0.3)", 0.3, round(_rp6["diff"], 1)); check("... lo (-1.4)", -1.4, round(_rp6["lo"], 1)); check("... hi (2.1)", 2.1, round(_rp6["hi_ci"], 1))
_rn = R6["roman_paired_numbers"]
check("Roman main-spelling number specifications (266)", 266, _rn["n_specs"], 0.5); check("... day-word specifications (179)", 179, _rn["n_d1"], 0.5)
check("... Roman (20.2)", 20.2, round(_rn["rom_main"], 1)); check("... Urdu (25.2)", 25.2, round(_rn["ur"], 1))
check("... Roman minus Urdu (-4.9)", -4.9, round(_rn["diff"], 1)); check("... lo (-7.4)", -7.4, round(_rn["lo"], 1)); check("... hi (-2.6)", -2.6, round(_rn["hi_ci"], 1))
from stl.lexicon import NUM as _NUM6, WORD as _WORD6
_VARIANT6 = {f.lower() for _t in (_NUM6, _WORD6) for _v in _t.values() for f in _v["rom"]} - {_v["rom"][0].lower() for _t in (_NUM6, _WORD6) for _v in _t.values()}
_rv = R6["roman_paired_variants"]
check("Roman number specifications with a variant (1,984)", 1984, _rv["n_specs"], 0.5)
check("... Roman (14.8)", 14.8, round(_rv["rom"], 1)); check("... Urdu (27.9)", 27.9, round(_rv["ur"], 1))
check("... Roman minus Urdu (-13.1)", -13.1, round(_rv["diff"], 1)); check("... lo (-14.0)", -14.0, round(_rv["lo"], 1)); check("... hi (-12.3)", -12.3, round(_rv["hi_ci"], 1))
_tg = sorted(v["all"]["new"] - v["all"]["base"] for v in R3["twins"].values())
check("word-vs-twin gap, min (38)", 38, round(_tg[0]), 0.5); check("... max (86)", 86, round(_tg[-1]), 0.5)
_tw0 = sorted(v["all"]["base"] for v in R3["twins"].values())
check("abstract: twin word baseline 9-62 (9)", 9, round(_tw0[0]), 0.5); check("... (62)", 62, round(_tw0[-1]), 0.5)
check("abstract: twins 93-100 (93)", 93, round(min(v["all"]["new"] for v in R3["twins"].values())), 0.5)
_kp = {"kal": [0, 0], "parson": [0, 0]}
for _it in _items:
    if _it["script"] == "rom" and _it["id"].startswith("D1"):
        _w = re.findall(r"[a-z]+", _it["meta"].get("quantity", "").lower())
        _k = "kal" if "kal" in _w else "parson"
        _kp[_k][0] += 1; _kp[_k][1] += int(not any(x in _VARIANT6 for x in _w))
check("D1 kal specifications, all main spelling (126)", 126, _kp["kal"][1], 0.5); check("... of (126)", 126, _kp["kal"][0], 0.5)
check("D1 parson specifications in main spelling (53)", 53, _kp["parson"][1], 0.5); check("... of (124)", 124, _kp["parson"][0], 0.5)
_mt = R6["multiplicity_table"]
check("table of paired comparisons: rows (56)", 56, _mt["n"], 0.5); check("... excluding zero (48)", 48, _mt["excluding_zero"], 0.5); check("... surviving Holm (45)", 45, _mt["holm_survive"], 0.5)
check("comparisons not in the table (21)", 21, R6["multiplicity"]["n"] - _mt["n"], 0.5)
check("Roman items with a variant, mean (14.5)", 14.5, round(json.load(open("results/v1/extra.json", encoding="utf-8"))["roman_spelling_mean"]["variant"], 1))
_tc = R6["template_ci"]
check("templates (14)", 14, _tc["n_templates"], 0.5); check("template intervals wider, min (2.5x)", 2.5, round(_tc["ratio_min"], 1)); check("... max (4.4x)", 4.4, round(_tc["ratio_max"], 1))
_ed = _tc["e2b_minus_qwen3_8b"]
check("E2B - Qwen3-8B with templates (+4.5)", 4.5, round(_ed["diff"], 1)); check("... lo (0.1)", 0.1, round(_ed["lo"], 1)); check("... hi (8.9)", 8.9, round(_ed["hi"], 1))
_mu = R6["multiplicity"]
check("paired comparisons (77)", 77, _mu["n"], 0.5); check("... excluding zero (63)", 63, _mu["excluding_zero"], 0.5); check("... surviving Holm (56)", 56, _mu["holm_survive"], 0.5)
check("... Qwen3.5-9B vs Qwen3-8B and native Llama/Nemotron among those lost (1)", 1, int({"Full benchmark Words: Qwen3.5-9B vs Qwen3-8B", "Llama-3.1-8B: native tools vs JSON prompt (4 core)", "Nemotron-Mini-Hindi 4B: native tools vs JSON prompt (4 core)"} <= set(_mu["lost"])), 0.5)
check("Kendall tau full vs subset (0.97)", 0.97, round(R6["ranks"]["tau_full_subset"], 2), 0.0051); check("... largest difference (1.2)", 1.2, round(R6["ranks"]["max_abs_full_subset"], 1))
check("Kendall tau Words vs ten categories (0.82)", 0.82, round(R6["ranks"]["tau_words4_words10"], 2), 0.0051)
check("native given a call minus prompt, min (-2.1)", -2.1, round(R6["native_gap_min"], 1)); check("... max (+0.4)", 0.4, round(R6["native_gap_max"], 1))
check("Gemma 4 E2B irregular numerals with the short table (28.3)", 28.3, round(DF["Gemma 4 E2B: +short table vs +table (A1)"]["b"], 1))
check("abstract: Qwen3-8B irregular numerals plain (4)", 4, round(DF["Qwen3-8B: +table vs plain (A1)"]["a"]), 0.5); check("... with the short table (95)", 95, round(DF["Qwen3-8B: +short table vs +table (A1)"]["b"]), 0.5)
# round 3 GPU (3 Dec): native tool calling (stl-r3-native; results/v1/r3.json + raw outputs for the question share)
_nt = R3["native"]
_NM = {"Qwen/Qwen3-8B": (24.2, 25.5), "Qwen/Qwen3.5-9B": (23.1, 23.3), "google/gemma-4-E4B-it": (36.6, 42.2),
       "nvidia/Nemotron-4-Mini-Hindi-4B-Instruct": (21.7, 23.6), "unsloth/Llama-3.1-8B-Instruct": (19.8, 22.1)}
check("native: models (5)", 5, len(_nt), 0.5); check("native: items (1,200)", 1200, _nt["Qwen/Qwen3-8B"]["all"]["n"], 0.5)
for _m, (_n, _b) in _NM.items():
    check(f"native {_m} ({_n})", _n, round(_nt[_m]["all"]["new"], 1)); check(f"... prompt ({_b})", _b, round(_nt[_m]["all"]["base"], 1))
check("native: none gains overall (1)", 1, int(all(v["all"]["gap"] < 0 for v in _nt.values())), 0.5)
check("native: smallest loss (0.2)", 0.2, round(min(-v["all"]["gap"] for v in _nt.values()), 1)); check("... largest (5.6)", 5.6, round(max(-v["all"]["gap"] for v in _nt.values()), 1))
check("Gemma 4 E4B native call rate (79.4)", 79.4, round(_nt["google/gemma-4-E4B-it"]["all"]["call_rate"], 1)); check("... D1 (45.3)", 45.3, round(_nt["google/gemma-4-E4B-it"]["D1"]["call_rate"], 1))
check("Nemotron call rate (88.7)", 88.7, round(_nt["nvidia/Nemotron-4-Mini-Hindi-4B-Instruct"]["all"]["call_rate"], 1)); check("Qwen3.5-9B call rate (94.5)", 94.5, round(_nt["Qwen/Qwen3.5-9B"]["all"]["call_rate"], 1))
_cg = sorted(((v[c]["gap"], m, c) for m, v in _nt.items() for c in ("A1", "A4", "T2", "D1")))
check("largest native gains are T2 for Llama-3.1 and Qwen3.5-9B (1)", 1, int({(m, c) for _, m, c in _cg[-2:]} == {("unsloth/Llama-3.1-8B-Instruct", "T2"), ("Qwen/Qwen3.5-9B", "T2")}), 0.5)
check("largest native losses are D1 for Llama-3.1 and Gemma 4 E4B (1)", 1, int({(m, c) for _, m, c in _cg[:2]} == {("unsloth/Llama-3.1-8B-Instruct", "D1"), ("google/gemma-4-E4B-it", "D1")}), 0.5)
for _m, _c, _b, _n in (("unsloth/Llama-3.1-8B-Instruct", "T2", 17.3, 29.3), ("Qwen/Qwen3.5-9B", "T2", 21.0, 26.3), ("unsloth/Llama-3.1-8B-Instruct", "D1", 46.7, 26.0), ("google/gemma-4-E4B-it", "D1", 46.0, 26.3)):
    check(f"native {_m} {_c}: prompt ({_b})", _b, round(_nt[_m][_c]["base"], 1)); check(f"... native ({_n})", _n, round(_nt[_m][_c]["new"], 1))
_NI = {json.loads(l)["id"] for l in open("kaggle/saturday/items/native.jsonl", encoding="utf-8")}
_qs = []
for _m in ("Qwen__Qwen3.5-9B", "google__gemma-4-E4B-it", "nvidia__Nemotron-4-Mini-Hindi-4B-Instruct"):
    _n = _q = 0
    for _l in open(f"results/raw/r3/stl-r3-native/out_{_m}__tools.jsonl", encoding="utf-8"):
        _d = json.loads(_l)
        if _d["id"] in _NI and _ec(_d["out"]) is None:
            _n += 1
            _q += any(ch in _d["out"] for ch in "?\u061f")
    _qs.append(100.0 * _q / _n)
_d1s = []
for _m in ("Qwen__Qwen3.5-9B", "google__gemma-4-E4B-it", "nvidia__Nemotron-4-Mini-Hindi-4B-Instruct"):
    _ids = [json.loads(l)["id"] for l in open(f"results/raw/r3/stl-r3-native/out_{_m}__tools.jsonl", encoding="utf-8")
            if json.loads(l)["id"] in _NI and _ec(json.loads(l)["out"]) is None]
    _d1s.append(sum(i.startswith("D1") for i in _ids) / len(_ids))
check("native non-calls mostly on calendar items, min D1 share > 0.5 (1)", 1, int(min(_d1s) > 0.5), 0.5)
check("native non-calls that are questions, min (62)", 62, round(min(_qs)), 0.5); check("... max (79)", 79, round(max(_qs)), 0.5)
# the +short job run twice (two separate T4 sessions): identical replies
_same = _tot = 0
for _f in ("Qwen__Qwen3-8B", "google__gemma-4-E2B-it", "enstazao__Qalb-1.0-8B-Instruct"):
    _a = {json.loads(l)["id"]: json.loads(l)["out"] for l in open(f"results/raw/r3/stl-r3-rows/out_{_f}.jsonl", encoding="utf-8")}
    _b = {json.loads(l)["id"]: json.loads(l)["out"] for l in open(f"results/raw/r3-replica/stl-r3-rows/out_{_f}.jsonl", encoding="utf-8")}
    _tot += len(_a)
    _same += sum(1 for i in _a if _b.get(i) == _a[i])
check("+short job run twice: replies (3,600)", 3600, _tot, 0.5); check("... identical text (3,600)", 3600, _same, 0.5)
# abstract qualifier (3 Dec): "lifts Qwen3-8B's irregular numerals from 24 to 95% (not Gemma 4 E2B's)"
check("abstract: Qwen3-8B A1 full table (24)", 24, round(_s("Qwen3-8B", "A1")["a"]), 0.5); check("... short table (95)", 95, round(_s("Qwen3-8B", "A1")["b"]), 0.5)
check("abstract: Gemma 4 E2B A1 not lifted, short - full <= 0 (1)", 1, int(_s("Gemma 4 E2B", "A1")["b"] - _s("Gemma 4 E2B", "A1")["a"] <= 0), 0.5)
# AbjadNLP abstract (200 words, tools/make_abjad.py): exactly the same numbers as the ICLR abstract, and at most 200 words
_spec = importlib.util.spec_from_file_location("_mab", "tools/make_abjad.py")
_mab = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mab)
_nums = lambda s: sorted(re.findall(r"\d+(?:\{,\}\d+|\.\d+|:\d+)?", s))
# make_abjad.py keeps a copy of the ICLR abstract and its build stops if paper-iclr/main.tex differs, so the copy is used
# here (the released tree has no paper source)
_iclr_abs = _mab.ICLR_ABSTRACT
check("ACL abstract: same numbers as the ICLR abstract (1)", 1, int(_nums(_mab.ACL_ABSTRACT) == _nums(_iclr_abs)), 0.5)
check("ACL abstract: at most 200 words (1)", 1, int(len(_mab.ACL_ABSTRACT.split()) <= 200), 0.5)
# humanize pass (4 Dec): "only the short table does [bring irregular numerals above 30%], for Qwen3-8B and Qalb but not Gemma 4 E2B"
check("short table: A1 above 30% for Qwen3-8B and Qalb, not Gemma 4 E2B (1)", 1,
      int(_s("Qwen3-8B", "A1")["b"] > 30 and _s("Qalb-1.0 8B", "A1")["b"] > 30 and _s("Gemma 4 E2B", "A1")["b"] < 30), 0.5)
check("full table: A1 below 30% for all three (1)", 1, int(all(_s(m, "A1")["a"] < 30 for m in ("Qwen3-8B", "Qalb-1.0 8B", "Gemma 4 E2B"))), 0.5)
print(f"\nSUMMARY: {n_ok} OK, {n_diff} DIFF")
