"""Score the QLoRA runs (results/raw/qlora/*/out_qlora_urhi.jsonl, and out_qlora_all.jsonl when present) against Qwen3-8B
without the adapter.

The adapter was trained on Urdu + Devanagari items only, without the nine held-out numerals (tools/make_qlora_data.py).
Words / digits / scripts: the 3,900-item frontier subset. Seen vs held-out numerals: all 750 v1 A1 items.
The baseline is Qwen3-8B's full v1 run (same runner settings: fp16 on T4, greedy, 128 new tokens).
Writes results/v1/qlora.md, results/v1/qlora.json and paper-iclr/tables/qlora.tex.

usage: PYTHONIOENCODING=utf-8 PYTHONPATH=src python tools/analyze_qlora.py
"""
import glob
import gzip
import json
from collections import defaultdict

from stl.score import score_one, wilson

ITEMS = {}
for line in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8"):
    it = json.loads(line)
    ITEMS[it["id"]] = it
SUB = set(open("data/v1/frontier_subset_ids.txt").read().split())
HELD = set(json.load(open("data/v1/qlora/stats.json"))["held_out_numerals"])
HELD_TPL = {"send4", "tix2", "rem2", "cal2"}   # tools/make_qlora_data.py HELD_TPL
WORD, DIGIT = ("A1", "A4", "T2", "D1"), ("A0", "T0")


def load(paths):
    out = {}
    for p in paths:
        for line in open(p, encoding="utf-8"):
            if line.strip():
                d = json.loads(line)
                out[d["id"]] = d["out"]
    return out


def held(it):
    return any(k == "num" and int(v) in HELD for k, v in it["meta"].get("spec") or [])


def main():
    runs = {"Qwen3-8B": load(p for p in sorted(glob.glob("results/raw/v1full/*/out_Qwen__Qwen3-8B.jsonl")) if "__recheck" not in p),
            "+ adapter (ur+hi)": load(sorted(glob.glob("results/raw/qlora/*/out_qlora_urhi.jsonl")))}
    all3 = load(sorted(glob.glob("results/raw/qlora/*/out_qlora_all.jsonl")))   # follow-up: Roman in training too
    if all3:
        runs["+ adapter (all three)"] = all3
    # controls (added only when their outputs exist): size-matched 3-script adapter, second training seed,
    # held-out sentence templates, and the same recipe on another model family (Gemma 4 E2B, with its own baseline)
    for name, pat in (("+ adapter (all three, same size)", "out_qlora_allm.jsonl"),
                      ("+ adapter (all three, seed 1)", "out_qlora_all_s1.jsonl"),
                      ("+ adapter (all three, same size, 4 templates held out)", "out_qlora_tplm.jsonl")):
        o = load(sorted(glob.glob(f"results/raw/qlora/*/{pat}")))
        if o:
            runs[name] = o
    # Gemma 4 E2B: the full-epoch run (stl-qlora-g4e2b-full, 278 steps) is the table row; the first run stopped at the
    # 150-min time budget after 192 of 278 steps (stl-qlora-g4e2b) and is kept as its own row in qlora.md
    g = load(sorted(glob.glob("results/raw/qlora/stl-qlora-g4e2b-full/out_qlora_all_gemma4e2b.jsonl")))
    gp = load(sorted(glob.glob("results/raw/qlora/stl-qlora-g4e2b/out_qlora_all_gemma4e2b.jsonl")))
    if g or gp:
        runs["Gemma 4 E2B"] = load(sorted(glob.glob("results/raw/v1full/*/out_google__gemma-4-E2B-it.jsonl")))
    if g:
        runs["Gemma 4 E2B + adapter (all three)"] = g
    if gp:
        runs["Gemma 4 E2B + adapter (all three, 192 of 278 steps)"] = gp
    ids = sorted(i for i in runs["+ adapter (ur+hi)"] if i in ITEMS)
    js, report = {}, ["# QLoRA: Qwen3-8B + LoRA adapter trained on Urdu and Devanagari items", "",
                      f"{len(ids)} adapter answers. Value accuracy (%) with 95% Wilson interval.", ""]
    for name, outs in runs.items():
        acc = defaultdict(lambda: [0, 0])
        for i in ids:
            it = ITEMS[i]
            ok = bool(i in outs and score_one(it, outs[i])["value_ok"])
            c = it["category"][:2]
            keys = []
            if i in SUB:
                keys += [f"cat {c}", f"cat {c} {it['script']}"]
                if c in WORD:
                    keys += ["words", f"words {it['script']}"]
                if c in DIGIT:
                    keys += ["digits"]
            if c == "A1":
                keys += [f"A1 {'held' if held(it) else 'seen'}", f"A1 {'held' if held(it) else 'seen'} {it['script']}"]
            if i in SUB and c in WORD:   # template split (meaningful for the held-out-template adapter)
                keys += [f"words tpl {'held' if it['meta']['template'] in HELD_TPL else 'seen'}"]
            for k in keys:
                acc[k][0] += ok
                acc[k][1] += 1
        js[name] = {k: {"acc": 100 * a / n, "k": a, "n": n} for k, (a, n) in acc.items()}
    keys = sorted(set().union(*js.values()))
    report += ["| slice | " + " | ".join(js) + " |", "|---|" + "---|" * len(js)]
    for k in keys:
        cells = []
        for name in js:
            v = js[name].get(k)
            if v:
                lo, hi = wilson(v["k"], v["n"])
                cells.append(f"{v['acc']:.1f} [{100*lo:.1f}, {100*hi:.1f}] (n={v['n']})")
            else:
                cells.append("-")
        report.append(f"| {k} | " + " | ".join(cells) + " |")
    open("results/v1/qlora.md", "w", encoding="utf-8").write("\n".join(report) + "\n")
    json.dump(js, open("results/v1/qlora.json", "w", encoding="utf-8"), indent=1)
    f = lambda name, k: "n/a" if k not in js[name] else f"{js[name][k]['acc']:.1f}"   # noqa: E731
    cols = ["words ur", "words hi", "words rom", "digits", "A1 seen", "A1 held"]
    # Table 9 keeps the main adapters, the size-matched control and the other model family; the seed and
    # held-out-template controls are reported in the text (results/v1/qlora.md has every row)
    table_rows = ("Qwen3-8B", "+ adapter (ur+hi)", "+ adapter (all three)", "+ adapter (all three, seed 1)",
                  "+ adapter (all three, same size)", "+ adapter (all three, same size, 4 templates held out)",
                  "Gemma 4 E2B", "Gemma 4 E2B + adapter (all three)")
    label = {"Gemma 4 E2B + adapter (all three)": "+ adapter (all three)",
             "+ adapter (all three, same size, 4 templates held out)": "+ adapter (same size, 4 templates held out)"}
    rows = []
    for name in table_rows:
        if name not in js:
            continue
        if name == "Gemma 4 E2B":
            rows.append("\\midrule")
        rows.append(f"{label.get(name, name)} & " + " & ".join(f(name, k) for k in cols) + " \\\\")
    tex = ["\\begin{tabular}{@{}lrrrrrr@{}}", "\\toprule",
           " & \\multicolumn{3}{c}{word items} & & \\multicolumn{2}{c}{A1 numerals} \\\\",
           "Model & Urdu & Devanagari & Roman & Digits & seen & held out \\\\", "\\midrule", *rows, "\\bottomrule", "\\end{tabular}"]
    open("paper-iclr/tables/qlora.tex", "w", encoding="utf-8").write("\n".join(tex) + "\n")
    print("\n".join(report))


if __name__ == "__main__":
    main()
