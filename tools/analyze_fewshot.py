"""Score the few-shot baseline (results/raw/fewshot/*/out_Qwen__Qwen3-8B.jsonl; items data/v1/fewshot/items_fewshot.jsonl,
built by tools/make_fewshot.py) on the 1,200 subset word items, next to Qwen3-8B plain (full v1 run), the +table fix
(results/raw/fixes) and the three adapters (results/raw/qlora) on the same items.
Writes results/v1/fewshot.md and results/v1/fewshot.json.

usage: PYTHONIOENCODING=utf-8 PYTHONPATH=src python3 tools/analyze_fewshot.py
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
FS = {json.loads(l)["id"].split("#")[0] for l in open("data/v1/fewshot/items_fewshot.jsonl", encoding="utf-8")}


def load(paths, suffix=None):
    out = {}
    for p in paths:
        for line in open(p, encoding="utf-8"):
            if not line.strip():
                continue
            d = json.loads(line)
            i = d["id"]
            if "#" in i:
                if suffix is None or not i.endswith("#" + suffix):
                    continue
                i = i.split("#")[0]
            out[i] = d.get("out", "")
    return out


def main():
    runs = {
        "Qwen3-8B": load(p for p in sorted(glob.glob("results/raw/v1full/*/out_Qwen__Qwen3-8B.jsonl")) if "__recheck" not in p),
        "+ table in prompt": load(sorted(glob.glob("results/raw/fixes/**/out_Qwen__Qwen3-8B.jsonl", recursive=True)), "table"),
        "+ 5 examples in prompt": load(sorted(glob.glob("results/raw/fewshot/*/out_Qwen__Qwen3-8B.jsonl")), "fewshot"),
        "+ adapter (ur+hi)": load(sorted(glob.glob("results/raw/qlora/*/out_qlora_urhi.jsonl"))),
        "+ adapter (all three, same size)": load(sorted(glob.glob("results/raw/qlora/*/out_qlora_allm.jsonl"))),
        "+ adapter (all three)": load(sorted(glob.glob("results/raw/qlora/*/out_qlora_all.jsonl"))),
    }
    js = {}
    for name, outs in runs.items():
        acc = defaultdict(lambda: [0, 0])
        for i in sorted(FS):
            it = ITEMS[i]
            ok = bool(i in outs and score_one(it, outs[i])["value_ok"])
            c, s = it["category"][:2], it["script"]
            for k in ("words", f"words {s}", f"cat {c}", f"cat {c} {s}"):
                acc[k][0] += ok
                acc[k][1] += 1
        js[name] = {k: {"acc": 100 * a / n, "k": a, "n": n} for k, (a, n) in acc.items()}
        js[name]["answered"] = sum(i in outs for i in FS)
    keys = sorted(k for k in js["Qwen3-8B"] if k != "answered")
    rep = ["# Few-shot baseline: Qwen3-8B with 5 solved same-category items in the prompt", "",
           f"{len(FS)} subset word items. Value accuracy (%) with 95% Wilson interval. Answered: "
           + ", ".join(f"{n} {js[n]['answered']}" for n in js), "",
           "| slice | " + " | ".join(js) + " |", "|---|" + "---|" * len(js)]
    for k in keys:
        cells = []
        for n in js:
            v = js[n].get(k)
            lo, hi = wilson(v["k"], v["n"])
            cells.append(f"{v['acc']:.1f} [{100*lo:.1f}, {100*hi:.1f}]")
        rep.append(f"| {k} | " + " | ".join(cells) + " |")
    open("results/v1/fewshot.md", "w", encoding="utf-8").write("\n".join(rep) + "\n")
    json.dump(js, open("results/v1/fewshot.json", "w", encoding="utf-8"), indent=1)
    print("\n".join(rep))


if __name__ == "__main__":
    main()
