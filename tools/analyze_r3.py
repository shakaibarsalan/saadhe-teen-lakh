"""Score the round-3 reviewer kernels (results/raw/r3/stl-r3-<job>*/out_*.jsonl; queue in kaggle/saturday/QUEUE-DEC5.md).
Every item pairs with an item already in the paper, so each section compares a model with itself on the same items.
A section is skipped while its kernel has no output yet.

  twins      digit twins of the nine numeric word categories vs the word originals (paired, McNemar exact p),
             with the natural digit categories A0/T0 as a reference; English control vs ur / rom / hi of the same spec
  native     native tool calling (#tools): call rate, right tool, value accuracy vs the prompt-based full-v1 answers
  sample     thinking off but sampled like the thinking runs (3 seeds) vs greedy thinking-off and vs thinking on
  nemo       NeMo Hindi ITN output fed to the model (Devanagari numeric items) vs the raw Devanagari words
  oneformat  Alif in the plain Llama 3 format and Llama-3.1 with its own template vs their full-v1 formats
  rows       reference table cut to the request's numerals (#rows) vs the full table (fixes #table) vs no table
  probe      prompt paraphrases + code-mixed amounts (scored by tools/analyze_probe.py; only counted here)

Baselines: a model's full-v1 answers (results/raw/v1full/*/out_<model>.jsonl, greedy, thinking off).
Writes results/v1/r3.md and results/v1/r3.json.

usage: PYTHONIOENCODING=utf-8 PYTHONPATH=src python tools/analyze_r3.py [results/raw/r3]
"""
import glob
import gzip
import json
import sys
from collections import defaultdict
from math import comb

from stl.score import extract_call, score_one, wilson

R3 = sys.argv[1] if len(sys.argv) > 1 else "results/raw/r3"
ITEMS = {}
for line in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8"):
    it = json.loads(line)
    ITEMS[it["id"]] = it
for p in sorted(glob.glob("kaggle/saturday/items/*.jsonl")) + ["data/v1/probe/items_probe.jsonl"]:
    for line in open(p, encoding="utf-8"):
        it = json.loads(line)
        ITEMS.setdefault(it["id"], it)
NUMERIC = ("A1", "A2", "A3", "A4", "A5", "A6", "T1", "T2", "T3")
CORE = ("A1", "A4", "T2", "D1")
SCRIPTS = ("ur", "rom", "hi")


