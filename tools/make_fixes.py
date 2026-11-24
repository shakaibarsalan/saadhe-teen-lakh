"""Build the items for the fixes experiment (inference-time fixes, no training).

Items: the frontier-subset items of the four word categories (A1, A4, T2, D1; 300 each = 1,200).
Conditions (the id gets a suffix; gold and target field are unchanged):
  #plain  the unchanged item (same-kernel baseline)
  #table  the system prompt ends with a reference table in the item's own script, built from
          src/stl/lexicon.py: numerals 1-99, scales, fractions, clock rules and the kal/parson rule
  #itn    a rule-based normaliser front-end (stl.normalize) rewrites the number words of the request
          as digits before the model sees it, in the format of the digit controls (A0: "5750 rupay",
          T0: "shaam 6:45 baje"). A1, A4, T2 only (deixis has no digit form). Because the normaliser
          shares the benchmark's lexicon, this is an in-vocabulary upper bound for rule-based normalisers.

usage: PYTHONPATH=src python tools/make_fixes.py   ->  data/v1/fixes/items_fixes.jsonl (+ stats)
"""
import gzip
import json
import os
import re
import sys

sys.path.insert(0, "src")
from stl.lexicon import NUM, WORD, DAYPART_HOURS, fix_urdu, nfc  # noqa: E402
from stl.normalize import REVERSE, _MAXW, _DIG, parse_amount, parse_time  # noqa: E402

CATS = ("A1", "A4", "T2", "D1")
ITN_CATS = ("A1", "A4", "T2")
AMOUNT_KEYS = {"sau", "hazaar", "lakh", "crore", "sawa", "saadhe", "paune", "derh", "dhai"}
CLOCK_END = {"baje", "bajkar", "bajne_mein", "minute"}


def f(key, s, all_forms=False):
    fs = (NUM if isinstance(key, int) else WORD)[key][s]
    return " / ".join(fs) if all_forms else fs[0]


def table(s):
    """Reference block for script s ('ur', 'rom', 'hi'). Roman lists every attested spelling."""
    allf = s == "rom"
    nums = "; ".join(f"{n} = {f(n, s, allf)}" for n in range(1, 100))
    w = lambda k: f(k, s, allf)  # noqa: E731
    return "\n".join([
        "Reference for reading numbers, times and days in the request:",
        f"Numbers: {nums}.",
        f"Scales: {w('sau')} = 100; {w('hazaar')} = 1,000; {w('lakh')} = 100,000; {w('crore')} = 10,000,000. "
        f"Numbers before a scale multiply it, e.g. 39 {f('hazaar', s)} = 39000.",
        f"Fractions: {w('sawa')} X = X + 1/4; {w('saadhe')} X = X + 1/2; {w('paune')} X = X - 1/4; "
        f"{w('derh')} = 1.5; {w('dhai')} = 2.5. The fraction applies to the number and the scale after it, "
        f"e.g. {f('paune', s)} {f(2, s)} {f('lakh', s)} = 1.75 x 100,000 = 175000; "
        f"{f('saadhe', s)} {f(3, s)} {f('hazaar', s)} = 3500.",
        f"Clock: {w('subah')} = morning (5-11 -> 05:00-11:00); {w('dopahar')} = afternoon (12 and 1-3 -> 12:00-15:00); "
        f"{w('shaam')} = evening (4-7 -> 16:00-19:00); {w('raat')} = night (8-11 -> 20:00-23:00). "
        f"X {w('baje')} = X o'clock; {f('sawa', s)} X {f('baje', s)} = X:15; {f('saadhe', s)} X {f('baje', s)} = X:30; "
        f"{f('paune', s)} X {f('baje', s)} = (X-1):45, e.g. {f('shaam', s)} {f('paune', s)} {f(7, s)} {f('baje', s)} = 18:45; "
        f"{f('derh', s)} {f('baje', s)} = 1:30; {f('dhai', s)} {f('baje', s)} = 2:30; "
        f"X {w('bajkar')} Y {w('minute')} = X:Y; X {w('bajne_mein')} Y {w('minute')} = (X-1):(60-Y).",
        f"Days: {w('aaj')} = today; {w('kal')} = yesterday if the sentence is in the past tense, tomorrow if it is "
        f"in the future tense; {w('parson')} = two days before (past tense) or two days after (future tense).",
    ])


WORD_RE = re.compile(r"\d[\d,]*(?:\.\d+)?|[^\s\d،,.!?:;]+")


def lex_tokens(text):
    """Greedy longest-match over the lexicon like stl.normalize.tokenize, but keeping character spans."""
    norm = fix_urdu(text) if re.search(r"[؀-ۿ]", text) else nfc(text)
    words = [(m.group(0).lower(), m.start(), m.end()) for m in WORD_RE.finditer(norm)]
    out, i = [], 0
    while i < len(words):
        for w in range(min(_MAXW, len(words) - i), 0, -1):
            cand = " ".join(x[0] for x in words[i:i + w])
            if cand in REVERSE:
                out.append((REVERSE[cand], words[i][1], words[i + w - 1][2]))
                i += w
                break
            if w == 1 and _DIG.match(cand):
                out.append(("#digit", words[i][1], words[i][2]))
                i += 1
                break
        else:
            out.append((None, words[i][1], words[i][2]))
            i += 1
    return norm, out


