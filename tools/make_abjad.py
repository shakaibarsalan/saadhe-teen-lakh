"""Build the AbjadNLP 2027 (COLING 2027 workshop) version of Paper B from paper-iclr/main.tex, so the ICLR draft stays the
single source of the text.

AbjadNLP 2027 rules (abjadnlp.com/abjad2027.html + author-policy.html, read 29 Nov 2026):
  direct submission deadline 5 Jan 2027 (ARR commitment TBA), notification 6 Feb, camera-ready 5 Mar; COLING 2027, Macau,
  9-14 May 2027. Long papers up to 8 pages of main content, short up to 4, references excluded; a dedicated Limitations
  section is required (outside the limit, as in ARR). Official ACL style files (paper/acl.sty and acl_natbib.bst are
  byte-identical to acl-org/acl-style-files master, checked 29 Nov), [review] option, fully anonymised (double-blind).
  Portal TBA.

What changes from the ICLR draft
  - ACL two-column [review] format; fonts by file name (TeX Gyre Termes/Cursor, Amiri, Shobhika), as in the arXiv build;
  - "Anonymous ACL submission" (the style prints it), no repository link, release in the future tense;
  - wide tables become table* (full width); the figure fills one column;
  - one sentence that frames the paper for an Arabic-script workshop (Urdu as the focus, Devanagari as the parallel
    control, Roman Urdu as the Arabizi-like way users type);
  - Limitations kept as required; the AI-use, ethics and reproducibility statements merged into one unnumbered
    "Ethical considerations" section after it (ACL places ethics after Limitations, outside the page limit).
Output: paper-abjad/main.tex (generated: do not edit by hand) + main.pdf. The script fails if the main content (up to the
end of the Conclusion) runs past page 8.

Usage (from saadhe-teen-lakh/):  export PATH=/Library/TeX/texbin:$PATH; python3 tools/make_abjad.py
"""
import re
import shutil
import subprocess
import os
import time
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICLR = ROOT / "paper-iclr"
OUT = ROOT / "paper-abjad"
PAGE_LIMIT = 8

FONTS = ("\\setmainfont{texgyretermes-regular.otf}[BoldFont=texgyretermes-bold.otf,ItalicFont=texgyretermes-italic.otf,"
         "BoldItalicFont=texgyretermes-bolditalic.otf]\n"
         "\\setmonofont{texgyrecursor-regular.otf}[BoldFont=texgyrecursor-bold.otf,ItalicFont=texgyrecursor-italic.otf,"
         "BoldItalicFont=texgyrecursor-bolditalic.otf]\n")
NARROW_TABLES = {"tab:cats"}   # stay one column wide; every other table becomes table*


def run(cmd, cwd):
    # anonymous build: PDF timestamps in UTC, so the metadata carries no local time-zone offset
    env = dict(os.environ, SOURCE_DATE_EPOCH=str(int(time.time())), FORCE_SOURCE_DATE="1", TZ="UTC")
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace", env=env)
    return r.returncode, r.stdout + r.stderr


def rep(tex, a, b):
    assert tex.count(a) == 1, f"expected once: {a[:70]!r}"
    return tex.replace(a, b)


def widen_tables(tex):
    def one(m):
        body = m.group(0)
        lab = re.search(r"\\label\{([^}]+)\}", body)
        if lab and lab.group(1) in NARROW_TABLES:
            body = body.replace("\\begin{tabular}{@{}llr@{}}", "\\begin{tabular}{@{}l>{\\raggedright\\arraybackslash}p{0.63\\columnwidth}r@{}}", 1)
            return body.replace("\\centering\\small\n", "\\centering\\small\\setlength{\\tabcolsep}{3pt}\n", 1)
        return body.replace("\\begin{table}", "\\begin{table*}", 1).replace("\\end{table}", "\\end{table*}")
    return re.sub(r"\\begin\{table\}.*?\\end\{table\}", one, tex, flags=re.S)


