"""Probe set results (kaggle stl-probe): prompt-paraphrase robustness (reviewer W8) and code-mixed Roman amounts
(reviewer W5), for Qwen3-8B and Gemma 4 E2B. The original prompt / all-word form is scored from the full-benchmark runs
on the same items.

usage: PYTHONPATH=src python3 tools/analyze_probe.py  ->  results/v1/probe.md + probe.json
"""
import collections
import glob
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
from stl.score import score_one  # noqa: E402

ITEMS = {json.loads(l)["id"]: json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")}
PROBE = {json.loads(l)["id"]: json.loads(l) for l in open("data/v1/probe/items_probe.jsonl", encoding="utf-8")}
MODELS = {"Qwen/Qwen3-8B": "Qwen3-8B", "google/gemma-4-E2B-it": "Gemma 4 E2B"}


def load(paths):
    out = collections.defaultdict(dict)
    for p in paths:
        for l in open(p, encoding="utf-8"):
            if l.strip():
                o = json.loads(l)
                out[o["model"]][o["id"]] = o["out"]
    return out


full = load(p for p in sorted(glob.glob("results/raw/v1full/*/out_*.jsonl")) if "__recheck" not in p)
probe = load(sorted(glob.glob("results/raw/stl-probe/out_*.jsonl")))
res = {"paraphrase": {}, "codemix": {}}
md = ["# Probe set: prompt paraphrases and code-mixed amounts", ""]
pct = lambda v: 100.0 * sum(v) / len(v) if v else float("nan")
for mid, name in MODELS.items():
    if mid not in probe:
        continue
    o, f = probe[mid], full[mid]
    base_ids = sorted({i.split("#")[0] for i in PROBE if "#p" in i})
    acc = {"original": pct([score_one(ITEMS[i], f[i])["value_ok"] for i in base_ids])}
    for k in ("p1", "p2", "p3"):
        acc[k] = pct([score_one(PROBE[f"{i}#{k}"], o[f"{i}#{k}"])["value_ok"] for i in base_ids if f"{i}#{k}" in o])
    res["paraphrase"][name] = {**acc, "range": max(acc.values()) - min(acc.values()), "n": len(base_ids)}
    cm_ids = sorted({i.split("#")[0] for i in PROBE if "#cm" in i})
    cm = {"words (original)": pct([score_one(ITEMS[i], f[i])["value_ok"] for i in cm_ids])}
    for k, lab in (("cm-dec", "decimal + scale"), ("cm-dig", "digits + scale words"), ("cm-eng", "English words")):
        ids = [x for x in PROBE if x.endswith("#" + k)]
        cm[lab] = pct([score_one(PROBE[x], o[x])["value_ok"] for x in ids if x in o])
    res["codemix"][name] = cm
md += ["## Prompt paraphrases (1,200 core word items of the frontier subset)", "",
       "| model | original | p1 | p2 | p3 | range |", "|---|---|---|---|---|---|"]
md += [f"| {m} | {r['original']:.1f} | {r['p1']:.1f} | {r['p2']:.1f} | {r['p3']:.1f} | {r['range']:.1f} |" for m, r in res["paraphrase"].items()]
md += ["", "## Code-mixed Roman amounts (200 A3/A4 Roman items)", "",
       "| model | words (original) | decimal + scale | digits + scale words | English words |", "|---|---|---|---|---|"]
md += [f"| {m} | " + " | ".join(f"{v:.1f}" for v in r.values()) + " |" for m, r in res["codemix"].items()]
Path("results/v1/probe.md").write_text("\n".join(md) + "\n", encoding="utf-8")
Path("results/v1/probe.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print("\n".join(md))
