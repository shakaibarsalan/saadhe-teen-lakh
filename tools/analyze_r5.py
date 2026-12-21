"""Tool-tuned fine-tunes of Llama-3.1-8B-Instruct on the frontier subset (kernels stl-r5-xlam, stl-r5-toolace, stl-r5-watt;
native tool templates: stl-r5-toolnat). Every model is compared with Llama-3.1-8B-Instruct, the base all three were tuned
from, on exactly the same items: its full-benchmark answers (plain Llama 3 prompt, the same prompt the r5 runs use),
re-scored on the 3,900 frontier-subset items.

Paired 95% intervals: bootstrap over specifications (the three scripts of one specification are resampled together,
2,000 draws) with its own random stream, Random(8), so no interval elsewhere in the paper moves.
Two call formats the paper's scorer does not read are read as calls here, for every model alike: Python syntax, e.g.
[send_money(recipient="Ali", amount=175000)] (counted in "pycall"), and a JSON object keyed by the tool name,
{"send_money": {"amount": 175000}} ("keyform"). The base model's score is unchanged by this (it uses neither).

Also: 95% intervals for the Words score of the models in the frontier-subset table (hosted models and Qwen3-14B), from the
same bootstrap over specifications with its own stream, Random(9); outputs are loaded exactly as tools/analyze_v1.py does.

usage: PYTHONIOENCODING=utf-8 PYTHONPATH=src python tools/analyze_r5.py  ->  results/v1/r5.json, paper-iclr/tables/tooltuned.tex
"""
import ast, glob, gzip, json, os, random, re, sys
from collections import defaultdict

sys.path.insert(0, "src")
from stl.score import extract_call, score_one  # noqa: E402