def is_amount(k):
    return (isinstance(k, int) and not isinstance(k, bool)) or k in AMOUNT_KEYS


def itn(text):
    """Rewrite every number-word span as digits. Returns (new_text, list of (span, value))."""
    norm, toks = lex_tokens(text)
    reps, i = [], 0
    while i < len(toks):
        if is_amount(toks[i][0]):
            j = i
            while j + 1 < len(toks) and is_amount(toks[j + 1][0]):
                j += 1
            dp = toks[i - 1][0] if i > 0 and toks[i - 1][0] in DAYPART_HOURS else None
            if dp is not None and j + 1 < len(toks) and toks[j + 1][0] in CLOCK_END:   # clock time
                e = j + 1
                if toks[e][0] in ("bajkar", "bajne_mein"):   # "X baj kar Y minute"
                    while e + 1 < len(toks) and (is_amount(toks[e + 1][0]) or toks[e + 1][0] == "minute"):
                        e += 1
                start, end = toks[i - 1][1], toks[e][2]
                hhmm = parse_time(norm[start:end])
                h24, mm = int(hhmm[:2]), hhmm[3:]
                h12 = h24 - 12 if h24 > 12 else h24
                new = f"{norm[toks[i - 1][1]:toks[i - 1][2]]} {h12}:{mm} {norm[toks[e][1]:toks[e][2]] if toks[e][0] == 'baje' else WORD['baje'][scr(norm)][0]}"
                reps.append((start, end, new, hhmm))
                i = e + 1
                continue
            start, end = toks[i][1], toks[j][2]
            if i == j and toks[i][0] == 2 and verb_do(norm, end):   # "kar do", "bhej do": the verb, not 2
                i += 1
                continue
            val = parse_amount(norm[start:end])
            reps.append((start, end, str(val), val))
            i = j + 1
            continue
        i += 1
    out = norm
    for start, end, new, _ in sorted(reps, reverse=True):
        out = out[:start] + new + out[end:]
    return out, [(norm[s:e], v) for s, e, _, v in reps]


CLAUSE_END_WORDS = {"please", "plz", "pls", "پلیز", "प्लीज़", "प्लीज", "na", "نا", "ना", "yaar", "یار", "यार", "jaldi", "جلدی", "जल्दी"}


def verb_do(norm, end):
    """A lone do/دو/दो ending its clause (end of text, punctuation, or a word like 'please') is the
    imperative 'give' ("bhej do", "kar do"), not the number 2."""
    rest = norm[end:]
    if not rest.strip() or re.match(r"\s*[،,.!?;]", rest):
        return True
    nxt = re.match(r"\s*([^\s،,.!?;]+)", rest)
    return bool(nxt) and nxt.group(1).lower() in CLAUSE_END_WORDS


def scr(text):
    if re.search(r"[؀-ۿ]", text):
        return "ur"
    if re.search(r"[ऀ-ॿ]", text):
        return "hi"
    return "rom"


def main():
    items = {}
    for line in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8"):
        it = json.loads(line)
        items[it["id"]] = it
    subset = [l.strip() for l in open("data/v1/frontier_subset_ids.txt", encoding="utf-8") if l.strip()]
    sel = [items[i] for i in subset if i[:2] in CATS]
    out, n_itn, bad = [], 0, []
    tables = {s: table(s) for s in ("ur", "rom", "hi")}
    for it in sel:
        out.append({**it, "id": it["id"] + "#plain"})
        out.append({**it, "id": it["id"] + "#table", "system": it["system"] + "\n\n" + tables[it["script"]]})
        if it["id"][:2] in ITN_CATS:
            new_user, spans = itn(it["user"])
            gold = it["gold"]["arguments"][it["target_field"]]
            got = [v for _, v in spans]
            if len(spans) != 1 or str(got[0]) != str(gold):
                bad.append((it["id"], it["user"], spans, gold))
                continue
            out.append({**it, "id": it["id"] + "#itn", "user": new_user})
            n_itn += 1
    os.makedirs("data/v1/fixes", exist_ok=True)
    with open("data/v1/fixes/items_fixes.jsonl", "w", encoding="utf-8") as fo:
        for it in out:
            fo.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(f"selected {len(sel)} items; wrote {len(out)} (plain {len(sel)}, table {len(sel)}, itn {n_itn})")
    print(f"normaliser mismatches: {len(bad)}")
    for b in bad[:10]:
        print("  ", b)
    for s in ("ur", "rom", "hi"):
        print(f"table[{s}]: {len(tables[s])} chars")


if __name__ == "__main__":
    main()
