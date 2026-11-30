"""Appendix tables with the full lexicon and all sentence templates in the three scripts (round-1 reviewer: "the
lexicon and templates exist only in the supplement"). Generated from src/stl/lexicon.py and src/stl/templates.py.

usage: python3 tools/make_lexicon_tables.py  ->  paper-iclr/tables/lexicon_{1,2,3}.tex, lexicon_words.tex, templates.tex
"""
import sys
from pathlib import Path

sys.path.insert(0, "src")
from stl import templates as T  # noqa: E402
from stl.lexicon import NUM, WORD  # noqa: E402

OUT = Path("paper-iclr/tables")


def esc(s):
    return s.replace("_", "\\_").replace("{", "\\{").replace("}", "\\}")


def roman(forms):
    return "\\rom{" + forms[0] + "}" + (" (" + ", ".join(forms[1:]) + ")" if len(forms) > 1 else "")


def lex_rows(keys, table):
    return [f"{k} & \\ur{{{' / '.join(table[k]['ur'])}}} & {roman(table[k]['rom'])} & \\hi{{{' / '.join(table[k]['hi'])}}}\\\\"
            for k in keys]


head = ("\\begin{tabular}{@{}rp{0.2\\linewidth}p{0.4\\linewidth}p{0.2\\linewidth}@{}}\n\\toprule\n"
        "& Urdu & Roman Urdu (main form, then variants) & Devanagari\\\\\n\\midrule\n")
for part, (a, b) in enumerate(((1, 33), (34, 66), (67, 99)), 1):
    (OUT / f"lexicon_{part}.tex").write_text(head + "\n".join(lex_rows(range(a, b + 1), NUM)) + "\n\\bottomrule\n\\end{tabular}\n",
                                             encoding="utf-8")
words = [k for k in WORD]
(OUT / "lexicon_words.tex").write_text(
    head.replace("\\begin{tabular}{@{}rp", "\\begin{tabular}{@{}lp") +
    "\n".join(f"\\texttt{{{esc(k)}}} & \\ur{{{' / '.join(WORD[k]['ur'])}}} & {roman(WORD[k]['rom'])} & \\hi{{{' / '.join(WORD[k]['hi'])}}}\\\\"
              for k in words) + "\n\\bottomrule\n\\end{tabular}\n", encoding="utf-8")

# placeholders become single capital letters: inside right-to-left Urdu a multi-letter Latin word would be reversed
PH = {"{NAME}": "N", "{AMT}": "A", "{EVENT}": "E", "{N}": "Q", "{DAY}": "D", "{TIME_P}": "T", "{TIME}": "T", "{TASK}": "K",
      "{PLACE}": "P", "{PERSON}": "R"}


def ph(x):
    for k, v in PH.items():
        x = x.replace(k, v)
    return x


rows = []
for tool, tab in (("send", T.T_SEND), ("tix", T.T_TICKETS), ("rem", T.T_REMIND), ("cal", T.T_CAL)):
    for i in range(len(tab["rom"])):
        r, u, h = tab["rom"][i], tab["ur"][i], tab["hi"][i]
        if isinstance(r, tuple):   # calendar: past / future minimal pair
            r, u, h = " / ".join(r), " / ".join(u), " / ".join(h)
        rows.append(f"\\texttt{{{tool}{i}}} & {esc(ph(r))} & \\ur{{{esc(ph(u))}}} & \\hi{{{esc(ph(h))}}}\\\\")
(OUT / "templates.tex").write_text(
    "\\begin{tabular}{@{}lp{0.27\\linewidth}p{0.27\\linewidth}p{0.27\\linewidth}@{}}\n\\toprule\n"
    "Template & Roman Urdu & Urdu & Devanagari\\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n",
    encoding="utf-8")
print("wrote lexicon_1..3, lexicon_words, templates:", len(rows), "templates")
