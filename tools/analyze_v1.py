"""Full-benchmark (v1, 9,750 items) analysis: accuracy tables, error taxonomy, scaling figure.

usage (from the paper folder):
    PYTHONIOENCODING=utf-8 PYTHONPATH=src uv run --with matplotlib python tools/analyze_v1.py
writes:
    results/v1/analysis.md         tables (main, category x script, error taxonomy)
    results/v1/analysis.json       the same numbers, machine-readable
    paper/figs/scaling_v1.pdf      word vs digit accuracy by model size
Only complete runs (all 9,750 items) enter the full-v1 tables; frontier models ran the
3,900-item frontier subset (300 per category), so every model is also scored on that subset.
"""
import collections
import glob
import gzip
import json
import math
import os
import sys
from fractions import Fraction

sys.path.insert(0, "src")
from stl.score import score_one, wilson, num_value, time_value, date_value, WORD_CATS, DIGIT_CATS  # noqa: E402
from stl.lexicon import FRACTIONS  # noqa: E402

ITEMS = {json.loads(l)["id"]: json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")}
SUBSET = {l.strip() for l in open("data/v1/frontier_subset_ids.txt", encoding="utf-8") if l.strip()}
# 13 subset items whose first Flash-Lite answers predate the v1 freeze. They were rerun on the v1 wording on
# 24 Nov (results/raw/v1api/, loaded after results/raw/api/, so the rerun wins); an id stays excluded for
# every model only while it has no rerun answer.
_RERUN = "results/raw/v1api/out_kaggle__google__gemini-3.5-flash-lite.jsonl"
_rerun_done = {json.loads(l)["id"] for l in open(_RERUN, encoding="utf-8") if l.strip()} if os.path.exists(_RERUN) else set()
STALE = {l.strip() for l in open("data/v1/frontier_rerun_ids.txt", encoding="utf-8") if l.strip()} - _rerun_done
SUBSET -= STALE
CATS = sorted({it["category"] for it in ITEMS.values()})
SCRIPTS = ("ur", "rom", "hi")
# (display name, family, size in B params for the x axis; E2B/E4B = effective size as named by Google)
META = {
    "Qwen/Qwen3-1.7B": ("Qwen3 1.7B", "Qwen3", 1.7), "Qwen/Qwen3-4B": ("Qwen3 4B", "Qwen3", 4.0),
    "Qwen/Qwen3-8B": ("Qwen3 8B", "Qwen3", 8.2),
    "Qwen/Qwen3.5-2B": ("Qwen3.5 2B", "Qwen3.5", 2.0), "Qwen/Qwen3.5-4B": ("Qwen3.5 4B", "Qwen3.5", 4.0),
    "Qwen/Qwen3.5-9B": ("Qwen3.5 9B", "Qwen3.5", 9.0),
    "google/gemma-4-E2B-it": ("Gemma 4 E2B", "Gemma 4", 2.0), "google/gemma-4-E4B-it": ("Gemma 4 E4B", "Gemma 4", 4.0),
    "google/gemma-4-12B-it": ("Gemma 4 12B", "Gemma 4", 12.0),
    "Qwen/Qwen3-14B": ("Qwen3 14B (8-bit, MLX; subset only)", "Qwen3", 14.8),
    "enstazao/Qalb-1.0-8B-Instruct": ("Qalb-1.0 8B (Urdu)", "Urdu-tuned", 8.0),
    "large-traversaal/Alif-1.0-8B-Instruct": ("Alif-1.0 8B (Urdu)", "Urdu-tuned", 8.0),
    "unsloth/Llama-3.1-8B-Instruct": ("Llama-3.1 8B", "Llama-3.1 and Urdu-tuned", 8.0),
    "nvidia/Nemotron-4-Mini-Hindi-4B-Instruct": ("Nemotron-Mini-Hindi 4B", "Hindi-tuned", 4.2),
}
SCALE = {"sau": 100, "hazaar": 1000, "lakh": 100_000, "crore": 10_000_000}


def load(paths):
    """model -> {id: output text}; later files win (resumed runs)."""
    out = collections.defaultdict(dict)
    for p in paths:
        for l in open(p, encoding="utf-8"):
            if l.strip():
                o = json.loads(l)
                if o["id"] in ITEMS:
                    out[o["model"]][o["id"]] = o["out"]
    return out


# ---------- error taxonomy ----------
def amount_error(it, pred):
    gold = it["gold"]["arguments"][it["target_field"]]
    pv = num_value(pred)
    if pred is None:
        return "missing field"
    if pv is None:
        return "non-numeric (copied words)"
    if pv == 0:
        return "other"
    r = Fraction(pv).limit_denominator(1000) / Fraction(gold)
    for k in range(1, 9):
        if r in (10 ** k, Fraction(1, 10 ** k)):
            return "scale slip (x10^k)"
    spec = it["meta"].get("spec") or []
    fr = [v for t, v in spec if t == "frac"]
    nums = [v for t, v in spec if t == "num"]
    scs = [v for t, v in spec if t == "scale"]
    if fr and scs:
        s = SCALE[scs[-1]]
        q = Fraction(pv).limit_denominator(1000) / s
        if nums and q == nums[0]:
            return "fraction dropped"
        if q.denominator in (1, 2, 4):
            return "fraction misread"
    if nums and scs and len(scs) == 1 and not fr:
        q = Fraction(pv).limit_denominator(1000) / SCALE[scs[0]]
        if q.denominator == 1 and 1 <= q <= 99 and q != nums[0]:
            return "numeral misread"
    if it["target_field"] == "count" and pv == int(pv) and 1 <= pv <= 99:
        return "numeral misread"
    if not fr and spec and all(t in ("num", "scale") for t, _ in spec):   # compound: a1 S1 + a2 S2 + tail
        parts, k = [], 0
        while k < len(spec):
            n = spec[k][1] if spec[k][0] == "num" else 1
            sv = SCALE[spec[k + 1][1]] if k + 1 < len(spec) and spec[k + 1][0] == "scale" else 1
            parts.append((n, sv))
            k += 2 if sv != 1 else 1
        if len(parts) > 1:
            for n, sv in parts:
                rest = Fraction(gold) - n * sv
                q = (Fraction(pv).limit_denominator(1000) - rest) / sv
                if q == 0:
                    return "one component dropped"
                if q.denominator == 1 and 1 <= q <= 99:
                    return "one component misread"
    # finer split of the remaining errors (round-0 reviewer, W15: "other" was half of the A2/A3 errors);
    # these rules only see answers that no rule above explains, so the earlier types are unchanged
    if pv > 0 and math.log10(pv).is_integer() and not math.log10(gold).is_integer():
        return "round placeholder (power of 10)"
    if pv > 0 and abs(math.log10(pv) - math.log10(gold)) >= 1:
        return "wrong magnitude"
    if pv > 0:
        return "same magnitude, numerals wrong"
    return "other"


def time_error(it, pred):
    if pred is None:
        return "missing field"
    tv = time_value(pred)
    if tv is None:
        return "unparseable time"
    g = it["gold"]["arguments"]["time"]
    gh, gm = map(int, g.split(":"))
    ph, pm = map(int, tv.split(":"))
    if pm == gm and (ph - gh) % 24 == 12:
        return "AM/PM (12 h)"
    if pm == gm and (ph - gh) % 24 in (1, 23):
        kind = it["meta"].get("kind")
        return "paune hour not decremented" if kind == "paune" and (ph - gh) % 24 == 1 else "hour off by one"
    if pm == gm and (ph - gh) % 12 in (1, 11):
        return "hour off by one + AM/PM"
    if ph == gh or (ph - gh) % 12 == 0:
        return "minutes wrong"
    kind, hh, mm = it["meta"].get("kind"), it["meta"].get("hour"), it["meta"].get("minute")
    if kind == "bajne_mein" and pm == mm and (ph - gh) % 12 == 1:
        return "'bajne mein' (to) read as past"
    if pm == 0 and gm != 0:
        return "minutes dropped (on the hour)"
    if pm == gm:
        return "hour misread"
    return "other"


def date_error(it, pred):
    import datetime as dt
    if pred is None:
        return "missing field"
    dv = date_value(pred)
    if dv is None:
        return "unparseable date"
    ref = dt.date.fromisoformat(it["ref_date"])
    gold = dt.date.fromisoformat(it["gold"]["arguments"]["date"])
    try:
        d = (dt.date.fromisoformat(dv) - ref).days
    except ValueError:   # well-formed but impossible calendar date, e.g. 2026-04-31 (Gemma 4 12B)
        return "unparseable date"
    g = (gold - ref).days
    if abs(d) > 7:
        return "ignored the stated today"
    if d == -g and g != 0:
        return "tense flipped (past<->future)"
    if d == 0:
        return "read as today"
    if abs(d) in (1, 2) and abs(d) != abs(g):
        return "kal<->parson confused"
    return "other"


def classify(it, text):
    s = score_one(it, text)
    if s["value_ok"]:
        return None
    if not s["valid_json"]:
        return "no valid JSON call"
    f = it["target_field"]
    if f in ("amount", "count"):
        return amount_error(it, s["pred"])
    if f == "time":
        return time_error(it, s["pred"])
    return date_error(it, s["pred"])


def pct(k, n):
    return 100 * k / n if n else float("nan")


def main():
    full_paths = sorted(glob.glob("results/raw/v1full/*/out_*.jsonl"))
    full_paths = [p for p in full_paths if "__recheck" not in p]
    runs = load(full_paths)
    api = load(sorted(glob.glob("results/raw/api/out_kaggle__*.jsonl")) + sorted(glob.glob("results/raw/v1api/out_*.jsonl")))
    # Gemini 3.6 Flash with thinking switched off (results/raw/nothink, 1 Dec): same model id, so keep it apart
    for m, o in load(sorted(glob.glob("results/raw/nothink/out_*.jsonl"))).items():
        api[m + " (no thinking)"] = o
    complete = {m: o for m, o in runs.items() if len(o) == len(ITEMS)}
    partial = {m: len(o) for m, o in runs.items() if len(o) != len(ITEMS)}
    # A frontier run may miss a handful of subset items when the free API keeps refusing them
    # (Gemma-4-31B: 5 items stuck on HTTP 503 for days). Accept runs missing <= 0.5% and score
    # them on the items they have; the number missing is reported in the table header.
    MAX_MISSING = int(0.005 * len(SUBSET))
    frontier = {m: o for m, o in api.items() if len(SUBSET - set(o)) <= MAX_MISSING}
    missing = {m: len(SUBSET - set(o)) for m, o in frontier.items() if SUBSET - set(o)}
    # open models run on the subset only (Mac, MLX; results/raw/v1sub_mac/): listed in the subset table, not in the
    # full-benchmark table, the frontier taxonomy or the figure; only complete subset runs count
    sub_open = {m: o for m, o in load(sorted(glob.glob("results/raw/v1sub_mac/out_*.jsonl"))).items() if not SUBSET - set(o)}

    res = {"complete": {}, "subset": {}, "partial": partial}
    lines = ["# v1 full-benchmark analysis", "",
             f"Complete runs (all {len(ITEMS)} items): {len(complete)}. Partial (not in tables): "
             + (", ".join(f"{m} {n}" for m, n in partial.items()) or "none") + ".",
             f"Frontier models (subset: 3,900 items, 300 per category, minus {len(STALE)} stale ids = {len(SUBSET)}): {', '.join(sorted(frontier)) or 'none'}."
             + (" Scored on the items returned: " + ", ".join(f"{m} misses {k}" for m, k in missing.items()) + "." if missing else ""), ""]

    def scores(outs, ids):
        rows = []
        for i in ids:
            it = ITEMS[i]
            s = score_one(it, outs[i])
            rows.append((it, s["value_ok"], s["valid_json"]))
        return rows

    def summary(rows):
        w = [ok for it, ok, _ in rows if it["category"] in WORD_CATS]
        d = [ok for it, ok, _ in rows if it["category"] in DIGIT_CATS]
        by = {s: [ok for it, ok, _ in rows if it["category"] in WORD_CATS and it["script"] == s] for s in SCRIPTS}
        cell = {(c, s): [ok for it, ok, _ in rows if it["category"] == c and it["script"] == s] for c in CATS for s in SCRIPTS}
        return {
            "n": len(rows), "valid_json": pct(sum(v for *_, v in rows), len(rows)),
            "words": pct(sum(w), len(w)), "words_ci": [100 * x for x in wilson(sum(w), len(w))],
            "digits": pct(sum(d), len(d)), "gap": pct(sum(d), len(d)) - pct(sum(w), len(w)),
            "by_script": {s: pct(sum(v), len(v)) for s, v in by.items()},
            "cells": {f"{c}|{s}": pct(sum(v), len(v)) for (c, s), v in cell.items()},
        }

    for m, o in complete.items():
        res["complete"][m] = summary(scores(o, ITEMS))
    for m, o in {**complete, **sub_open, **frontier}.items():
        res["subset"][m] = summary(scores(o, sorted(SUBSET & set(o))))

    def name(m):
        return META.get(m, (m, "API", None))[0]

    order = sorted(res["complete"], key=lambda m: (META.get(m, ("", "zz", 0))[1], META.get(m, ("", "", 0))[2]))
    lines += ["## 1. Main result, full v1 (9,750 items)", "",
              "| Model | Words (4 cats) [95% CI] | Urdu | Roman | Devanagari | Digits (2 cats) | Gap (pts) | Valid JSON |",
              "|---|---|---|---|---|---|---|---|"]
    for m in order:
        r = res["complete"][m]
        lines.append(f"| {name(m)} | {r['words']:.1f} [{r['words_ci'][0]:.1f}, {r['words_ci'][1]:.1f}] | "
                     f"{r['by_script']['ur']:.1f} | {r['by_script']['rom']:.1f} | {r['by_script']['hi']:.1f} | "
                     f"{r['digits']:.1f} | {r['gap']:+.1f} | {r['valid_json']:.1f} |")
    lines += ["", f"## 2. Frontier subset ({len(SUBSET)} items), all models", "",
              "| Model | Words | Urdu | Roman | Devanagari | Digits | Gap |", "|---|---|---|---|---|---|---|"]
    for m in order + sorted(sub_open) + sorted(frontier):
        r = res["subset"][m]
        lines.append(f"| {name(m)} | {r['words']:.1f} | {r['by_script']['ur']:.1f} | {r['by_script']['rom']:.1f} | "
                     f"{r['by_script']['hi']:.1f} | {r['digits']:.1f} | {r['gap']:+.1f} |")

    # category x script, mean over complete open models
    lines += ["", "## 3. Accuracy by category and script (mean over the complete open-model runs)", "",
              "| Category | Urdu | Roman | Devanagari | All | min model | max model |", "|---|---|---|---|---|---|---|"]
    for c in CATS:
        vals = {s: [res["complete"][m]["cells"][f"{c}|{s}"] for m in order] for s in SCRIPTS}
        per_model = [sum(res["complete"][m]["cells"][f"{c}|{s}"] for s in SCRIPTS) / 3 for m in order]
        mean = lambda xs: sum(xs) / len(xs) if xs else float("nan")
        lines.append(f"| {c} | {mean(vals['ur']):.1f} | {mean(vals['rom']):.1f} | {mean(vals['hi']):.1f} | "
                     f"{mean(per_model):.1f} | {min(per_model, default=float('nan')):.1f} | {max(per_model, default=float('nan')):.1f} |")

    # error taxonomy over all complete open-model runs (+ frontier on the subset, separately)
    def taxonomy(model_outs, ids):
        t = collections.defaultdict(collections.Counter)
        for o in model_outs:
            for i in ids:
                if i not in o:
                    continue
                e = classify(ITEMS[i], o[i])
                if e:
                    t[ITEMS[i]["category"]][e] += 1
        return t
    tax_open = taxonomy([complete[m] for m in order], ITEMS)
    tax_front = taxonomy(list(frontier.values()), sorted(SUBSET))
    res["taxonomy_open"] = {c: dict(v) for c, v in tax_open.items()}
    res["taxonomy_frontier"] = {c: dict(v) for c, v in tax_front.items()}
    for title, tax in (("open models, full v1", tax_open), ("frontier models, subset", tax_front)):
        lines += ["", f"## 4. Error taxonomy ({title}): share of errors per category", ""]
        for c in CATS:
            tot = sum(tax[c].values())
            if tot:
                lines.append(f"- **{c}** ({tot} errors): " + "; ".join(f"{e} {100*k/tot:.0f}%" for e, k in tax[c].most_common()))

    os.makedirs("results/v1", exist_ok=True)
    open("results/v1/analysis.md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    json.dump(res, open("results/v1/analysis.json", "w", encoding="utf-8"), indent=1, default=str)
    print("\n".join(lines))

    # scaling figure
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib missing: figure skipped")
        return
    os.makedirs("paper/figs", exist_ok=True)
    from matplotlib.lines import Line2D
    from matplotlib.ticker import NullFormatter
    # Okabe-Ito colours (colour-blind safe); E2B/E4B at Google's effective sizes; hosted models as labelled ticks
    fam_style = {"Qwen3": ("#0072B2", "o"), "Qwen3.5": ("#E69F00", "s"), "Gemma 4": ("#009E73", "^"),
                 "Llama-3.1 and Urdu-tuned": ("#D55E00", "D"), "Hindi-tuned": ("#CC79A7", "v")}
    grp = lambda m: "Llama-3.1 and Urdu-tuned" if META.get(m, (0, ""))[1] in ("Urdu-tuned", "Llama-3.1 and Urdu-tuned") else META.get(m, (0, ""))[1]
    plt.rcParams.update({"font.size": 7})
    fig, ax = plt.subplots(figsize=(3.4, 2.7))
    handles = []
    for fam, (col, mk) in fam_style.items():
        ms = sorted((META[m][2], m) for m in order if grp(m) == fam)
        if not ms:
            continue
        xs = [x * (1 + 0.05 * j) if fam == "Llama-3.1 and Urdu-tuned" else x for j, (x, _) in enumerate(ms)]   # three 8B models
        ls_w = "-" if fam in ("Qwen3", "Qwen3.5", "Gemma 4") else "none"
        ax.plot(xs, [res["complete"][m]["words"] for _, m in ms], marker=mk, color=col, ls=ls_w, ms=4)
        ax.plot(xs, [res["complete"][m]["digits"] for _, m in ms], marker=mk, color=col, ls="--" if ls_w == "-" else "none",
                alpha=0.5, mfc="none", ms=4)
        handles.append(Line2D([], [], color=col, marker=mk, ls="-" if ls_w == "-" else "none", ms=4, label=fam))
    pretty = {"kaggle:google/gemini-3.6-flash": "Gemini 3.6 Flash (thinking)", "kaggle:google/gemini-3.5-flash-lite": "Gemini 3.5 Flash-Lite",
              "kaggle:google/gemini-3.6-flash (no thinking)": "Gemini 3.6 Flash (no thinking)",
              "gemini:gemma-4-31b-it": "Gemma 4 31B", "kaggle:gpt-oss-120b": "gpt-oss-120b (low reasoning)"}
    hx = 18   # hosted models: ticks right of the open models, labels spread so they never overlap
    hs = sorted(frontier, key=lambda m: -res["subset"][m]["words"])
    ys, last = [], 1e9
    for m in hs:
        y = res["subset"][m]["words"]
        ys.append(min(y, last - 7))
        last = ys[-1]
    for m, ylab in zip(hs, ys):
        y = res["subset"][m]["words"]
        ax.plot([hx], [y], marker="_", color="#555555", ms=8, mew=1.5)
        ax.annotate(pretty.get(m, m.split("/")[-1].split(":")[-1]), (hx, y), xytext=(hx * 1.3, ylab), fontsize=5.5,
                    va="center", color="#333333", arrowprops=dict(arrowstyle="-", color="#999999", lw=0.5))
    ax.axvline(15, color="#cccccc", lw=0.6)
    ax.text(15.8, 3, "hosted\n(subset)", fontsize=5.5, color="#555555")
    handles += [Line2D([], [], color="k", ls="-", label="word items"), Line2D([], [], color="k", ls="--", alpha=0.5, mfc="none", marker="o", ms=4, label="digit controls")]
    ax.set_xscale("log")
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlim(1.4, 130)
    ax.set_xticks([2, 4, 8, 12])
    ax.set_xticklabels(["2B", "4B", "8B", "12B"])
    ax.set_xlabel("open model size (B parameters, log; Gemma E2B/E4B: effective)")
    ax.set_ylabel("value accuracy (%)")
    ax.set_ylim(0, 102)
    ax.set_yticks(range(0, 101, 20))
    ax.grid(alpha=0.3)
    ax.legend(handles=handles, fontsize=5.5, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.2), frameon=False,
              handlelength=1.6, columnspacing=0.8)
    fig.tight_layout()
    for fp in ("paper/figs/scaling_v1.pdf", "paper-iclr/figs/scaling_v1.pdf"):   # ACL and ICLR versions
        os.makedirs(os.path.dirname(fp), exist_ok=True)   # the release tree has no paper folders
        fig.savefig(fp, bbox_inches="tight")
        print("figure:", fp)


if __name__ == "__main__":
    main()