def load(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        out[d["id"]] = d
    return out


def runs(job):
    """{(model, fmt): {id: out_text}} for one round-3 job (all versions/accounts of its slug merged, no duplicates)."""
    res = defaultdict(dict)
    for p in sorted(glob.glob(f"{R3}/stl-r3-{job}*/out_*.jsonl")):
        for i, d in load(p).items():
            key = (d["model"], d.get("fmt", "chat"))
            if i in res[key] and res[key][i] != d["out"]:
                raise SystemExit(f"{p}: {key} answered {i} twice with different text")
            res[key][i] = d["out"]
    return res


_FULL = {}


def full_run(model):
    if model not in _FULL:
        res = {}
        for p in sorted(glob.glob(f"results/raw/v1full/*/out_{model.replace('/', '__')}.jsonl")):
            if "__recheck" not in p:
                res.update({k: v["out"] for k, v in load(p).items()})
        _FULL[model] = res
    return _FULL[model]


def ok(iid, text):
    return text is not None and bool(score_one(ITEMS[iid], text)["value_ok"])


def pct(k, n):
    if not n:
        return "-"
    lo, hi = wilson(k, n)
    return f"{100 * k / n:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]"


def mcnemar(b, c):
    """Exact two-sided McNemar p from the discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def paired(pairs):
    """pairs: list of (base_ok, new_ok) -> dict with both accuracies, the gap and the McNemar test."""
    n = len(pairs)
    a = sum(x for x, _ in pairs)
    b = sum(y for _, y in pairs)
    fixed = sum((not x) and y for x, y in pairs)
    broken = sum(x and (not y) for x, y in pairs)
    return {"n": n, "base": 100 * a / n, "new": 100 * b / n, "gap": 100 * (b - a) / n,
            "fixed": fixed, "broken": broken, "p": mcnemar(fixed, broken), "k_base": a, "k_new": b}


def fmt_p(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def twins(report, js):
    res = runs("twins")
    if not res:
        return
    report += ["", "## Digit twins (numeric word categories rewritten as plain digits)", "",
               "Paired on the same items: `word` = the model's full-v1 answer to the original, `twin` = the same request "
               "with the quantity in digits. `fixed`/`broken` = items only the twin / only the word version got right. "
               "`A0/T0` = the natural digit categories of the benchmark (different items), for reference.", "",
               "| model | slice | n | word | twin | gap (pts) | fixed | broken | McNemar p | A0/T0 |",
               "|---|---|---|---|---|---|---|---|---|---|"]
    js["twins"], js["english"] = {}, {}
    for (model, fmt), outs in sorted(res.items()):
        full = full_run(model)
        by = defaultdict(list)
        for i, text in outs.items():
            if not i.endswith("#twin"):
                continue
            base = i.split("#")[0]
            if base not in full:
                continue
            pr = (ok(base, full[base]), ok(i, text))
            for key in ("all", base[:2], "amounts" if base[0] == "A" else "times", ITEMS[base]["script"]):
                by[key].append(pr)
        digits = defaultdict(lambda: [0, 0])
        for i, text in full.items():
            if i in ITEMS and i[:2] in ("A0", "T0"):
                d = digits["amounts" if i[0] == "A" else "times"]
                d[0] += ok(i, text)
                d[1] += 1
        js["twins"][model] = {}
        for key in ("all", "amounts", "times") + NUMERIC + SCRIPTS:
            if not by[key]:
                continue
            s = paired(by[key])
            js["twins"][model][key] = s
            ref = digits.get(key) if key in ("amounts", "times") else None
            report.append(f"| {model} | {key} | {s['n']} | {s['base']:.1f} | {s['new']:.1f} | {s['gap']:+.1f} | "
                          f"{s['fixed']} | {s['broken']} | {fmt_p(s['p'])} | "
                          f"{f'{100 * ref[0] / ref[1]:.1f}' if ref and ref[1] else ''} |")
        # English control: one English item per core spec (pair_id), compared with the three scripts of that spec
        en = defaultdict(lambda: defaultdict(lambda: [0, 0]))
        for i, text in outs.items():
            if not i.endswith("#en"):
                continue
            pid = ITEMS[i]["pair_id"]
            cat = pid[:2]
            for s in SCRIPTS:
                j = f"{pid}-{s}"
                if j in full:
                    en[cat][s][0] += ok(j, full[j])
                    en[cat][s][1] += 1
            en[cat]["en"][0] += ok(i, text)
            en[cat]["en"][1] += 1
        if en:
            js["english"][model] = {c: {s: {"k": v[0], "n": v[1]} for s, v in d.items()} for c, d in en.items()}
    if js["english"]:
        report += ["", "## English control (same spec, tool and gold, written in English)", "",
                   "Value accuracy (%) with 95% Wilson interval. D1 in English has no tense ambiguity "
                   "(\"yesterday\" vs Hindustani kal).", "",
                   "| model | category | English | Urdu script | Roman | Devanagari |", "|---|---|---|---|---|---|"]
        for model, d in sorted(js["english"].items()):
            for cat in CORE:
                if cat in d:
                    report.append(f"| {model} | {cat} | " + " | ".join(
                        pct(d[cat].get(s, {}).get("k", 0), d[cat].get(s, {}).get("n", 0)) for s in ("en",) + SCRIPTS) + " |")


def native(report, js):
    res = runs("native")
    if not res:
        return
    report += ["", "## Native tool calling (the model's own chat template with tool schemas)", "",
               "`call` = a tool call could be parsed (Qwen/Nemotron JSON in tags, Llama `parameters`, Gemma 4 "
               "`<|tool_call>` syntax); `tool` = right tool; `value` = right target value. `prompt` = the same items with "
               "the inline JSON tool list (full v1). Paired gap and McNemar p on value accuracy.", "",
               "| model | slice | n | call | tool | value (native) | value (prompt) | gap | McNemar p |",
               "|---|---|---|---|---|---|---|---|---|"]
    js["native"] = {}
    for (model, fmt), outs in sorted(res.items()):
        full = full_run(model)
        by, calls = defaultdict(list), defaultdict(lambda: [0, 0, 0])
        for i, text in outs.items():
            if not i.endswith("#tools"):
                continue
            base = i.split("#")[0]
            s = score_one(ITEMS[i], text)
            call = extract_call(text)
            for key in ("all", base[:2], ITEMS[base]["script"]):
                c = calls[key]
                c[0] += call is not None and "name" in call
                c[1] += s["tool_ok"]
                c[2] += 1
                if base in full:
                    by[key].append((ok(base, full[base]), s["value_ok"]))
        js["native"][model] = {}
        for key in ("all",) + CORE + SCRIPTS:
            c = calls[key]
            if not c[2]:
                continue
            s = paired(by[key]) if by[key] else None
            js["native"][model][key] = {"n": c[2], "call_rate": 100 * c[0] / c[2], "tool_ok": 100 * c[1] / c[2], **(s or {})}
            report.append(f"| {model} | {key} | {c[2]} | {100 * c[0] / c[2]:.1f} | {100 * c[1] / c[2]:.1f} | "
                          + (f"{s['new']:.1f} | {s['base']:.1f} | {s['gap']:+.1f} | {fmt_p(s['p'])} |" if s else "- | - | - | - |"))


def sample(report, js):
    res = runs("sample")
    if not res:
        return
    think = defaultdict(dict)
    for p in sorted(glob.glob("results/raw/thinking/*/out_*.jsonl")):
        for i, d in load(p).items():
            think[d["model"]][i] = d["out"]
    report += ["", "## Thinking off, sampled like the thinking runs (T=0.6, top-p 0.95, top-k 20)", "",
               "Value accuracy (%) on the 1,200 core items. `greedy` = full v1 (thinking off); `on` = thinking on "
               "(after the last `</think>`; truncated = wrong). Seeds are separate runs; the spread is the seed-to-seed range.", "",
               "| model | slice | n | greedy off | sampled off (seeds) | mean sampled | thinking on |", "|---|---|---|---|---|---|---|"]
    js["sample"] = {}
    models = sorted({m for m, _ in res})
    for model in models:
        seeds = sorted(f for m, f in res if m == model)
        full = full_run(model)
        on = think.get(model, {})
        js["sample"][model] = {}
        for key in ("all",) + CORE + SCRIPTS:
            ids = sorted({i for f in seeds for i in res[(model, f)]
                          if key == "all" or i[:2] == key or ITEMS[i]["script"] == key})
            if not ids:
                continue
            b = {i: i.split("#")[0] for i in ids}   # core items keep their ids; baselines are keyed by the base id
            g = sum(ok(b[i], full.get(b[i])) for i in ids)
            per = [100 * sum(ok(i, res[(model, f)].get(i)) for i in ids) / len(ids) for f in seeds]
            on_ids = [i for i in ids if b[i] in on]
            o = sum(ok(b[i], on[b[i]].rsplit("</think>", 1)[1]) for i in on_ids if "</think>" in on[b[i]])
            js["sample"][model][key] = {"n": len(ids), "greedy": 100 * g / len(ids), "seeds": per,
                                        "on": 100 * o / len(on_ids) if on_ids else None}
            report.append(f"| {model} | {key} | {len(ids)} | {100 * g / len(ids):.1f} | "
                          f"{', '.join(f'{x:.1f}' for x in per)} | {sum(per) / len(per):.1f} | "
                          f"{f'{100 * o / len(on_ids):.1f}' if on_ids else '-'} |")


def simple_pair(job, suffix, title, note, report, js, base_of=None):
    """A job whose items are '<base id>#<suffix>': paired against the model's full-v1 answer to the base item."""
    res = runs(job)
    if not res:
        return
    report += ["", f"## {title}", "", note, "",
               "| model | format | slice | n | base | new | gap | fixed | broken | McNemar p |",
               "|---|---|---|---|---|---|---|---|---|---|"]
    js[job] = {}
    for (model, fmt), outs in sorted(res.items()):
        full = full_run(model) if base_of is None else base_of(model)
        by = defaultdict(list)
        for i, text in outs.items():
            if suffix and not i.endswith("#" + suffix):
                continue
            base = i.split("#")[0]
            if base not in full or base not in ITEMS:
                continue
            pr = (ok(base, full[base]), ok(i, text))
            for key in ("all", base[:2], ITEMS[base]["script"]):
                by[key].append(pr)
        js[job][f"{model}|{fmt}"] = {}
        for key in ("all",) + NUMERIC + ("D0", "D1", "A0", "T0") + SCRIPTS:
            if by[key]:
                s = paired(by[key])
                js[job][f"{model}|{fmt}"][key] = s
                report.append(f"| {model} | {fmt} | {key} | {s['n']} | {s['base']:.1f} | {s['new']:.1f} | {s['gap']:+.1f} | "
                              f"{s['fixed']} | {s['broken']} | {fmt_p(s['p'])} |")


def fixes_table(model):
    """The fixes run's full-table answers (#table), keyed by base id, for the rows comparison."""
    res = {}
    for p in sorted(glob.glob(f"results/raw/fixes/*/out_{model.replace('/', '__')}.jsonl")):
        for i, d in load(p).items():
            if i.endswith("#table"):
                res[i.split("#")[0]] = d["out"]
    return res


def main():
    report, js = ["# Round-3 reviewer runs (Kaggle T4x2)", "",
                  "All accuracies are target-value accuracy (%). Each comparison is paired on the same items and the "
                  "same model. Generated by tools/analyze_r3.py."], {}
    twins(report, js)
    native(report, js)
    sample(report, js)
    simple_pair("nemo", "nemo", "NeMo Hindi ITN output as the model input (Devanagari)",
                "`base` = raw Devanagari number words (full v1); `new` = NeMo's ITN rewrite of the same request.", report, js)
    simple_pair("oneformat", "", "One prompt format",
                "Alif in the plain Llama 3 format (`llama3`; v1 used its Alpaca format) and Llama-3.1 with its own chat "
                "template (`chat`, which injects a \"Today Date\" line; v1 used the plain Llama 3 format). "
                "`base` = the model's full-v1 answer.", report, js)
    simple_pair("rows", "rows", "Reference table cut to the request's numerals",
                "`base` = no table (full v1); `new` = the table with only the request's numerals (#rows).", report, js)
    simple_pair("rows", "rows", "Short table vs full table",
                "`base` = the full reference table (fixes run, #table); `new` = the short table (#rows).",
                report, js.setdefault("rows_vs_table", {}), base_of=fixes_table)
    pr = runs("probe")
    if pr:
        js["probe_answers"] = {f"{m}|{f}": len(o) for (m, f), o in pr.items()}
        report += ["", "## Probe", "", "Answers downloaded: " + ", ".join(f"{k} {v}" for k, v in js["probe_answers"].items())
                   + ". Scored by tools/analyze_probe.py."]
    open("results/v1/r3.md", "w", encoding="utf-8").write("\n".join(report) + "\n")
    json.dump(js, open("results/v1/r3.json", "w", encoding="utf-8"), indent=1)
    print("\n".join(report))


if __name__ == "__main__":
    main()
