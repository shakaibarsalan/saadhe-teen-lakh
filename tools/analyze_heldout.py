"""Per-numeral accuracy on the nine numerals held out of every adapter's training data (reviewer W9: "held-out
numerals" is only nine clusters, so show each). Over all 750 v1 A1 items; the number of items per held-out
numeral (3-18) is in the table.

usage: PYTHONPATH=src uv run python tools/analyze_heldout.py  ->  paper-iclr/tables/heldout.tex + results/v1/heldout.json
"""
import glob
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, "src")
from stl.score import score_one  # noqa: E402

ITEMS = {json.loads(l)["id"]: json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")}
HELD = sorted(json.load(open("data/v1/qlora/stats.json"))["held_out_numerals"])


def load(paths):
    out = {}
    for p in paths:
        for l in open(p, encoding="utf-8"):
            if l.strip():
                o = json.loads(l)
                out[o["id"]] = o["out"]
    return out


RUNS = [("Qwen3-8B", "results/raw/v1full/*/out_Qwen__Qwen3-8B.jsonl"),
        ("+ ur+hi", "results/raw/qlora/*/out_qlora_urhi.jsonl"),
        ("+ all three", "results/raw/qlora/stl-qlora-all/out_qlora_all.jsonl"),
        ("+ all three, seed 1", "results/raw/qlora/*/out_qlora_all_s1.jsonl"),
        ("+ same size", "results/raw/qlora/*/out_qlora_allm.jsonl"),
        ("+ 4 templates held out", "results/raw/qlora/*/out_qlora_tplm.jsonl"),
        ("Gemma 4 E2B", "results/raw/v1full/*/out_google__gemma-4-E2B-it.jsonl"),
        ("+ all three (Gemma)", "results/raw/qlora/stl-qlora-g4e2b-full/out_qlora_all_gemma4e2b.jsonl")]


def numeral(it):
    return next(int(v) for k, v in it["meta"]["spec"] if k == "num")


a1 = {i: it for i, it in ITEMS.items() if it["category"] == "A1_irregular" and numeral(it) in HELD}
res = {"numerals": HELD, "n": {n: sum(numeral(it) == n for it in a1.values()) for n in HELD}, "acc": {}}
for name, pat in RUNS:
    o = load(p for p in sorted(glob.glob(pat)) if "__recheck" not in p)
    by = defaultdict(list)
    for i, it in a1.items():
        if i in o:
            by[numeral(it)].append(score_one(it, o[i])["value_ok"])
    res["acc"][name] = {n: 100.0 * sum(v) / len(v) for n, v in by.items()}
cols = "".join("r" for _ in HELD)
lines = [f"\\begin{{tabular}}{{@{{}}l{cols}@{{}}}}", "\\toprule",
         "Model & " + " & ".join(str(n) for n in HELD) + "\\\\",
         "Items & " + " & ".join(str(res["n"][n]) for n in HELD) + "\\\\", "\\midrule"]
for name, _ in RUNS:
    if name == "Gemma 4 E2B":
        lines.append("\\midrule")
    lines.append(name + " & " + " & ".join(f"{res['acc'][name].get(n, float('nan')):.0f}" for n in HELD) + "\\\\")
lines += ["\\bottomrule", "\\end{tabular}"]
Path("paper-iclr/tables/heldout.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
Path("results/v1/heldout.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print("\n".join(lines))
