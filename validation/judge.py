"""Model cross-check of the lexicon and of the 507-item validation sample.

Judges never see the gold value for items: they work out the meaning blind,
and we compare afterwards. Keys come from the environment only.

usage: python validation/judge.py <task: items|lexicon> <provider> <model> <effort> [--ids file]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import threading
import time
import hashlib
import urllib.error
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, "api")
sys.path.insert(0, "src")
sys.path.insert(0, "validation")
import run_api  # noqa: E402
from sampling import validation_sample  # noqa: E402
from stl.lexicon import NUM, WORD  # noqa: E402
from stl.score import extract_call  # noqa: E402

SCRIPT_NAME = {"ur": "Urdu, Perso-Arabic script", "rom": "Roman Urdu", "hi": "Hindi, Devanagari"}

ITEM_SYS = """You are an expert annotator for Urdu (Perso-Arabic script), Roman Urdu and Hindi (Devanagari), fluent in how people in Pakistan and India say numbers, money, clock times and days.
You will see one request that a user said to a phone assistant, and today's date. Work out exactly what the user means.
Reply with ONLY a JSON object:
{"tool": "send_money" | "book_tickets" | "set_reminder" | "add_calendar_entry",
 "amount": integer rupees or null, "count": integer or null, "date": "YYYY-MM-DD" or null, "time": "HH:MM" 24-hour or null,
 "natural": 1 | 2 | 3,
 "ambiguous": true | false,
 "issues": "..."}
natural: 3 = natural everyday speech; 2 = understandable but a bit unusual; 1 = a native speaker would not say it like this.
ambiguous: true only if a native speaker could reasonably understand a DIFFERENT amount, count, date or time.
issues: a short note on any misspelled word, wrong word form, unnatural phrasing or ambiguity; empty string if none."""

LEX_SYS = """You are an expert in Urdu (Perso-Arabic script), Roman Urdu as typed in Pakistan, and Hindi (Devanagari).
For each entry below, check the listed spellings of the given number or word. The first form in each list is the main form; the rest are variants.
Reply with ONLY a JSON object: {"rows": [{"key": <the entry key>, "urdu_bad": [...], "hindi_bad": [...], "roman_bad": [...], "roman_confusable": [...], "roman_missing": [...], "main_form_comment": "...", "note": "..."}]}
urdu_bad / hindi_bad: forms that are NOT a correct or attested spelling of this entry.
roman_bad: Roman forms that are not a plausible way people write this entry.
roman_confusable: Roman forms likely to be read as a DIFFERENT number or a common different word in a money/time/booking request.
roman_missing: at most 3 very common Roman Urdu spellings that are missing.
main_form_comment: say if a variant is clearly more common than the listed main form in that script (empty if the main form is fine)."""

RULES = [
    "We only generate unambiguous day-part + hour combinations: subah with 5-11, dopahar with 12, 1, 2, 3, shaam with 4-7, raat with 8-11 (raat 12 / midnight is left out on purpose). Within these, the 24-hour reading is clear.",
    "paune X baje = (X-1):45. Example: shaam paune saat baje = 18:45.",
    "For 1:30 and 2:30 the benchmark always uses derh and dhai (never saadhe ek / saadhe do); saadhe is used with 3 and above.",
    "'sawa lakh' (no number) = 1,25,000; 'sawa do lakh' = 2,25,000.",
    "'pandrah sau' = 1,500; amounts like 'X sau' with X from 11 to 49 (e.g. 'pachchees sau' = 2,500) are normal everyday speech.",
    "kal + past tense (tha/thi/gaya) = yesterday; kal + future (ga/gi/hogi) = tomorrow. parson likewise = 2 days before/after.",
    "In 'X bajne mein Y minute', the time is (X-1):(60-Y). Example: teen bajne mein das minute = 2:50.",
]
RULE_SYS = """You are an expert in how Urdu and Hindi speakers in Pakistan and India say clock times, money and days.
For each convention below, say whether it matches normal usage. Reply with ONLY JSON: {"rules": [{"i": <index>, "agree": true | false, "note": "..."}]}.
Mark agree=false if a substantial share of native speakers would understand it differently; explain in note."""


def fingerprint(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def item_prompt(it):
    ref = dt.date.fromisoformat(it.ref_date)
    return f"Today is {ref.strftime('%A')}, {it.ref_date}.\nRequest ({SCRIPT_NAME[it.script]}): {it.user}"


def lex_batches():
    entries = [(n, NUM[n]) for n in range(1, 100)] + [(k, v) for k, v in WORD.items()]
    for i in range(0, len(entries), 10):
        rows = []
        for key, by in entries[i:i + 10]:
            rows.append({"key": key, "urdu": by["ur"], "roman": by["rom"], "hindi": by["hi"]})
        yield f"lex{i:03d}", json.dumps(rows, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task")
    ap.add_argument("provider")
    ap.add_argument("model")
    ap.add_argument("effort")
    ap.add_argument("--ids", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--cap-usd", type=float, default=5.0)
    a = ap.parse_args()
    os.makedirs("validation/judge", exist_ok=True)
    out_path = f"validation/judge/{a.task}__{a.model}.jsonl"
    done = set()
    if os.path.exists(out_path):
        done = {(json.loads(l)["key"], json.loads(l).get("fp")) for l in open(out_path, encoding="utf-8")}

    jobs = []
    if a.task == "items":
        sample = validation_sample()
        if a.ids:
            want = set(open(a.ids, encoding="utf-8").read().split())
            sample = [it for it in sample if it.id in want]
        jobs = [(it.id, ITEM_SYS, item_prompt(it)) for it in sample]
    elif a.task == "lexicon":
        jobs = [(k, LEX_SYS, p) for k, p in lex_batches()]
        jobs.append(("rules", RULE_SYS, json.dumps([{"i": i, "rule": r} for i, r in enumerate(RULES)])))
    # a job is done only if the same key was judged on the same prompt text (fingerprint)
    jobs = [j for j in jobs if (j[0], fingerprint(j[2])) not in done]

    pin, pout = run_api.PRICES[(a.provider, a.model)]
    lock = threading.Lock()
    st = {"cost": 0.0, "n": 0, "stop": False}
    f = open(out_path, "a", encoding="utf-8")

    def work(job):
        key, sysm, user = job
        if st["stop"]:
            return
        for attempt in range(12):
            try:
                text, tin, tout = run_api.call(a.provider, a.model, sysm, user, effort=a.effort)
                break
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504):
                    time.sleep(min(60, 3 * 2 ** attempt))
                    continue
                print("HTTP", e.code, key, e.read().decode(errors="ignore")[:150], flush=True)
                return
            except Exception:
                time.sleep(min(60, 3 * 2 ** attempt))
        else:
            print("gave up", key, flush=True)
            return
        parsed = extract_call(text)
        with lock:
            st["cost"] += tin / 1e6 * pin + tout / 1e6 * pout
            st["n"] += 1
            f.write(json.dumps({"key": key, "fp": fingerprint(user), "model": a.model, "parsed": parsed, "raw": text if parsed is None else "",
                                "tin": tin, "tout": tout}, ensure_ascii=False) + "\n")
            f.flush()
            if st["n"] % 50 == 0:
                print(f"{st['n']}/{len(jobs)} ${st['cost']:.3f}", flush=True)
            if st["cost"] > a.cap_usd:
                st["stop"] = True
                print("!! cost cap reached", flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, jobs))
    f.close()
    print(f"DONE {a.task} {a.model}: calls={st['n']} cost=${st['cost']:.3f}")


if __name__ == "__main__":
    main()