# AbjadNLP abstract, at most 200 words counted as round 3 did (whitespace-separated tokens of the LaTeX source).
# Same claims and numbers as the ICLR/arXiv abstract, which stays longer. If that abstract changes,
# ICLR_ABSTRACT no longer matches and the build stops: update ACL_ABSTRACT to match first.
ICLR_ABSTRACT = r"""Agents in Pakistan and India must turn number words into tool arguments: \rom{paune do lakh} is 175{,}000, \rom{dopahar saadhe teen baje} is 15:30, and \rom{kal} is yesterday or tomorrow by tense.
Tool-calling benchmarks give such values mostly as digits or as text to copy.
We present \textsc{Saadhe Teen Lakh}, a grammar-generated benchmark of 9{,}750 single-turn tool-call requests in Urdu, Roman Urdu and Hindi (Devanagari) that spell out irregular numerals, fractional multipliers, lakh/crore scales, clock times and tense-dependent day words, with exact, parser-checked golds.
Thirteen open 1.7--12B models get only 3--62\% of these values right; on the number items, rewriting just the quantity in digits lifts them from 9--62 to 93--100\%; Roman Urdu is the weakest script for eleven of them, partly because of its spelling variants.
On a subset, the open-weight Gemma~4 31B reaches 91.5\%, Gemini 3.6 Flash 98.8\% without thinking, and gpt-oss-120b 55.5\% at the provider's default settings.
Under a prompt that asks for one call, almost every error is a well-formed call that would run with a wrong value: a misread numeral, a dropped or misapplied fraction, \rom{kal} resolved as today.
A reference table helps two small general models more with clock times and day words than with amounts, and thinking helps Qwen3 most with day words; listing only the request's numerals lifts Qwen3-8B's irregular numerals from 4 to 95\% (not Gemma~4 E2B's), and an in-vocabulary normaliser, an upper bound, reaches 94--100\%.
A LoRA adapter trained on a few thousand generated items lifts Qwen3-8B from 25.5 to 94.3\% on same-grammar items, but held-out numerals reach only 51--56\%, so training on the generator inflates the score."""
ACL_ABSTRACT = r"""Agents in Pakistan and India must turn number words into tool arguments: \rom{paune do lakh} is 175{,}000, \rom{dopahar saadhe teen baje} is 15:30, and \rom{kal} is yesterday or tomorrow by tense.
Tool-calling benchmarks give such values as digits or copyable text.
\textsc{Saadhe Teen Lakh} is a grammar-generated benchmark of 9{,}750 single-turn tool-call requests in Urdu, Roman Urdu and Hindi spelling out irregular numerals, fractions, lakh/crore scales, clock times and tense-dependent day words, with exact, parser-checked golds.
Thirteen open 1.7--12B models get 3--62\% of these values right; digits instead of words lift number items from 9--62 to 93--100\%; Roman Urdu is weakest for eleven, partly through spelling variants.
On a subset, open-weight Gemma~4 31B reaches 91.5\%, Gemini 3.6 Flash 98.8\% without thinking, gpt-oss-120b 55.5\% by default.
Asked for one call, models err with well-formed calls.
A reference table helps two small models more on clock times and day words than amounts, thinking helps Qwen3 most on day words, and listing only the request's numerals lifts Qwen3-8B's irregular numerals from 4 to 95\% (not Gemma~4 E2B's); an in-vocabulary normaliser reaches 94--100\%.
LoRA training on generated items lifts Qwen3-8B from 25.5 to 94.3\% on same-grammar items, but held-out numerals reach only 51--56\%."""