ITEMS = {json.loads(l)["id"]: json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")}
NATIVE = {json.loads(l)["id"].split("#")[0]: json.loads(l) for l in open("kaggle/saturday/items/native.jsonl", encoding="utf-8")}
SUB = sorted(set(open("data/v1/frontier_subset_ids.txt", encoding="utf-8").read().split()))
WORDS = [i for i in SUB if i[:2] in ("A1", "A4", "T2", "D1")]
DIGITS = [i for i in SUB if i[:2] in ("A0", "T0")]
BASE = "unsloth/Llama-3.1-8B-Instruct"
MODELS = [("Salesforce/Llama-xLAM-2-8b-fc-r", "xLAM-2-8b-fc-r"), ("Team-ACE/ToolACE-2-Llama-3.1-8B", "ToolACE-2-8B"),
          ("watt-ai/watt-tool-8B", "watt-tool-8B")]
B, RNG = 2000, random.Random(8)


def jl(paths):
    out = {}
    for p in paths:
        for line in open(p, encoding="utf-8"):
            if line.strip():
                d = json.loads(line)
                out[d["id"].split("#")[0]] = d.get("out", "")
    return out


_PY = re.compile(r"\[?\s*([A-Za-z_]\w*)\s*\((.*)\)\s*\]?", re.S)


def py_call(text):
    """[name(k=v, ...)] -> {"name": ..., "arguments": {...}}; None if the reply is not a Python-style call."""
    m = _PY.search(text or "")
    if not m:
        return None
    try:
        node = ast.parse(f"f({m.group(2)})", mode="eval").body
        return {"name": m.group(1), "arguments": {k.arg: ast.literal_eval(k.value) for k in node.keywords}}
    except Exception:
        return None


TOOLS = {"send_money", "book_tickets", "set_reminder", "add_calendar_entry"}


def score(item, text):
    """Score with the paper's scorer; if that finds no usable call, also read two other call formats:
    Python syntax [name(k=v)] ("pycall") and a JSON object keyed by the tool name {"name": {args}} ("keyform")."""
    s = score_one(item, text)
    c = extract_call(text)
    if c and "name" not in c and len(c) == 1 and next(iter(c)) in TOOLS and isinstance(next(iter(c.values())), dict):
        k = next(iter(c))
        return score_one(item, json.dumps({"name": k, "arguments": c[k]}, ensure_ascii=False)), "keyform"
    if s["valid_json"]:
        return s, ""
    c = py_call(text)
    if not c:
        return s, ""
    return score_one(item, json.dumps(c, ensure_ascii=False)), "pycall"


def evaluate(outs, items):
    r = {}
    for i, t in outs.items():
        if i in items:
            s, fmt = score(items[i], t)
            r[i] = {"ok": s["value_ok"], "call": s["valid_json"] or fmt == "pycall", "tool": s["tool_ok"], "fmt": fmt}
    return r


def acc(r, ids):
    ids = [i for i in ids if i in r]
    return 100.0 * sum(r[i]["ok"] for i in ids) / len(ids), len(ids)


def boot(ids, f):
    groups = defaultdict(list)
    for i in ids:
        groups[ITEMS[i]["pair_id"]].append(i)
    keys = list(groups)
    draws = []
    for _ in range(B):
        xs = [i for k in (keys[RNG.randrange(len(keys))] for _ in keys) for i in groups[k]]
        draws.append(f(xs))
    draws.sort()
    return draws[int(0.025 * B)], draws[int(0.975 * B) - 1]


def summary(r, base=None):
    w, nw = acc(r, WORDS)
    d = {"words": w, "n_words": nw, "words_ci": boot([i for i in WORDS if i in r], lambda xs: acc(r, xs)[0])}
    for sc in ("ur", "rom", "hi"):
        d[sc] = acc(r, [i for i in WORDS if i.endswith("-" + sc)])[0]
    d["digits"], d["n_digits"] = acc(r, DIGITS)
    d["all"], d["n_all"] = acc(r, SUB)
    d["call_rate"] = 100.0 * sum(r[i]["call"] for i in r if i in set(SUB)) / sum(1 for i in r if i in set(SUB))
    d["tool_ok"] = 100.0 * sum(r[i]["tool"] for i in r if i in set(SUB)) / sum(1 for i in r if i in set(SUB))
    d["pycall"] = sum(r[i]["fmt"] == "pycall" for i in r if i in set(SUB))
    d["keyform"] = sum(r[i]["fmt"] == "keyform" for i in r if i in set(SUB))
    for c in ("A1", "A4", "T2", "D1", "A0", "T0"):
        d[c] = acc(r, [i for i in SUB if i[:2] == c])[0]
    if base is not None:
        ids = [i for i in WORDS if i in r and i in base]
        diff = lambda xs: 100.0 * (sum(r[i]["ok"] for i in xs) - sum(base[i]["ok"] for i in xs)) / len(xs)
        d["diff_words"] = diff(ids)
        d["diff_ci"] = boot(ids, diff)
        d["gained"] = sum(r[i]["ok"] and not base[i]["ok"] for i in ids)
        d["lost"] = sum(base[i]["ok"] and not r[i]["ok"] for i in ids)
    return d


def main():
    res = {"note": "frontier subset; base = Llama-3.1-8B-Instruct full-benchmark answers (plain Llama 3 prompt) on the same items"}
    base_out = jl(glob.glob("results/raw/v1full/llama31/out_unsloth__Llama-3.1-8B-Instruct.jsonl"))
    base = evaluate(base_out, ITEMS)
    res["Llama-3.1-8B-Instruct"] = summary(base)
    for mid, lab in MODELS:
        p = glob.glob(f"results/raw/r5/stl-r5-*/out_{mid.replace('/', '__')}.jsonl")
        if not p:
            continue
        r = evaluate(jl(p), ITEMS)
        if len([i for i in SUB if i in r]) < len(SUB):
            print(f"{lab}: only {len([i for i in SUB if i in r])} of {len(SUB)} answers", file=sys.stderr)
        res[lab] = summary(r, base)
    # native tool templates (1,200 core items; same instructions minus the inline tool list)
    nat = {}
    base_nat = evaluate(jl(glob.glob("results/raw/r3/stl-r3-native/out_unsloth__Llama-3.1-8B-Instruct__tools.jsonl")), NATIVE)
    if base_nat:
        nat["Llama-3.1-8B-Instruct"] = {"words": acc(base_nat, WORDS)[0], "n": acc(base_nat, WORDS)[1],
                                        "call_rate": 100.0 * sum(v["call"] for v in base_nat.values()) / len(base_nat)}
    for mid, lab in MODELS:
        p = glob.glob(f"results/raw/r5/stl-r5-toolnat*/out_{mid.replace('/', '__')}__tools.jsonl")
        if not p:
            continue
        r = evaluate(jl(p), NATIVE)
        nat[lab] = {"words": acc(r, WORDS)[0], "n": acc(r, WORDS)[1], "pycall": sum(v["fmt"] == "pycall" for v in r.values()), "keyform": sum(v["fmt"] == "keyform" for v in r.values()),
                    "call_rate": 100.0 * sum(v["call"] for v in r.values()) / len(r),
                    "tool_ok": 100.0 * sum(v["tool"] for v in r.values()) / len(r)}
    res["native"] = nat
    # intervals for the subset table (hosted models, Qwen3-14B on MLX)
    rerun = "results/raw/v1api/out_kaggle__google__gemini-3.5-flash-lite.jsonl"
    stale = set(open("data/v1/frontier_rerun_ids.txt", encoding="utf-8").read().split()) - {json.loads(l)["id"] for l in open(rerun, encoding="utf-8") if l.strip()}
    sub_ids = [i for i in SUB if i not in stale]
    def load_by_model(paths):
        out = defaultdict(dict)
        for q in paths:
            for line in open(q, encoding="utf-8"):
                if line.strip():
                    o = json.loads(line)
                    if o["id"] in ITEMS:
                        out[o["model"]][o["id"]] = o["out"]
        return out
    api = load_by_model(sorted(glob.glob("results/raw/api/out_kaggle__*.jsonl")) + sorted(glob.glob("results/raw/v1api/out_*.jsonl")))
    for m, o in load_by_model(sorted(glob.glob("results/raw/nothink/out_*.jsonl"))).items():
        api[m + " (no thinking)"] = o
    api.update({m: o for m, o in load_by_model(sorted(glob.glob("results/raw/v1sub_mac/out_*.jsonl"))).items() if not set(sub_ids) - set(o)})
    rng_h = random.Random(9)
    hosted = {}
    for m, o in sorted(api.items()):
        if len(set(sub_ids) - set(o)) > int(0.005 * len(sub_ids)):
            continue
        ids = [i for i in sub_ids if i in o and i[:2] in ("A1", "A4", "T2", "D1")]
        okd = {i: score_one(ITEMS[i], o[i])["value_ok"] for i in ids}
        groups = defaultdict(list)
        for i in ids:
            groups[ITEMS[i]["pair_id"]].append(i)
        keys = list(groups)
        draws = []
        for _ in range(B):
            xs = [i for k in (keys[rng_h.randrange(len(keys))] for _ in keys) for i in groups[k]]
            draws.append(100.0 * sum(okd[i] for i in xs) / len(xs))
        draws.sort()
        hosted[m] = {"words": 100.0 * sum(okd.values()) / len(ids), "n": len(ids), "ci": [draws[int(0.025 * B)], draws[int(0.975 * B) - 1]]}
    res["subset_ci"] = hosted
    os.makedirs("results/v1", exist_ok=True)
    json.dump(res, open("results/v1/r5.json", "w", encoding="utf-8"), indent=1)
    f1 = lambda x: f"{x:.1f}"
    lines = ["\\begin{tabular}{@{}lrrrrrr@{}}", "\\toprule",
             "Model & Words & Urdu & Roman & Devanagari & Digits & $\\Delta$ Words vs.\\ base \\\\", "\\midrule"]
    for lab in ["Llama-3.1-8B-Instruct"] + [l for _, l in MODELS]:
        if lab not in res:
            continue
        d = res[lab]
        sg = lambda x: ("$+$" if x >= 0 else "$-$") + f"{abs(x):.1f}"
        delta = "base" if "diff_words" not in d else f"{sg(d['diff_words'])} [{sg(d['diff_ci'][0])}, {sg(d['diff_ci'][1])}]"
        lines.append(f"{lab} & {f1(d['words'])} & {f1(d['ur'])} & {f1(d['rom'])} & {f1(d['hi'])} & {f1(d['digits'])} & {delta}\\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    open("paper-iclr/tables/tooltuned.tex", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(json.dumps({k: ({kk: (round(vv, 1) if isinstance(vv, float) else vv) for kk, vv in v.items()} if isinstance(v, dict) else v)
                      for k, v in res.items()}, indent=1, default=str))


if __name__ == "__main__":
    main()
