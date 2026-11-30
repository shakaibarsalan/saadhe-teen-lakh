"""Code-mixed probe (reviewer W5): Roman Urdu money requests whose amount is written the way many Pakistani users
actually type it, instead of all-Hindustani number words. Same requests, same gold; only the quantity changes.

From 100 Roman A3 (lakh/crore) and 100 Roman A4 (fraction x scale) items of v1 (fixed seed), three forms each:
  #cm-dec  decimal + scale word        "8.75 lakh rupay", "13.84 crore rupay"
  #cm-dig  digits + scale words         "8 lakh 75 hazaar rupay"
  #cm-eng  English words, Indian scales "eight lakh seventy five thousand rupay"
The original word form is the item itself (scored from the full-benchmark runs).

usage: PYTHONPATH=src python3 tools/make_codemix.py  ->  data/v1/codemix/items_codemix.jsonl
"""
import gzip
import json
import os
import random

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def eng99(n):
    return ONES[n] if n < 20 else TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])


def parts(v):
    cr, v = divmod(v, 10_000_000)
    lk, v = divmod(v, 100_000)
    th, v = divmod(v, 1000)
    hu, v = divmod(v, 100)
    return [(cr, "crore", "crore"), (lk, "lakh", "lakh"), (th, "hazaar", "thousand"), (hu, "sau", "hundred"), (v, "", "")]


def dig_form(v):
    return " ".join(f"{n} {r}".strip() for n, r, _ in parts(v) if n)


def eng_form(v):
    out = []
    for n, _, e in parts(v):
        if n:
            out.append((eng99(n) if n < 100 else str(n)) + (" " + e if e else ""))
    return " ".join(out)


def dec_form(v):
    for scale, word in ((10_000_000, "crore"), (100_000, "lakh")):
        if v >= scale and (v * 100) % scale == 0:
            x = v / scale
            return (f"{x:.2f}".rstrip("0").rstrip(".")) + " " + word
    return None


items = [json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")]
rng = random.Random(20261201)
out = []
for cat in ("A3_lakh_crore", "A4_frac_scale"):
    pool = sorted((it for it in items if it["category"] == cat and it["script"] == "rom"), key=lambda x: x["id"])
    for it in rng.sample(pool, 100):
        q = it["meta"]["quantity"]
        assert q in it["user"], it["id"]
        v = it["gold"]["arguments"]["amount"]
        cur = q.split()[-1]   # rupay / rupees / rupaye
        forms = {"cm-dec": dec_form(v), "cm-dig": dig_form(v), "cm-eng": eng_form(v)}
        for k, f in forms.items():
            if f is None:
                continue
            out.append({**it, "id": f"{it['id']}#{k}", "user": it["user"].replace(q, f"{f} {cur}"),
                        "meta": {**it["meta"], "quantity": f"{f} {cur}", "codemix": k}})
os.makedirs("data/v1/codemix", exist_ok=True)
with open("data/v1/codemix/items_codemix.jsonl", "w", encoding="utf-8") as fh:
    for x in out:
        fh.write(json.dumps(x, ensure_ascii=False) + "\n")
print(len(out), "items")
for x in out[:3] + out[-3:]:
    print(" ", x["id"], "|", x["user"], "|", x["gold"]["arguments"]["amount"])
