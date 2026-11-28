"""Training and evaluation items for the QLoRA experiment (Qwen3-8B, one adapter).

Training: freshly generated items (build_full with seed 2027, 130 paired specifications per category), Urdu and
Devanagari only (Roman is held out as an unseen script), with every item that contains a held-out numeral removed
(HELD: the nine numerals 31-99, not a multiple of 10, with n mod 7 = 3), and with every item whose request text
occurs in v1 with the same gold value removed, so no v1 request is trained on together with its answer (a deixis
request may recur with another reference date, i.e. another answer). Target = the gold tool call as JSON.

Evaluation: the 3,900-item frontier subset plus all other v1 A1 items (so the held-out numerals have enough items).

Writes data/v1/qlora/train_urhi.jsonl, kaggle/build/specs/qlora_eval_items.jsonl and data/v1/qlora/stats.json.
usage: PYTHONPATH=src python tools/make_qlora_data.py [--with-roman]
--with-roman: the same items plus the Roman ones (data/v1/qlora/train_all.jsonl, stats_all.json); the ur+hi file is untouched.
--matched: after --with-roman, draw a size-matched control from train_all.jsonl: exactly as many items as train_urhi.jsonl
(so the same number of optimizer steps), stratified by category x script, fixed seed (data/v1/qlora/train_allm.jsonl).
--heldout-templates: like --matched, but first remove every item built from one held-out sentence template per tool
(HELD_TPL), so evaluation items can be split into seen and unseen templates (data/v1/qlora/train_tplm.jsonl).
"""
import collections
import gzip
import json
import os
import sys

sys.path.insert(0, "src")
from stl.generate import build_full  # noqa: E402

SEED, PER_CAT = 2027, 130
HELD_TPL = ["send4", "tix2", "rem2", "cal2"]   # one sentence template per tool (4 of 14)
HELD = sorted(n for n in range(31, 100) if n % 10 and n % 7 == 3)   # 31 38 45 52 59 66 73 87 94


def numerals(meta):
    """Every number 1-99 that is spoken as a word in the item (from the specification, not from text)."""
    out = set()
    for kind, v in meta.get("spec") or []:
        if kind == "num":
            out.add(int(v))
    if meta.get("minute") and not meta.get("digits"):
        out.add(int(meta["minute"]))
    return out


def matched(drop_tpl=False):
    import random
    allt = [json.loads(l) for l in open("data/v1/qlora/train_all.jsonl", encoding="utf-8")]
    if drop_tpl:   # the generator is deterministic: rebuild it to recover each training item's template
        tpl = {"tr-" + it.id: it.meta["template"] for it in build_full(seed=SEED, per_cat=PER_CAT)}
        allt = [t for t in allt if tpl[t["id"]] not in HELD_TPL]
    n = sum(1 for _ in open("data/v1/qlora/train_urhi.jsonl", encoding="utf-8"))
    groups = collections.defaultdict(list)
    for t in allt:
        groups[(t["category"], t["script"])].append(t)
    quota = {g: len(v) * n / len(allt) for g, v in groups.items()}
    take = {g: int(q) for g, q in quota.items()}
    for g in sorted(quota, key=lambda g: -(quota[g] - take[g]))[: n - sum(take.values())]:   # largest remainders
        take[g] += 1
    rng = random.Random(2027)
    keep = set()
    for g in sorted(groups):
        keep |= {t["id"] for t in rng.sample(groups[g], take[g])}
    out = [t for t in allt if t["id"] in keep]   # original order kept
    assert len(out) == n
    name = "tplm" if drop_tpl else "allm"
    with open(f"data/v1/qlora/train_{name}.jsonl", "w", encoding="utf-8") as f:
        for t in out:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    st = {"source": "train_all.jsonl" + (f" minus templates {HELD_TPL}" if drop_tpl else ""), "pool": len(allt), "train": n, **{f"train {k}": v for k, v in sorted(collections.Counter(t["script"] for t in out).items())},
          **{f"train {k}": v for k, v in sorted(collections.Counter(t["category"][:2] for t in out).items())}}
    json.dump(st, open(f"data/v1/qlora/stats_{name}.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps(st, indent=1))


def main():
    if "--matched" in sys.argv or "--heldout-templates" in sys.argv:
        return matched(drop_tpl="--heldout-templates" in sys.argv)
    with_rom = "--with-roman" in sys.argv
    v1 = [json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")]
    key = lambda it: (it["user"], json.dumps(it["gold"]["arguments"][it["target_field"]]))   # noqa: E731
    v1_keys = {key(it) for it in v1}
    gen = [it.__dict__ for it in build_full(seed=SEED, per_cat=PER_CAT)]
    st = collections.Counter()
    train = []
    for it in gen:
        st["generated"] += 1
        if it["script"] == "rom" and not with_rom:
            st["dropped: Roman"] += 1
            continue
        if numerals(it["meta"]) & set(HELD):
            st["dropped: held-out numeral"] += 1
            continue
        if key(it) in v1_keys:
            st["dropped: same request and value in v1"] += 1
            continue
        train.append({"id": "tr-" + it["id"], "category": it["category"], "script": it["script"], "system": it["system"],
                      "user": it["user"], "target": json.dumps(it["gold"], ensure_ascii=False)})
    st["train"] = len(train)
    st.update({f"train {c[:2]}": n for c, n in collections.Counter(t["category"] for t in train).items()})

    sub = set(open("data/v1/frontier_subset_ids.txt").read().split())
    ev = [it for it in v1 if it["id"] in sub or it["category"].startswith("A1")]
    st["eval"] = len(ev)
    st["eval A1"] = sum(it["category"].startswith("A1") for it in ev)
    st["eval A1 held-out numeral"] = sum(it["category"].startswith("A1") and bool(numerals(it["meta"]) & set(HELD)) for it in ev)

    os.makedirs("data/v1/qlora", exist_ok=True)
    name = "all" if with_rom else "urhi"
    with open(f"data/v1/qlora/train_{name}.jsonl", "w", encoding="utf-8") as f:
        for t in train:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    with open("kaggle/build/specs/qlora_eval_items.jsonl", "w", encoding="utf-8") as f:
        for it in ev:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    json.dump({"seed": SEED, "per_cat": PER_CAT, "held_out_numerals": HELD, **st},
              open("data/v1/qlora/stats_all.json" if with_rom else "data/v1/qlora/stats.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps({"held_out_numerals": HELD, **st}, indent=1))


if __name__ == "__main__":
    main()