def make_abjad(tex):
    tex = rep(tex, "\\documentclass{article}\n\\usepackage{iclr2027_conference}\n",
              "\\documentclass[11pt]{article}\n\\usepackage[review]{acl}\n")
    tex = rep(tex, "\\setmainfont{Times New Roman}\n\\setmonofont{Courier New}[Scale=0.9]\n", FONTS)
    tex = rep(tex, "\\newfontfamily\\urdufont[Script=Arabic]{Times New Roman}\n", "\\newfontfamily\\urdufont{Amiri-Regular.ttf}[Script=Arabic]\n")
    tex, n = re.subn(r"\\IfFontExistsTF\{Nirmala UI\}\{[^\n]*\n",
                     "\\\\newfontfamily\\\\hindifont{Shobhika-Regular.otf}[Script=Devanagari,Scale=0.9]\n", tex)
    assert n == 1
    tex = rep(tex, "\\usepackage{hyperref}\n", "")            # acl.sty loads hyperref itself
    tex = rep(tex, "\\author{Anonymous authors\\\\Paper under double-blind review}", "\\author{Anonymous submission}")
    tex = rep(tex, "\\title{Saadhe Teen Lakh: Do LLM Agents Turn\\\\Urdu and Hindi Numbers, Money and Clock Times\\\\into Correct Tool Arguments?}",
              "\\title{Saadhe Teen Lakh: Do LLM Agents Turn Urdu and Hindi Numbers,\\\\Money and Clock Times into Correct Tool Arguments?}")
    # 200-word abstract (see ACL_ABSTRACT)
    i0 = tex.index("\\begin{abstract}\n") + len("\\begin{abstract}\n")
    i1 = tex.index("\\end{abstract}")
    assert tex[i0:i1].strip() == ICLR_ABSTRACT, "ICLR abstract changed: update ACL_ABSTRACT in tools/make_abjad.py"
    assert len(ACL_ABSTRACT.split()) <= 200, len(ACL_ABSTRACT.split())
    tex = tex[:i0] + ACL_ABSTRACT + "\n" + tex[i1:]
    # framing for an Arabic-script workshop
    tex = rep(tex, "none of these benchmarks is built around number words that the agent must convert into a value.\n",
              "none of these benchmarks is built around number words that the agent must convert into a value. Urdu is our focus: the same items in Devanagari Hindi "
              "give a parallel version in a better-resourced script and variety, and Roman Urdu is to Urdu what Arabizi is to Arabic.\n")
    # anonymous review: no links, future tense
    tex, n = re.subn(r"\n\\todo\{release links\.\}\n", "\n", tex)
    assert n == 1
    tex = rep(tex, "The benchmark, the generator and every raw model output are released so that other normalisers and training on real speech can be tested on the same items.",
              "We will release the benchmark, generator and raw outputs.")
    tex = rep(tex, "\\newcommand{\\todo}[1]{}\n", "")
    # figure: one column
    tex = rep(tex, "\\includegraphics[width=0.8\\linewidth]{figs/scaling_v1.pdf}", "\\includegraphics[width=\\columnwidth]{figs/scaling_v1.pdf}")
    tex = widen_tables(tex)
    # statements after Limitations -> one "Ethical considerations" section
    a = tex.index("\\section*{AI use statement}")
    b = tex.index("\\bibliography{")
    stm = tex[a:b]
    ai = stm[stm.index("In this work we used"):stm.index("\\section*{Ethics statement}")]
    ai = ai.replace("for the following tasks for which the ICLR 2027 policy requires disclosure:", "for the following tasks:")
    ai = ai.replace("Among the tasks with recommended disclosure, the assistant", "In addition, the assistant")
    ai = ai.replace("which are released with the benchmark, and", "which will be released with the benchmark, and")
    eth = stm[stm.index("\\section*{Ethics statement}") + len("\\section*{Ethics statement}"):stm.index("\\section*{Reproducibility statement}")]
    repro = stm[stm.index("\\section*{Reproducibility statement}") + len("\\section*{Reproducibility statement}"):]
    repro = repro.replace("quoted in the text are released.", "quoted in the text will be released.")
    new = ("\\section*{Ethical considerations}\n" + eth.strip() + "\n" + repro.strip() + "\n\n"
           "\\paragraph{Use of AI assistants.}\n" + "\n".join(l for l in ai.strip().split("\n") if not l.lstrip().startswith("%")) + "\n\n")
    tex = tex[:a] + new + tex[b:]
    tex = rep(tex, "\\bibliography{../paper/references}\n\\bibliographystyle{iclr2027_conference}\n", "\\bibliography{references}\n")
    for bad in ("\\todo", "TODO", "iclr", "Times New Roman", "Nirmala", "Kohinoor", "Anonymous authors"):
        assert bad not in "\n".join(l for l in tex.split("\n") if not l.lstrip().startswith("%")), bad
    return tex


