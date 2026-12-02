"""Build the item files for the GPU queue of Sat 5 Dec 2026 (round-3 reviewers; queue and estimates in ../COMPUTE.md).
Every file is built from the frontier subset (data/v1/frontier_subset_ids.txt) so results pair item by item with
the runs already in the paper. Gold and target field never change; the id gets a suffix per condition.

  twins.jsonl   #twin  matched digit twins of all nine numeric word categories (A1-A6, T1-T3; 300 each): the
                       in-vocabulary normaliser of tools/make_fixes.py rewrites the number words as plain digits
                       (no comma grouping; clock times keep their day-part word, as in T0)
  rows.jsonl    #rows  the 1,200 core items (A1, A4, T2, D1) with a reference table that lists only the numerals
                       of the request (rules unchanged): does a short table fix numerals where the full one did not?
                       (reviewers A, B, C: lookup vs retrieval from a long prompt)
  nemo.jsonl    #nemo  the Devanagari items of the nine numeric word categories with the user text replaced by
                       NeMo's Hindi ITN output (results/raw/itn_nemo): the end-to-end normaliser pipeline
  native.jsonl  #tools the 1,200 core items for the model's native tool-calling template: "system_native" (the
                       same instructions without the inline tool list) and "tools" (OpenAI-style schemas)
  core.jsonl           the 1,200 core items unchanged (for the sampled thinking-off runs, runner FMT "sample:SEED")

usage: PYTHONPATH=src uv run python tools/make_saturday.py  ->  kaggle/saturday/items/*.jsonl + stats.json
"""
import gzip
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from stl import templates as T  # noqa: E402
from stl.lexicon import WORD as W  # noqa: E402

spec = importlib.util.spec_from_file_location("mf", ROOT / "tools/make_fixes.py")
mf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mf)

OUT = ROOT / "kaggle/saturday/items"
ITEMS = {json.loads(l)["id"]: json.loads(l) for l in gzip.open(ROOT / "data/v1/items.jsonl.gz", "rt", encoding="utf-8")}
SUB = [l.strip() for l in open(ROOT / "data/v1/frontier_subset_ids.txt", encoding="utf-8") if l.strip()]
NUMERIC = ("A1", "A2", "A3", "A4", "A5", "A6", "T1", "T2", "T3")
CORE = ("A1", "A4", "T2", "D1")


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    return len(rows)


def short_table(it):
    """The full reference table of tools/make_fixes.py, with the Numbers line cut to the request's own numerals."""
    s = it["script"]
    full = mf.table(s)
    _, toks = mf.lex_tokens(it["user"])
    nums = sorted({k for k, _, _ in toks if isinstance(k, int) and not isinstance(k, bool)})
    line = "Numbers: " + ("; ".join(f"{n} = {mf.f(n, s, s == 'rom')}" for n in nums) if nums else "(none in this request)") + "."
    return "\n".join(line if l.startswith("Numbers:") else l for l in full.split("\n")), len(nums)


def native_system(it):
    """The item's system prompt without the inline tool list and JSON-format instruction (the template adds tools)."""
    ref = it["system"]
    head = ref.split("You can call exactly one of these tools:")[0].strip()
    return (head + " Use one of the available tools to carry out the user's request. "
            "Amounts and counts must be plain integers, dates YYYY-MM-DD, times 24-hour HH:MM.")


def digit_twin(it):
    q, s = (it["meta"].get("quantity") or "").strip(), it["script"]
    if not q or it["user"].count(q) != 1:
        return None
    gold = it["gold"]["arguments"][it["target_field"]]
    words = q.split()
    if it["target_field"] == "time":
        h, m = map(int, gold.split(":"))
        new = f"{words[0]} {h - 12 if h > 12 else h}:{m:02d} {W['baje'][s][0]}"
    else:
        cur = words[-1] if words[-1].lower() in {x.lower() for x in W["rupay"][s]} else ""
        new = f"{gold} {cur}".strip()
    return it["user"].replace(q, new)


def main():
    stats = {}
    sub = [ITEMS[i] for i in SUB]
    # twins: the quantity phrase (meta.quantity) is replaced by the gold value in plain digits; amounts keep their
    # currency word, clock times keep their day-part word and take the T0 format ("shaam 6:45 baje")
    rows, miss = [], Counter()
    for it in sub:
        c = it["category"][:2]
        if c not in NUMERIC:
            continue
        twin = digit_twin(it)
        if twin is None:
            miss[c] += 1
            continue
        rows.append({**it, "id": it["id"] + "#twin", "user": twin})
    stats["twins"] = {"n": write("twins.jsonl", rows), "not_rewritten": dict(miss),
                      "by_cat": dict(Counter(r["id"][:2] for r in rows))}
    # short (oracle-rows) table
    rows, nn = [], []
    for it in sub:
        if it["category"][:2] in CORE:
            sys_t, k = short_table(it)
            nn.append(k)
            rows.append({**it, "id": it["id"] + "#rows", "system": it["system"] + "\n\n" + sys_t})
    stats["rows"] = {"n": write("rows.jsonl", rows), "numerals_listed_mean": sum(nn) / len(nn)}
    # NeMo end to end (Devanagari only)
    nemo_p = ROOT / "results/raw/itn_nemo/out_nemo_itn_hi.jsonl"
    nemo = {json.loads(l)["id"]: json.loads(l)["itn"] for l in open(nemo_p, encoding="utf-8")}
    rows = [{**it, "id": it["id"] + "#nemo", "user": nemo[it["id"]]} for it in sub
            if it["script"] == "hi" and it["category"][:2] in NUMERIC and it["id"] in nemo]
    stats["nemo"] = {"n": write("nemo.jsonl", rows), "by_cat": dict(Counter(r["id"][:2] for r in rows))}
    # native tool calling
    tools = [{"type": "function", "function": t} for t in T.TOOLS]
    rows = [{**it, "id": it["id"] + "#tools", "system_native": native_system(it), "tools": tools}
            for it in sub if it["category"][:2] in CORE]
    stats["native"] = {"n": write("native.jsonl", rows)}
    rows = [it for it in sub if it["category"][:2] in CORE]
    stats["core"] = {"n": write("core.jsonl", rows)}
    (OUT / "stats.json").write_text(json.dumps(stats, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
