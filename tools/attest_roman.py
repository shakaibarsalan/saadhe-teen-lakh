"""Are our Roman Urdu spellings attested? (round-0 reviewer, W1: "attested" variants had no named source.)

Checks every Roman form in the lexicon (numerals 1-99 and the other words: scales, multipliers, clock and day words)
against Aksharantar's Urdu transliteration pairs (Madhani et al., 2023; ai4bharat/Aksharantar on the Hugging Face Hub,
urd.zip; CC BY; it includes the Dakshina Urdu lexicon). A Roman form counts as attested if Aksharantar pairs it with
one of our Urdu-script forms of the same entry (Urdu normalised the same way on both sides).

usage: PYTHONPATH=src python3 tools/attest_roman.py <path to unzipped urd/ folder>  ->  results/v1/attest_roman.md/.json
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, "src")
from stl.lexicon import NUM, WORD, fix_urdu  # noqa: E402

src = Path(sys.argv[1])
pairs = defaultdict(set)   # normalised Urdu word -> Roman forms
for f in ("urd_train.json", "urd_valid.json", "urd_test.json"):
    for l in open(src / f, encoding="utf-8"):
        r = json.loads(l)
        pairs[fix_urdu(r["native word"].strip())].add(r["english word"].strip().lower())

rows = []
for table, kind in ((NUM, "numeral"), (WORD, "word")):
    for key, by in table.items():
        urs = [fix_urdu(u) for u in by["ur"]]
        seen = set().union(*(pairs.get(u, set()) for u in urs))
        forms = [f.lower() for f in by["rom"]]
        rows.append({"key": key, "kind": kind, "in_aksharantar": bool(seen), "main": forms[0],
                     "main_attested": forms[0] in seen, "forms": len(forms), "attested": sum(f in seen for f in forms),
                     "unattested_forms": [f for f in forms if f not in seen]})
covered = [r for r in rows if r["in_aksharantar"]]
res = {"entries": len(rows), "entries_in_aksharantar": len(covered),
       "main_attested": sum(r["main_attested"] for r in covered),
       "forms_in_covered": sum(r["forms"] for r in covered), "forms_attested": sum(r["attested"] for r in covered),
       "entries_with_any_attested": sum(r["attested"] > 0 for r in covered),
       "numerals_in_aksharantar": sum(r["kind"] == "numeral" for r in covered), "rows": rows}
md = ["# Roman spellings vs Aksharantar (Urdu)", "",
      f"- Lexicon entries: {res['entries']}; found in Aksharantar (any of our Urdu forms): {res['entries_in_aksharantar']} ({res['numerals_in_aksharantar']} numerals).",
      f"- Of those, main Roman form attested: {res['main_attested']}; at least one Roman form attested: {res['entries_with_any_attested']}.",
      f"- Roman forms of the covered entries: {res['forms_in_covered']}; attested: {res['forms_attested']}.", "",
      "Unattested forms of covered entries:", ""]
md += [f"- {r['key']}: {', '.join(r['unattested_forms'])}" for r in covered if r["unattested_forms"]]
Path("results/v1/attest_roman.md").write_text("\n".join(md) + "\n", encoding="utf-8")
Path("results/v1/attest_roman.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("\n".join(md[:5]))
