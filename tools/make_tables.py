"""Write LaTeX tables for the full-benchmark results from results/v1/analysis.json
(run tools/analyze_v1.py first). Numbers are never typed by hand.

usage: PYTHONIOENCODING=utf-8 python tools/make_tables.py [outdir]   (default paper-iclr/tables)
"""
import json
import os
import sys

sys.path.insert(0, "tools")
out = sys.argv[1] if len(sys.argv) > 1 else "paper-iclr/tables"
os.makedirs(out, exist_ok=True)
res = json.load(open("results/v1/analysis.json", encoding="utf-8"))
META = {
    "Qwen/Qwen3-1.7B": ("Qwen3", "1.7B", 1), "Qwen/Qwen3-4B": ("Qwen3", "4B", 2), "Qwen/Qwen3-8B": ("Qwen3", "8B", 3),
    "Qwen/Qwen3.5-2B": ("Qwen3.5", "2B", 4), "Qwen/Qwen3.5-4B": ("Qwen3.5", "4B", 5), "Qwen/Qwen3.5-9B": ("Qwen3.5", "9B", 6),
    "google/gemma-4-E2B-it": ("Gemma 4", "E2B", 7), "google/gemma-4-E4B-it": ("Gemma 4", "E4B", 8),
    "google/gemma-4-12B-it": ("Gemma 4", "12B", 9),
    "Qwen/Qwen3-14B": ("Qwen3 (8-bit, MLX)", "14B", 3.5),
    "enstazao/Qalb-1.0-8B-Instruct": ("Qalb-1.0 (Urdu)", "8B", 10),
    "large-traversaal/Alif-1.0-8B-Instruct": ("Alif-1.0 (Urdu)", "8B", 11),
    "unsloth/Llama-3.1-8B-Instruct": ("Llama-3.1", "8B", 9.5),
    "nvidia/Nemotron-4-Mini-Hindi-4B-Instruct": ("Nemotron-Mini (Hindi)", "4B", 12),
    "kaggle:gpt-oss-120b": ("gpt-oss (open, default reasoning)", "120B MoE", 20),   # Kaggle proxy: no reasoning_effort sent (round 3)
    "kaggle:google/gemini-3.5-flash-lite": ("Gemini 3.5 Flash-Lite", "API", 21),
    "gemini:gemma-4-31b-it": ("Gemma 4 (open, free API)", "31B", 19),
    "kaggle:google/gemini-3.6-flash": ("Gemini 3.6 Flash (default thinking)", "API", 22),
    "kaggle:google/gemini-3.6-flash (no thinking)": ("Gemini 3.6 Flash (no thinking)", "API", 21.5),
}


# 95% intervals clustered by specification (tools/analyze_extra.py), wider than Wilson; round-0/1 reviewers asked for them
_extra = json.load(open("results/v1/extra.json", encoding="utf-8")) if os.path.exists("results/v1/extra.json") else {"ci": {}}


def row(m, r, ci=False):
    name, size, _ = META.get(m, (m, "", 99))
    lo, hi = _extra["ci"][m]["cluster"] if m in _extra.get("ci", {}) else r["words_ci"]
    w = f"{r['words']:.1f}" + (f" {{\\scriptsize[{lo:.1f}, {hi:.1f}]}}" if ci else "")
    b = r["by_script"]
    return f"{name} & {size} & {w} & {b['ur']:.1f} & {b['rom']:.1f} & {b['hi']:.1f} & {r['digits']:.1f} & {r['gap']:+.1f}\\\\"


key = lambda m: META.get(m, ("", "", 99))[2]
head = ("\\begin{tabular}{@{}llrrrrrr@{}}\n\\toprule\nModel & Size & Words & Urdu & Roman & Devanagari & Digits & Gap\\\\\n\\midrule\n")
full = head + "\n".join(row(m, res["complete"][m], ci=True) for m in sorted(res["complete"], key=key)) + "\n\\bottomrule\n\\end{tabular}\n"
open(f"{out}/full_v1.tex", "w", encoding="utf-8").write(full)
# subset table: only the models without a full run (the open models are within one point of Table 2 there, so
# repeating them duplicated Table 2; round-0 reviewer)
sub = head + "\n".join(row(m, res["subset"][m]) for m in sorted(res["subset"], key=key) if m not in res["complete"]) + "\n\\bottomrule\n\\end{tabular}\n"
open(f"{out}/subset_v1.tex", "w", encoding="utf-8").write(sub)

# category x script means over complete open models
cats = sorted({k.split("|")[0] for r in res["complete"].values() for k in r["cells"]})
ms = list(res["complete"])
lines = ["\\begin{tabular}{@{}lrrrrr@{}}", "\\toprule", "Category & Urdu & Roman & Devanagari & min & max\\\\", "\\midrule"]
for c in cats:
    v = {s: sum(res["complete"][m]["cells"][f"{c}|{s}"] for m in ms) / len(ms) for s in ("ur", "rom", "hi")}
    per = [sum(res["complete"][m]["cells"][f"{c}|{s}"] for s in ("ur", "rom", "hi")) / 3 for m in ms]
    lines.append(f"{c.split('_')[0]} & {v['ur']:.1f} & {v['rom']:.1f} & {v['hi']:.1f} & {min(per):.1f} & {max(per):.1f}\\\\")
lines += ["\\bottomrule", "\\end{tabular}"]
open(f"{out}/categories_v1.tex", "w", encoding="utf-8").write("\n".join(lines) + "\n")

# error taxonomy: top 2 error types per word category, open models (share of that category's errors)
lines = ["\\begin{tabular}{@{}lp{0.78\\linewidth}@{}}", "\\toprule", "Category & Most frequent error types (share of errors, open models)\\\\", "\\midrule"]
for c in cats:
    t = res["taxonomy_open"].get(c, {})
    tot = sum(t.values())
    if not tot or c.startswith(("A0", "T0", "D0")):
        continue
    top = sorted(t.items(), key=lambda x: -x[1])[:3]
    lines.append(f"{c.split('_')[0]} & " + "; ".join(f"{e.replace('<->', '$\\leftrightarrow$').replace('x10^k', '$\\times10^k$').replace('_', ' ')} {100*k/tot:.0f}\\%" for e, k in top) + "\\\\")
lines += ["\\bottomrule", "\\end{tabular}"]
open(f"{out}/taxonomy_v1.tex", "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("tables written to", out, "| complete:", len(res["complete"]), "| subset:", len(res["subset"]))
