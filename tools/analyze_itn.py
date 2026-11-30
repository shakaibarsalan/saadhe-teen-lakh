"""Score inverse text normalisers on the Devanagari items (reviewer W4): is the gold value recoverable from the
normalised text? Compares the off-the-shelf NeMo Hindi ITN (run on Kaggle, kaggle/build_itn_kernel.py) with the
paper's own lexicon normaliser (tools/make_fixes.py itn(); shares the benchmark lexicon, an in-vocabulary bound).

Recoverable = amount/count: the gold number appears in the output as digits (Latin or Devanagari, any grouping);
time: an H:MM in the output equals the gold time on the 12-hour clock (the day-part word stays in the text, so
12 -> 24 h is left to the model, as in the digit controls). Deixis (D0/D1) has no digit form and is excluded.

usage: PYTHONPATH=src uv run python tools/analyze_itn.py  ->  results/v1/itn.md + itn.json
"""
import collections
import gzip
import importlib.util
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "src")
ITEMS = {json.loads(l)["id"]: json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")}
spec = importlib.util.spec_from_file_location("mf", "tools/make_fixes.py")
mf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mf)
DEV = str.maketrans("०१२३४५६७८९", "0123456789")


def recoverable(it, text):
    text = text.translate(DEV)
    f = it["target_field"]
    g = it["gold"]["arguments"][f]
    if f in ("amount", "count"):
        nums = {int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", text) if x.replace(",", "").isdigit()}
        return g in nums
    if f == "time":
        gh, gm = map(int, g.split(":"))
        for h, m in re.findall(r"(\d{1,2})[:.](\d{2})", text):
            if int(m) == gm and int(h) % 12 == gh % 12:
                return True
        return False
    return None


rows = collections.defaultdict(dict)
nemo_path = Path("results/raw/itn_nemo/out_nemo_itn_hi.jsonl")
nemo = {json.loads(l)["id"]: json.loads(l)["itn"] for l in open(nemo_path, encoding="utf-8")} if nemo_path.exists() else {}
ids = [i for i, it in ITEMS.items() if it["script"] == "hi" and not it["category"].startswith(("D0", "D1"))]
for i in ids:
    it = ITEMS[i]
    try:
        own = mf.itn(it["user"])[0]
    except Exception:
        own = it["user"]
    rows[it["category"]].setdefault("own", []).append(recoverable(it, own))
    if i in nemo:
        rows[it["category"]].setdefault("nemo", []).append(recoverable(it, nemo[i]))
        rows[it["category"]].setdefault("nemo_unchanged", []).append(nemo[i].strip() == it["user"].strip())

pct = lambda xs: 100.0 * sum(xs) / len(xs) if xs else float("nan")
res = {"n_items": len(ids), "n_nemo": len(nemo), "by_cat": {}}
md = ["# Inverse text normalisers on the Devanagari items", "",
      f"Items: {len(ids)} (all Devanagari items except deixis). NeMo outputs: {len(nemo)}.", "",
      "| category | n | our lexicon normaliser | NeMo Hindi ITN | NeMo left the text unchanged |", "|---|---|---|---|---|"]
for c in sorted(rows):
    r = rows[c]
    res["by_cat"][c] = {"n": len(r["own"]), "own": pct(r["own"]), "nemo": pct(r.get("nemo", [])), "nemo_unchanged": pct(r.get("nemo_unchanged", []))}
    v = res["by_cat"][c]
    md.append(f"| {c} | {v['n']} | {v['own']:.1f} | {v['nemo']:.1f} | {v['nemo_unchanged']:.1f} |")
word = [c for c in rows if not c.startswith(("A0", "T0"))]
core = [c for c in word if c[:2] in ("A1", "A4", "T2")]
for name, cs in (("word", word), ("core", core), ("digits", [c for c in rows if c.startswith(("A0", "T0"))])):
    res[name] = {"own": pct([x for c in cs for x in rows[c]["own"]]),
                 "nemo": pct([x for c in cs for x in rows[c].get("nemo", [])])}
    md.append(f"| **{name}** | {sum(len(rows[c]['own']) for c in cs)} | {res[name]['own']:.1f} | {res[name]['nemo']:.1f} | |")
import re as _re
verb = [i for i in nemo if _re.search(r"(^|\s)दो(\s|$|[,।])", ITEMS[i]["user"])]
hit = [i for i in verb if _re.search(r"(कर|भेज|लगा|दिला|दे)\s*२", nemo[i])]
res["verb_do"] = {"n": len(verb), "rewritten": len(hit), "pct": 100.0 * len(hit) / len(verb) if verb else float("nan")}
md += ["", f"NeMo rewrites the imperative दो ('give') as the digit २ in {len(hit)} of the {len(verb)} requests that contain it."]
Path("results/v1/itn.md").write_text("\n".join(md) + "\n", encoding="utf-8")
Path("results/v1/itn.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print("\n".join(md))