def main():
    tex = (ICLR / "main.tex").read_text(encoding="utf-8")
    out = make_abjad(tex)
    OUT.mkdir(exist_ok=True)
    (OUT / "main.tex").write_text("% AbjadNLP 2027 version, GENERATED by tools/make_abjad.py from paper-iclr/main.tex. Do not edit by hand.\n"
                                  + out, encoding="utf-8")
    # lineno.sty v5.4 (TeX Live 2024 final, LPPL): v5.7 (Feb 2026, TeX Live 2025/2026) puts the ACL review ruler of
    # one column inside the other column (found by the round-0 reviewer, 1 Dec). A local copy wins over the system one.
    for f in ("acl.sty", "acl_natbib.bst", "references.bib", "lineno.sty"):
        shutil.copy(ROOT / "paper" / f, OUT / f)
    for d in ("tables", "figs"):
        if (OUT / d).exists():
            shutil.rmtree(OUT / d)
        shutil.copytree(ICLR / d, OUT / d)
    # four xelatex passes: lineno's pagewise ("switch") mode reads each line's column from the .aux of the previous
    # pass, so after edits the ruler needs one more pass than the references do
    for cmd in (["xelatex", "-interaction=nonstopmode", "main.tex"], ["bibtex", "main"],
                ["xelatex", "-interaction=nonstopmode", "main.tex"], ["xelatex", "-interaction=nonstopmode", "main.tex"],
                ["xelatex", "-interaction=nonstopmode", "main.tex"]):
        rc, log = run(cmd, OUT)
    full = (OUT / "main.log").read_text(encoding="utf-8", errors="replace")
    bad = [l for l in full.splitlines() if l.startswith("!") or "Missing character" in l or "There were undefined" in l]
    if bad:
        sys.exit("build problems: " + " | ".join(bad[:8]))
    pages = int(re.search(r"Output written on main\.pdf \((\d+) pages", full).group(1))
    # where does the main content end? Limitations starts on page `lim`; if text precedes it there, content ends on `lim`
    rc, js = run(["/opt/homebrew/bin/uv", "run", "-q", "--with", "pymupdf", "python", "-c",
                  "import pymupdf,re;d=pymupdf.open('main.pdf')\n"
                  "for i,p in enumerate(d):\n"
                  "    t=chr(10).join(l for l in p.get_text().split(chr(10)) if not l.strip().isdigit())\n"
                  "    k=t.find('Limitations'+chr(10)+'Items are synthetic')\n"
                  "    if k>=0: print('LIM',i+1,len(''.join(l.strip() for l in t[:k].split(chr(10)))))"], OUT)
    m = re.search(r"LIM (\d+) (\d+)", js)
    # the review ruler (gray 8pt sans, 3 digits) must sit in the page margins, not over the text (lineno v5.7 bug)
    rc, rj = run(["/opt/homebrew/bin/uv", "run", "-q", "--with", "pymupdf", "python", "-c",
                  "import pymupdf,re;d=pymupdf.open('main.pdf');w=d[0].rect.width;n=bad=0\n"
                  "for p in d:\n"
                  "  for b in p.get_text('dict')['blocks']:\n"
                  "    for l in b.get('lines',[]):\n"
                  "      for sp in l['spans']:\n"
                  "        if re.fullmatch(r'\\d{3}',sp['text'].strip()) and sp['size']<8.5 and sp['color']!=0:\n"
                  "          n+=1; bad+= 60<sp['bbox'][0]<w-60\n"
                  "print('RULER',n,bad)"], OUT)
    nrul, nbad = map(int, re.search(r"RULER (\d+) (\d+)", rj).groups())
    if nrul == 0 or nbad:
        sys.exit(f"line-number ruler problem: {nrul} numbers, {nbad} inside the text area")
    lim, before = int(m.group(1)), int(m.group(2))
    content_end = lim if before > 0 else lim - 1   # ANY text before Limitations on that page is main content (round-1 reviewer caught a 1-line spill)
    print(f"paper-abjad/main.pdf: {pages} pages; main content ends on page {content_end} (limit {PAGE_LIMIT}); Limitations starts on page {lim}")
    if content_end > PAGE_LIMIT:
        sys.exit(f"OVER THE LIMIT: main content ends on page {content_end} > {PAGE_LIMIT}")


if __name__ == "__main__":
    main()
