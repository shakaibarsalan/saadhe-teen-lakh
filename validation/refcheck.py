"""Compare the lexicon against public references.

- CLDR RBNF spellout-cardinal for hi and ur (unicode-org/cldr main, fetched 18 Nov 2026)
- Wikipedia "Hindustani numerals" romanization grid (API parse, fetched 18 Nov 2026)
Writes validation/refcheck.json.
"""
import html, json, re, sys, unicodedata
sys.path.insert(0, "src")
from stl.lexicon import NUM, fix_urdu, nfc

def cldr(lang):
    t = open(f"validation/refs/cldr_{lang}.xml", encoding="utf-8").read()
    body = t.split("%spellout-cardinal:")[1].split("%spellout-ordinal")[0]
    out = {}
    for m in re.finditer(r"^\s*(\d+):\s*([^;<=>\[]+);", body, re.M):
        n = int(m.group(1))
        if 1 <= n <= 99:
            w = m.group(2).strip()
            out[n] = fix_urdu(w) if lang == "ur" else nfc(w)
    return out

def wiki():
    h = json.load(open("validation/refs/wp_hindustani.json", encoding="utf-8"))["parse"]["text"]
    t = re.findall(r"<table.*?</table>", h, re.S)[2]
    rows = re.findall(r"<tr.*?</tr>", t, re.S)
    cells = [[re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
              for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)] for r in rows]
    head = cells[0][1:]  # offsets
    out = {}
    for r in cells[1:]:
        base = int(r[0].replace("+", ""))
        for off, w in zip(head, r[1:]):
            n = base + int(off.replace("−", "-").replace("+", ""))
            if 1 <= n <= 99 and w:
                out[n] = w.split(",")[0].strip()
    return out

def skel(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.replace("ch", "c").replace("sh", "s").replace("w", "v")
    s = re.sub(r"([bcdgjkpt])h", r"\1", s)        # drop aspiration
    s = re.sub(r"(.)\1+", r"\1", s)                 # geminates
    s = re.sub(r"[aeiouy]+", "a", s)                # vowel quality
    return s

ch, cu, wk = cldr("hi"), cldr("ur"), wiki()
res = []
for n in range(1, 100):
    by = NUM[n]
    r = {"n": n,
         "ur_canon": by["ur"][0], "ur_cldr": cu.get(n), "ur_canon_match": by["ur"][0] == cu.get(n),
         "ur_cldr_in_forms": cu.get(n) in by["ur"],
         "hi_canon": by["hi"][0], "hi_cldr": ch.get(n), "hi_canon_match": by["hi"][0] == ch.get(n),
         "hi_cldr_in_forms": ch.get(n) in by["hi"],
         "rom_canon": by["rom"][0], "wiki_rom": wk.get(n),
         "rom_skel_match": bool(wk.get(n)) and skel(by["rom"][0]) == skel(wk[n]),
         "rom_any_skel_match": bool(wk.get(n)) and any(skel(f) == skel(wk[n]) for f in by["rom"])}
    res.append(r)
json.dump(res, open("validation/refcheck.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
sys.stdout.reconfigure(encoding="utf-8")
print("CLDR/Wiki coverage:", len(cu), len(ch), len(wk))
for k in ("ur_canon_match", "ur_cldr_in_forms", "hi_canon_match", "hi_cldr_in_forms", "rom_skel_match", "rom_any_skel_match"):
    print(k, sum(r[k] for r in res), "/ 99")
for r in res:
    if not r["ur_canon_match"]:
        print("UR", r["n"], r["ur_canon"], "| CLDR", r["ur_cldr"], "| in forms" if r["ur_cldr_in_forms"] else "| NOT in forms")
for r in res:
    if not r["hi_canon_match"]:
        print("HI", r["n"], r["hi_canon"], "| CLDR", r["hi_cldr"], "| in forms" if r["hi_cldr_in_forms"] else "| NOT in forms")
for r in res:
    if not r["rom_any_skel_match"]:
        print("ROM", r["n"], NUM[r["n"]]["rom"], "| wiki", r["wiki_rom"])
