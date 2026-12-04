"""Train/test overlap of the adapters (round-2 reviewers A, B, C: "the same quantity phrase is almost certainly in
training"). For every evaluated word item, is its quantity phrase (the number words, e.g. "paune do lakh rupay", or the
clock / day phrase) contained in any training request of the same script? Accuracy of each adapter on test items whose
phrase was seen vs unseen, and whether the gold VALUE (amount, count or clock time) occurs among the training targets.

usage: PYTHONPATH=src python3 tools/analyze_overlap.py  ->  results/v1/overlap.md + overlap.json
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
WORD = ("A1", "A2", "A3", "A4", "A5", "A6", "T1", "T2", "T3", "D1")
RUNS = {"all three": ("data/v1/qlora/train_all.jsonl", "results/raw/qlora/stl-qlora-all/out_qlora_all.jsonl"),
        "ur+hi": ("data/v1/qlora/train_urhi.jsonl", "results/raw/qlora/stl-qlora-q8/out_qlora_urhi.jsonl")}


def phrase(it):
    q = (it["meta"].get("quantity") or "").strip()
    return " ".join(q.split()).lower()


res = {}
md = ["# Adapter train/test overlap", ""]
for name, (train_p, out_p) in RUNS.items():
    train = [json.loads(l) for l in open(train_p, encoding="utf-8")]
    by_script = collections.defaultdict(list)
    vals = collections.defaultdict(set)
    for t in train:
        by_script[t["script"]].append(" ".join(t["user"].split()).lower())
        tg = json.loads(t["target"]) if isinstance(t["target"], str) else t["target"]
        for k, v in (tg.get("arguments") or {}).items():
            vals[(t["category"][:2], k)].add(str(v))
    out = {json.loads(l)["id"]: json.loads(l)["out"] for l in open(out_p, encoding="utf-8")}
    rows = collections.defaultdict(lambda: {"seen": [], "unseen": [], "value_seen": [], "value_unseen": []})
    for i, o in out.items():
        it = ITEMS.get(i)
        if not it or it["category"][:2] not in WORD:
            continue
        ph = phrase(it)
        if not ph:
            continue
        seen = any(ph in u for u in by_script[it["script"]])
        ok = score_one(it, o)["value_ok"]
        c = it["category"][:2]
        rows[c]["seen" if seen else "unseen"].append(ok)
        f = it["target_field"]
        vseen = str(it["gold"]["arguments"][f]) in vals[(c, f)] if f != "date" else None
        if vseen is not None:
            rows[c]["value_seen" if vseen else "value_unseen"].append(ok)
    pct = lambda v: 100.0 * sum(v) / len(v) if v else float("nan")
    r = {c: {k: {"n": len(v), "acc": pct(v)} for k, v in d.items()} for c, d in sorted(rows.items())}
    allseen = [x for d in rows.values() for x in d["seen"]]
    allun = [x for d in rows.values() for x in d["unseen"]]
    r["all"] = {"seen": {"n": len(allseen), "acc": pct(allseen)}, "unseen": {"n": len(allun), "acc": pct(allun)}}
    res[name] = r
    md += [f"## adapter: {name}", "",
           "| category | phrase seen: n | acc | phrase unseen: n | acc | value seen: n | acc | value unseen: n | acc |",
           "|---|---|---|---|---|---|---|---|---|"]
    for c, d in r.items():
        cell = lambda k: (f"{d[k]['n']} | {d[k]['acc']:.1f}" if k in d and d[k]["n"] else "0 | -")
        md.append(f"| {c} | {cell('seen')} | {cell('unseen')} | {cell('value_seen')} | {cell('value_unseen')} |")
    md.append("")
o = res["all three"]
rows = []
for c in ("A1", "A2", "A3", "A4", "A5", "A6", "T1", "T2", "T3", "D1"):
    d = o[c]
    cell = lambda k: (f"{d[k]['acc']:.1f} ({d[k]['n']})" if k in d and d[k]["n"] else "n/a")
    rows.append(f"{c} & {cell('seen')} & {cell('unseen')}\\\\")
rows += ["\\midrule", f"all & {o['all']['seen']['acc']:.1f} ({o['all']['seen']['n']}) & {o['all']['unseen']['acc']:.1f} ({o['all']['unseen']['n']})\\\\"]
Path("paper-iclr/tables/overlap.tex").write_text("\\begin{tabular}{@{}lrr@{}}\n\\toprule\nCategory & phrase seen & phrase unseen\\\\\n\\midrule\n"
                                                 + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n", encoding="utf-8")
Path("results/v1/overlap.md").write_text("\n".join(md) + "\n", encoding="utf-8")
Path("results/v1/overlap.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print("\n".join(md))
