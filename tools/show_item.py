"""Show one benchmark item and, optionally, what models answered and how it was scored.

usage (from the paper folder):
    PYTHONIOENCODING=utf-8 PYTHONPATH=src uv run python tools/show_item.py ITEMS.jsonl ITEM_ID [OUTPUT.jsonl ...]
example:
    ... tools/show_item.py data/killtest.jsonl A4-000-rom results/raw/v1/out_Qwen__Qwen3-8B.jsonl
"""
import gzip
import json
import sys

sys.path.insert(0, "src")
from stl.score import score_one  # noqa: E402

items_path, iid, outs = sys.argv[1], sys.argv[2], sys.argv[3:]
op = gzip.open if items_path.endswith(".gz") else open
it = next((json.loads(l) for l in op(items_path, "rt", encoding="utf-8") if f'"id": "{iid}"' in l), None)
if not it:
    sys.exit(f"{iid} not in {items_path}")
print(f"id        : {it['id']}   ({it['category']}, script {it['script']})")
print(f"today     : {it['ref_date']}")
print(f"request   : {it['user']}")
print(f"quantity  : {it['meta'].get('quantity')}")
print(f"gold      : {it['gold']['name']}  {it['target_field']} = {it['gold']['arguments'][it['target_field']]}")
for p in outs:
    o = next((json.loads(l) for l in open(p, encoding="utf-8") if f'"id": "{iid}"' in l), None)
    if not o:
        print(f"\n{p}: no answer for this id")
        continue
    s = score_one(it, o["out"])
    print(f"\nmodel     : {o['model']}  ({p})")
    print(f"raw answer: {o['out'][:300]}")
    print(f"scorer    : read {it['target_field']} = {s['pred']!r} -> {'CORRECT' if s['value_ok'] else 'WRONG'}")
