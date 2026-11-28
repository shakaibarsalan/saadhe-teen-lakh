"""Build the items for the few-shot baseline (coordinator 28 Nov: does in-context demonstration do what the adapter does?).

Items: the 1,200 frontier-subset word items (A1, A4, T2, D1; 300 each), as in tools/make_fixes.py.
Condition #fewshot: the system prompt ends with five solved items of the same category and script, drawn from the
adapter's three-script training pool (data/v1/qlora/train_all.jsonl: fresh generator seed, none of the nine held-out
numerals, no request that occurs in v1 with the same answer). Each example keeps its own "today" (relative dates in
its answer follow that day); the block ends by restating the test item's day. The same place in the prompt as the
#table fix. Examples are sampled per item with a fixed seed (random.Random("fewshot-" + item id)).

usage: python3 tools/make_fewshot.py   ->  data/v1/fewshot/items_fewshot.jsonl (+ stats_fewshot.json)
"""
import gzip
import json
import os
import random
import re
from collections import defaultdict

CATS = ("A1", "A4", "T2", "D1")
K = 5
TODAY = re.compile(r"Today is ([A-Za-z]+, \d{4}-\d{2}-\d{2})\.")


def main():
    items = {}
    for line in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8"):
        it = json.loads(line)
        items[it["id"]] = it
    subset = [l.strip() for l in open("data/v1/frontier_subset_ids.txt", encoding="utf-8") if l.strip()]
    sel = [items[i] for i in subset if i[:2] in CATS]
    pool = defaultdict(list)
    for line in open("data/v1/qlora/train_all.jsonl", encoding="utf-8"):
        r = json.loads(line)
        pool[(r["category"][:2], r["script"])].append(r)
    out, used = [], set()
    for it in sel:
        cands = pool[(it["id"][:2], it["script"])]
        ex = random.Random("fewshot-" + it["id"]).sample(cands, K)
        today = TODAY.search(it["system"]).group(1)
        lines = [f"Here are {K} solved requests of the same kind. Each was made on its own day; dates in its answer follow that day."]
        for n, e in enumerate(ex, 1):
            lines += ["", f"Example {n}. Today is {TODAY.search(e['system']).group(1)}.", f"Request: {e['user']}", f"Answer: {e['target']}"]
        lines += ["", f"Now answer the user's request. Today is {today}."]
        out.append({**it, "id": it["id"] + "#fewshot", "system": it["system"] + "\n\n" + "\n".join(lines),
                    "fewshot_ids": [e["id"] for e in ex]})
        used.update(e["id"] for e in ex)
    os.makedirs("data/v1/fewshot", exist_ok=True)
    with open("data/v1/fewshot/items_fewshot.jsonl", "w", encoding="utf-8") as fo:
        for it in out:
            fo.write(json.dumps(it, ensure_ascii=False) + "\n")
    lens = [len(it["system"]) + len(it["user"]) for it in out]
    stats = {"items": len(out), "k": K, "pool": "data/v1/qlora/train_all.jsonl", "distinct examples used": len(used),
             "prompt chars mean": round(sum(lens) / len(lens)), "prompt chars max": max(lens),
             "pool sizes": {f"{c} {s}": len(v) for (c, s), v in sorted(pool.items()) if c in CATS}}
    json.dump(stats, open("data/v1/fewshot/stats_fewshot.json", "w"), indent=1)
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
