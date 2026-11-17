"""The fixed validation sample: 507 items stratified by category x script,
drawn from build_full(seed=7, per_cat=250) with seed 42 (same as make_sheet.py)."""
import random
from collections import defaultdict

from stl.generate import build_full

QUOTA = {"ur": 15, "rom": 16, "hi": 8}  # per category -> 13 * 39 = 507


def validation_sample():
    items = build_full(seed=7, per_cat=250)
    rng = random.Random(42)
    by_cat = defaultdict(list)
    for it in items:
        by_cat[(it.category, it.script)].append(it)
    sample = []
    for (cat, sc), lst in sorted(by_cat.items()):
        sample += rng.sample(lst, QUOTA[sc])
    rng.shuffle(sample)
    return sample
