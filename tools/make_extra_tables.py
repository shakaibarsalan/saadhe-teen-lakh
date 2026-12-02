"""Write the appendix tables of the extra analyses from results/v1/extra.json (run tools/analyze_extra.py first).
Numbers are never typed by hand.

usage: uv run python tools/make_extra_tables.py [outdir]   (default paper-iclr/tables)
"""
import json
import os
import sys

import ast
_src = open("tools/make_tables.py", encoding="utf-8").read()   # reuse its display names and order without running it
META = next(ast.literal_eval(n.value) for n in ast.parse(_src).body
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "META")

out = sys.argv[1] if len(sys.argv) > 1 else "paper-iclr/tables"
r = json.load(open("results/v1/extra.json", encoding="utf-8"))
key = lambda m: META.get(m, ("", "", 99))[2]
models = sorted(r["models"], key=key)

lines = ["\\begin{tabular}{@{}llrrrrrrrrrr@{}}", "\\toprule",
         "Model & Size & Words & No D1 & Call & All 10 & Digits & A0 grp. & A0 plain & JSON & Tool & Clustered CI\\\\", "\\midrule"]
for m in models:
    name, size, _ = META.get(m, (m, "", 99))
    a, v, g, c = r["all_word"][m], r["validity"][m], r["a0_format"][m], r["ci"][m]
    lines.append(f"{name} & {size} & {a['words4']:.1f} & {r['words3'][m]:.1f} & {r['call'][m]:.1f} & {a['words10']:.1f} & {a['digits']:.1f} & {g['grouped']:.1f} & {g['plain']:.1f} & "
                 f"{v['valid_json']:.1f} & {v['tool_ok']:.1f} & [{c['cluster'][0]:.1f}, {c['cluster'][1]:.1f}]\\\\")
mw, mg = r["all_word_mean"], r["a0_format_mean"]
mean = lambda xs: sum(xs) / len(xs)
mcall = mean([r["call"][m] for m in models])                       # round-3 reviewers: Mean row lacked Call/JSON/Tool
mjson = mean([r["validity"][m]["valid_json"] for m in models])
mtool = mean([r["validity"][m]["tool_ok"] for m in models])
lines += ["\\midrule", f"Mean & & {mw['words4']:.1f} & {r['words3_mean']:.1f} & {mcall:.1f} & {mw['words10']:.1f} & {mw['digits']:.1f} & {mg['grouped']:.1f} & {mg['plain']:.1f} & {mjson:.1f} & {mtool:.1f} & \\\\",
          "\\bottomrule", "\\end{tabular}"]
open(os.path.join(out, "extra_models.tex"), "w", encoding="utf-8").write("\n".join(lines) + "\n")

lines = ["\\begin{tabular}{@{}rrrrr@{}}", "\\toprule",
         "Quantity words & Items, main spellings only & Items with a variant & Accuracy, main & Accuracy, variant\\\\", "\\midrule"]
for k, v in sorted(r["roman_by_length"].items(), key=lambda kv: int(kv[0])):
    lab = f"{k}" if int(k) < 4 else "4+"
    lines.append(f"{lab} & {v['n_c']} & {v['n_v']} & {v['canonical']:.1f} & {v['variant']:.1f}\\\\")
lines += ["\\bottomrule", "\\end{tabular}"]
open(os.path.join(out, "extra_roman.tex"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("wrote extra_models.tex, extra_roman.tex")

lines = ["\\begin{tabular}{@{}llrrrrrr@{}}", "\\toprule",
         " & & \\multicolumn{3}{c}{past-tense items} & \\multicolumn{3}{c}{future-tense items}\\\\",
         "Model & Size & right & today & future & right & today & past\\\\", "\\midrule"]
for m in models:
    name, size, _ = META.get(m, (m, "", 99))
    d = r["d1_tense"][m]
    lines.append(f"{name} & {size} & {d['past'].get('right', 0):.1f} & {d['past'].get('today', 0):.1f} & {d['past'].get('future', 0):.1f} & "
                 f"{d['future'].get('right', 0):.1f} & {d['future'].get('today', 0):.1f} & {d['future'].get('past', 0):.1f}\\\\")
lines += ["\\bottomrule", "\\end{tabular}"]
open(os.path.join(out, "extra_d1.tex"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("wrote extra_d1.tex")
