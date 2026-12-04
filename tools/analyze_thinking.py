"""Score the thinking-mode subset runs (results/raw/thinking/*/out_*.jsonl) against the same models with thinking off.

Items: the 1,200 word items (A1, A4, T2, D1) of the frontier subset. Thinking runs use the Qwen3 recommended sampling
(T=0.6, top-p 0.95, top-k 20) with at most 3,072 new tokens; the answer is scored on the text after the last
`</think>`. A reply without `</think>` hit the token limit and counts as wrong (reported as "truncated").
The thinking-off answers come from the model's full v1 run (greedy, 128 new tokens) on the same items.
Writes results/v1/thinking.md, results/v1/thinking.json and paper-iclr/tables/thinking.tex.

usage: PYTHONIOENCODING=utf-8 PYTHONPATH=src python tools/analyze_thinking.py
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
WORD = sorted(i for i in SUB if i[:2] in ("A1", "A4", "T2", "D1"))
NAMES = {"Qwen/Qwen3-8B": "Qwen3 8B", "Qwen/Qwen3-4B": "Qwen3 4B", "Qwen/Qwen3-1.7B": "Qwen3 1.7B"}


def load(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except Exception:
            continue
        out[d["id"]] = d
    return out


def answer(text):
    """Text after the last </think>, or None when the reply never closed its thinking block."""
    if "</think>" not in text:
        return None
    return text.rsplit("</think>", 1)[1]


def full_run(model):
    res = {}
    for p in sorted(glob.glob(f"results/raw/v1full/*/out_{model.replace('/', '__')}.jsonl")):
        if "__recheck" in p:
            continue
        res.update({k: v["out"] for k, v in load(p).items()})
    return res


def main():
    runs = defaultdict(dict)
    for p in sorted(glob.glob("results/raw/thinking/*/out_*.jsonl")):
        part = load(p)
        model = next(iter(part.values()))["model"]
        dup = set(part) & set(runs[model])
        assert not dup, f"{model}: {len(dup)} items twice"
        runs[model].update(part)
    report = ["# Thinking mode on the 1,200 subset word items (A1, A4, T2, D1)", "",
              "Value accuracy (%) with 95% Wilson interval. `off` = the model's full-v1 answers (thinking disabled, greedy); "
              "`on` = thinking enabled (sampled, max 3,072 new tokens; truncated replies count as wrong).", ""]
    js, rows = {}, []
    for model, outs in sorted(runs.items()):
        off = full_run(model)
        ids = [i for i in WORD if i in outs]
        acc = defaultdict(lambda: [0, 0, 0, 0])   # on_ok, off_ok, n, truncated
        flips = [0, 0]   # off wrong -> on right, off right -> on wrong
        lens = []
        for i in ids:
            it = ITEMS[i]
            txt = outs[i]["out"]
            ans = answer(txt)
            on_ok = bool(ans is not None and score_one(it, ans)["value_ok"])
            off_ok = bool(i in off and score_one(it, off[i])["value_ok"])
            if "</think>" in txt:
                lens.append(len(txt.split("</think>")[0]))
            flips[0] += (not off_ok) and on_ok
            flips[1] += off_ok and (not on_ok)
            for key in ("all", it["category"][:2], it["script"]):
                a = acc[key]
                a[0] += on_ok
                a[1] += off_ok
                a[2] += 1
                a[3] += ans is None
        js[model] = {k: {"on": 100 * v[0] / v[2], "off": 100 * v[1] / v[2], "n": v[2], "truncated": v[3]} for k, v in acc.items()}
        js[model]["flips_fixed"], js[model]["flips_broken"] = flips
        js[model]["median_think_chars"] = sorted(lens)[len(lens) // 2] if lens else None
        report += [f"## {model} ({len(ids)} of {len(WORD)} items)", "", "| slice | off | on | truncated |", "|---|---|---|---|"]
        for sl in ("all", "A1", "A4", "T2", "D1", "ur", "rom", "hi"):
            on, offk, n, tr = acc[sl]
            if not n:
                continue
            lo, hi = wilson(on, n)
            lo2, hi2 = wilson(offk, n)
            report.append(f"| {sl} | {100*offk/n:.1f} [{100*lo2:.1f}, {100*hi2:.1f}] | {100*on/n:.1f} [{100*lo:.1f}, {100*hi:.1f}] | {tr} |")
        report.append(f"\nWrong without thinking but right with it: {flips[0]}; the reverse: {flips[1]}. "
                      f"Median thinking length: {js[model]['median_think_chars']} characters.\n")
        g = lambda k, c: js[model].get(k, {}).get(c)
        f = lambda v: "n/a" if v is None else f"{v:.1f}"
        rows.append(f"{NAMES.get(model, model)} & {f(g('all', 'off'))} & {f(g('all', 'on'))} & {f(g('rom', 'off'))} & {f(g('rom', 'on'))} & "
                    + " & ".join(f"{f(g(c, 'off'))}/{f(g(c, 'on'))}" for c in ("A1", "A4", "T2", "D1")) + f" & {acc['all'][3]} \\\\")
    open("results/v1/thinking.md", "w", encoding="utf-8").write("\n".join(report) + "\n")
    json.dump(js, open("results/v1/thinking.json", "w", encoding="utf-8"), indent=1)
    tex = ["\\begin{tabular}{@{}lrrrrrrrrr@{}}", "\\toprule",
           " & \\multicolumn{2}{c}{all four} & \\multicolumn{2}{c}{Roman} & \\multicolumn{4}{c}{by category, off/on} & \\\\",
           "Model & off & on & off & on & A1 & A4 & T2 & D1 & trunc. \\\\", "\\midrule", *rows, "\\bottomrule", "\\end{tabular}"]
    open("paper-iclr/tables/thinking.tex", "w", encoding="utf-8").write("\n".join(tex) + "\n")
    print("\n".join(report))


if __name__ == "__main__":
    main()
