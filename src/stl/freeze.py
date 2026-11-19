"""Freeze benchmark v1: data/v1/items.jsonl + MANIFEST.json.

Items touched by the native speaker's pending short list are tagged
`pending_native` so they can be excluded from headline numbers and patched
alone later (generation is stable: only these items can change).

usage: PYTHONPATH=src python -m stl.freeze
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import subprocess
from dataclasses import asdict

from .generate import build_full
from .lexicon import NUM

# items the judges disputed and the short list asks him about (gold check)
GOLD_DISPUTE = {"A2-0116-rom", "A5-0045-rom"}
# Urdu main spellings he is asked to choose (both are CLDR/attested; surface only)
UR_PENDING = {NUM[n]["ur"][0] for n in (53, 63, 75, 77, 78, 79, 91)}
# Roman spellings he is asked keep/drop (surface only)
ROM_PENDING = {"chay", "no", "saath"}


def tag(it) -> list[str]:
    tags = []
    if it.id in GOLD_DISPUTE:
        tags.append("gold_dispute")
    words = (it.meta.get("quantity") or "").split()
    if it.script == "ur" and any(w in UR_PENDING for w in words):
        tags.append("ur_spelling")
    if it.script == "rom" and any(w.lower() in ROM_PENDING for w in words):
        tags.append("rom_spelling")
    return tags


def main():
    items = build_full(seed=7, per_cat=250)
    os.makedirs("data/v1", exist_ok=True)
    path = "data/v1/items.jsonl"
    cnt = collections.Counter()
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for it in items:
            d = asdict(it)
            d["pending_native"] = tag(it)
            for t in d["pending_native"]:
                cnt[t] += 1
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    sha = hashlib.sha256(open(path, "rb").read()).hexdigest()
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    cats = collections.Counter(it.category for it in items)
    manifest = {
        "version": "v1-provisional",
        "frozen": "2026-11-19",
        "generator_commit": commit,
        "seed": 7, "per_category_pairs": 250,
        "n_items": len(items), "categories": dict(sorted(cats.items())),
        "sha256": sha,
        "pending_native": dict(cnt),
        "note": ("Provisional: the native speaker's 13-row short list is pending. "
                 "'gold_dispute' items are excluded from headline numbers; 'ur_spelling'/'rom_spelling' "
                 "items may switch to another attested spelling (gold unchanged) and are reported with a sensitivity check."),
    }
    json.dump(manifest, open("data/v1/MANIFEST.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(manifest, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
