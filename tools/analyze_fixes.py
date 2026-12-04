"""Score the fixes experiment (results/raw/fixes/[*/]out_*.jsonl: kq/kl = Kaggle T4, mac = MLX on the Mac; items data/v1/fixes/items_fixes.jsonl).

For each model x condition (plain, table, itn): value accuracy on the word items, by category and by
script, with 95% Wilson intervals; plus agreement of the same-kernel #plain answers with the model's
full-benchmark answers (a reproducibility check across runs).
Writes results/v1/fixes.md and results/v1/fixes.json.

usage: PYTHONIOENCODING=utf-8 PYTHONPATH=src python tools/analyze_fixes.py
"""
import glob
import json
from collections import defaultdict

from stl.score import score_one, wilson

ITEMS = {}
for line in open("data/v1/fixes/items_fixes.jsonl", encoding="utf-8"):
    it = json.loads(line)
    ITEMS[it["id"]] = it
# Round 3 (stl-r3-rows): the same 1,200 core items with the table's Numbers line cut to the request's own numerals (#rows).
for line in open("kaggle/saturday/items/rows.jsonl", encoding="utf-8"):
    it = json.loads(line)
    ITEMS[it["id"]] = it
CONDS = ("plain", "table", "itn", "rows")


def load(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except Exception:
            continue
        out[d["id"]] = d.get("out", "")
    return out


def full_run(model):
    """The model's answers from the full v1 run (any v1full dir), keyed by plain item id."""
    res = {}
    for p in sorted(glob.glob(f"results/raw/v1full/*/out_{model.replace('/', '__')}.jsonl")):
        if "__recheck" in p:
            continue
        res.update(load(p))
    return res


def main():
    report, js = ["# Fixes experiment (inference-time, no training)", ""], {}
    report.append("Items: frontier-subset word items (A1, A4, T2, D1; 300 each). `itn` covers A1, A4, T2 only. "
                  "Value accuracy (%) with 95% Wilson interval.")
    by_model = defaultdict(dict)   # one model may be split across runs (e.g. a remainder kernel); merge, no duplicates
    for path in sorted(glob.glob("results/raw/fixes/out_*.jsonl") + glob.glob("results/raw/fixes/*/out_*.jsonl")
                       + glob.glob("results/raw/r3/stl-r3-rows*/out_*.jsonl")):
        model = next(iter(json.loads(l)["model"] for l in open(path, encoding="utf-8")), path)
        part = load(path)
        dup = set(part) & set(by_model[model])
        assert not dup, f"{model}: {len(dup)} items answered twice"
        by_model[model].update(part)
    for model, outs in by_model.items():
        acc = defaultdict(lambda: [0, 0])
        for iid, text in outs.items():
            it = ITEMS.get(iid)
            if it is None:
                continue
            base, cond = iid.split("#")
            s = score_one(it, text)
            for key in (("all", cond), (it["category"][:2], cond), (it["script"], cond),
                        ("A1A4T2", cond) if base[:2] in ("A1", "A4", "T2") else None):
                if key:
                    acc[key][0] += s["value_ok"]
                    acc[key][1] += 1
        full = full_run(model)
        agree = [score_one(ITEMS[i], outs[i])["value_ok"] == score_one(ITEMS[i], full[i.split("#")[0]])["value_ok"]
                 for i in outs if i.endswith("#plain") and i.split("#")[0] in full]
        js[model] = {f"{k[0]}|{k[1]}": {"k": v[0], "n": v[1], "acc": 100 * v[0] / v[1]} for k, v in acc.items()}
        js[model]["plain_vs_full_agreement"] = 100 * sum(agree) / len(agree) if agree else None
        report += ["", f"## {model}", "",
                   "| slice | plain | table | itn | short table (rows) |", "|---|---|---|---|---|"]
        for sl in ("all", "A1A4T2", "A1", "A4", "T2", "D1", "ur", "rom", "hi"):
            row = [sl]
            for c in CONDS:
                k, n = acc[(sl, c)]
                if n:
                    lo, hi = wilson(k, n)
                    row.append(f"{100*k/n:.1f} [{100*lo:.1f}, {100*hi:.1f}] (n={n})")
                else:
                    row.append("-")
            report.append("| " + " | ".join(row) + " |")
        if agree:
            report.append(f"\nSame-kernel `plain` vs full-run answers: same correctness on {100*sum(agree)/len(agree):.1f}% of {len(agree)} items.")
    # LaTeX table for the paper: words accuracy per condition; plain/table over A1, A4, T2, D1 (1,200 items),
    # plain/itn over A1, A4, T2 (900 items, the normaliser does not apply to D1); Roman script for plain/table/itn.
    NAMES = {"Qwen/Qwen3-8B": "Qwen3 8B", "google/gemma-4-E2B-it": "Gemma 4 E2B", "enstazao/Qalb-1.0-8B-Instruct": "Qalb-1.0 8B (Urdu)"}
    ORDER = ["google/gemma-4-E2B-it", "Qwen/Qwen3-8B", "enstazao/Qalb-1.0-8B-Instruct"]
    rows = []
    for m in sorted(js, key=lambda m: ORDER.index(m) if m in ORDER else 99):
        g = lambda k: js[m].get(k, {}).get("acc")
        f = lambda v: "n/a" if v is None else f"{v:.1f}"
        rows.append(f"{NAMES.get(m, m)} & {f(g('all|plain'))} & {f(g('all|table'))} & {f(g('all|rows'))} & {f(g('A1A4T2|plain'))} & "
                    f"{f(g('A1A4T2|itn'))} & {f(g('rom|plain'))} & {f(g('rom|table'))} & {f(g('rom|rows'))} \\\\")
    tex = ["\\begin{tabular}{@{}lrrrrrrrr@{}}", "\\toprule",
           " & \\multicolumn{3}{c}{A1, A4, T2, D1} & \\multicolumn{2}{c}{A1, A4, T2} & \\multicolumn{3}{c}{Roman, all four} \\\\",
           "Model & plain & +table & +short & plain & norm. & plain & +table & +short \\\\", "\\midrule", *rows, "\\bottomrule", "\\end{tabular}"]
    open("paper-iclr/tables/fixes.tex", "w", encoding="utf-8").write("\n".join(tex) + "\n")
    open("results/v1/fixes.md", "w", encoding="utf-8").write("\n".join(report) + "\n")
    json.dump(js, open("results/v1/fixes.json", "w", encoding="utf-8"), indent=1)
    print("\n".join(report))


if __name__ == "__main__":
    main()
