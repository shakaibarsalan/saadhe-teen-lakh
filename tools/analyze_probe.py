"""Probe set results (kaggle stl-probe-q8 on acct 4, offline Qwen3-8B from Kaggle Models): prompt-paraphrase robustness
(reviewer W8) and code-mixed Roman amounts (reviewer W5). Every comparison is within the same run: #p0 is the original
prompt and #cm-word the original all-word amount, rerun next to the variants.

usage: PYTHONPATH=src python3 tools/analyze_probe.py  ->  results/v1/probe.md + probe.json
"""
import collections
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
from stl.score import score_one  # noqa: E402

PROBE = {json.loads(l)["id"]: json.loads(l) for l in open("data/v1/probe/items_probe_offline.jsonl", encoding="utf-8")}


def load(paths):
    out = collections.defaultdict(dict)
    for p in paths:
        for l in open(p, encoding="utf-8"):
            if l.strip():
                o = json.loads(l)
                out[o["model"]][o["id"]] = o["out"]
    return out


runs = load(sorted(glob.glob("results/raw/stl-probe/out_*.jsonl") + glob.glob("results/raw/r3/stl-r3-probe/out_*.jsonl")))
# The round-3 probe (stl-r3-probe) left out #p0 and #cm-word, whose text, system prompt and gold are identical to
# the v1 item. For those two the baseline is the model's full-v1 answer (greedy, thinking off), as in analyze_r3.py.
FROM_V1 = set()
for mid, o in runs.items():
    v1 = {}
    for p in sorted(glob.glob(f"results/raw/v1full/*/out_{mid.replace('/', '__')}.jsonl")):
        if "__recheck" not in p:
            for l in open(p, encoding="utf-8"):
                if l.strip():
                    d = json.loads(l)
                    v1[d["id"]] = d["out"]
    for i in PROBE:
        if i.endswith(("#p0", "#cm-word")) and i not in o and i.split("#")[0] in v1:
            o[i] = v1[i.split("#")[0]]
            FROM_V1.add(mid)

pct = lambda v: 100.0 * sum(v) / len(v) if v else float("nan")
res = {"paraphrase": {}, "codemix": {}}
for mid, o in runs.items():
    name = ("Qwen3-4B" if "4b" in mid.lower() else "Qwen3-8B") if "qwen" in mid.lower() else mid
    acc = {}
    for k in ("p0", "p1", "p2", "p3"):
        ids = [i for i in PROBE if i.endswith("#" + k) and i in o]
        acc[k] = pct([score_one(PROBE[i], o[i])["value_ok"] for i in ids])
    res["paraphrase"][name] = {**acc, "range": max(acc.values()) - min(acc.values()),
                               "n": sum(1 for i in PROBE if i.endswith("#p0"))}
    cm = {}
    for k, lab in (("cm-word", "words (original)"), ("cm-dec", "decimal + scale"), ("cm-dig", "digits + scale words"), ("cm-eng", "English words")):
        ids = [i for i in PROBE if i.endswith("#" + k) and i in o]
        cm[lab] = pct([score_one(PROBE[i], o[i])["value_ok"] for i in ids])
        cm[lab + " n"] = len(ids)
    res["codemix"][name] = cm
md = ["# Probe set: prompt paraphrases and code-mixed amounts", "",
      ("p0 and words (original) are the model's full-v1 answers (same items, greedy, thinking off) for: "
       + ", ".join(sorted(FROM_V1)) + "." if FROM_V1 else "All columns come from the same run."), "",
      "## Prompt paraphrases (1,200 core word items of the frontier subset)", "",
      "| model | original (p0) | p1 | p2 | p3 | range |", "|---|---|---|---|---|---|"]
md += [f"| {m} | {r['p0']:.1f} | {r['p1']:.1f} | {r['p2']:.1f} | {r['p3']:.1f} | {r['range']:.1f} |" for m, r in res["paraphrase"].items()]
md += ["", "## Code-mixed Roman amounts (200 A3/A4 Roman items)", "",
       "| model | words (original) | decimal + scale | digits + scale words | English words |", "|---|---|---|---|---|"]
for m, r in res["codemix"].items():
    md.append(f"| {m} | " + " | ".join(f"{r[k]:.1f} (n={r[k + ' n']})" for k in ("words (original)", "decimal + scale", "digits + scale words", "English words")) + " |")
Path("results/v1/probe.md").write_text("\n".join(md) + "\n", encoding="utf-8")
Path("results/v1/probe.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print("\n".join(md))
