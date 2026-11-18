"""Aggregate judge outputs for the 507-item sample and the lexicon.

usage: python validation/aggregate.py           -> validation/agg_items.json, agg_lexicon.json, prints summary
"""
from __future__ import annotations

import glob
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, "src")
sys.path.insert(0, "validation")
from sampling import validation_sample  # noqa: E402
from stl.lexicon import NUM, WORD  # noqa: E402
from stl.score import date_value, num_value, time_value  # noqa: E402

PRIMARY = ["gpt-5.4", "gemini-3.5-flash-lite"]
TIEBREAK = "gemma-4-31b-it"  # free (Gemini API free tier); gpt-5.5 dropped on 18 Nov: no paid spend


def load(task, current_fp=None):
    """Latest judgment per (model, key); with current_fp, judgments made on a
    different prompt text (stale) are ignored."""
    out = defaultdict(dict)
    for p in glob.glob(f"validation/judge/{task}__*.jsonl"):
        for l in open(p, encoding="utf-8"):
            r = json.loads(l)
            if current_fp is not None and r.get("fp") != current_fp.get(r["key"]):
                continue
            out[r["model"]][r["key"]] = r["parsed"]
    return out


def item_agrees(it, j):
    if not j:
        return None
    g = it.gold["arguments"]
    f = it.target_field
    if f in ("amount", "count"):
        v = num_value(j.get(f))
        return v is not None and abs(v - g[f]) < 1e-6
    if f == "time":
        return time_value(j.get("time")) == g["time"] and date_value(j.get("date")) == g["date"]
    return date_value(j.get("date")) == g["date"]


def judge_value(it, j):
    if not j:
        return None
    f = it.target_field
    if f == "time":
        return f"{j.get('date')} {j.get('time')}"
    return j.get(f)


def items():
    from judge import fingerprint, item_prompt
    sample = validation_sample()
    J = load("items", {it.id: fingerprint(item_prompt(it)) for it in sample})
    rows = []
    for it in sample:
        js = {m: J.get(m, {}).get(it.id) for m in PRIMARY + [TIEBREAK]}
        ag = {m: item_agrees(it, js[m]) for m in js}
        nat = [js[m].get("natural") for m in PRIMARY if js[m] and isinstance(js[m].get("natural"), int)]
        amb = [bool(js[m].get("ambiguous")) for m in PRIMARY if js[m]]
        prim = [ag[m] for m in PRIMARY]
        n_yes = sum(1 for m in PRIMARY + [TIEBREAK] if ag[m])
        n_no = sum(1 for m in PRIMARY + [TIEBREAK] if ag[m] is False)
        if all(prim) and sum(amb) < 2:
            status = "accept"
        elif None in prim:
            status = "missing_judge"
        elif ag[TIEBREAK] is None:
            status = "needs_tiebreak"
        elif n_yes >= 2 and sum(amb) < 2:
            status = "accept_2of3"
        else:
            status = "user"
        rows.append({
            "id": it.id, "category": it.category, "script": it.script, "template": it.meta.get("template"),
            "user": it.user, "ref_date": it.ref_date,
            "gold": it.gold["arguments"].get(it.target_field) if it.target_field != "time"
            else f"{it.gold['arguments']['date']} {it.gold['arguments']['time']}",
            "judges": {m: judge_value(it, js[m]) for m in js if js[m]},
            "agree": ag, "natural": nat, "ambiguous": amb,
            "issues": {m: js[m].get("issues", "") for m in PRIMARY if js[m] and js[m].get("issues")},
            "status": status,
        })
    return rows


def lexicon():
    J = load("lexicon")
    flags = defaultdict(lambda: defaultdict(list))  # key -> field -> [(model, form)]
    rules = defaultdict(list)
    for m, by in J.items():
        for k, parsed in by.items():
            if not parsed:
                continue
            if k == "rules":
                for r in parsed.get("rules", []):
                    rules[r.get("i")].append((m, r.get("agree"), r.get("note", "")))
                continue
            for r in parsed.get("rows", []):
                key = r.get("key")
                for fld in ("urdu_bad", "hindi_bad", "roman_bad", "roman_confusable", "roman_missing"):
                    for form in r.get(fld, []) or []:
                        flags[str(key)][fld].append((m, form))
                for fld in ("main_form_comment", "note"):
                    if r.get(fld):
                        flags[str(key)][fld].append((m, r[fld]))
    return flags, rules


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rows = items()
    json.dump(rows, open("validation/agg_items.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    st = defaultdict(int)
    for r in rows:
        st[r["status"]] += 1
    print("ITEM STATUS:", dict(st))
    need = [r["id"] for r in rows if r["status"] == "needs_tiebreak"]
    open("validation/tiebreak_ids.txt", "w").write("\n".join(need))
    print("tie-break needed:", len(need))
    nat = defaultdict(list)
    for r in rows:
        for v in r["natural"]:
            nat[(r["template"], r["script"])].append(v)
    low = sorted(((sum(v) / len(v), k, len(v)) for k, v in nat.items()), key=lambda x: x[0])[:12]
    print("lowest naturalness (template, script):", [(round(a, 2), k, n) for a, k, n in low])
    # up to 4 template x script cells below 2.5 (Urdu/Roman only: the reviewer reads those), one example each
    lows = []
    for a, (tpl, sc), n in low:
        if a < 2.5 and sc in ("ur", "rom") and len(lows) < 4:
            ex = next(r for r in rows if r["template"] == tpl and r["script"] == sc)
            lows.append({"template": tpl, "script": sc, "mean": a, "n": n, "example": ex["user"]})
    json.dump(lows, open("validation/low_templates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from judge import RULES
    json.dump(RULES, open("validation/rules_text.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    flags, rules = lexicon()
    json.dump({"flags": {k: dict(v) for k, v in flags.items()}, "rules": dict(rules)},
              open("validation/agg_lexicon.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    both = []
    for key, fl in flags.items():
        for fld in ("urdu_bad", "hindi_bad", "roman_bad", "roman_confusable", "roman_missing"):
            c = defaultdict(set)
            for m, form in fl.get(fld, []):
                c[form].add(m)
            for form, ms in c.items():
                if len(ms) >= 2:
                    both.append((key, fld, form))
    print("lexicon flags by BOTH judges:", both)
    print("rules disagreements:", {i: v for i, v in rules.items() if any(a is False for _, a, _ in v)})
