# How the benchmark was validated (write the paper's section from this, exactly)

Decision (18 Nov 2026, the user via the coordinator): no full human validation. Instead:
reference check + two independent model judges, and native-speaker review **only of the flagged
subset**. The paper must say exactly this and must not claim a full native-speaker validation.

## 1. Gold values (all items)
- Every gold value is computed from an abstract spec (exact fractions), never from text.
- A second, independently written parser re-reads every surface string; tests require both to
  agree on all generated items and on 10,000 random numbers in all three scripts with random
  spelling variants (`tests/test_generator.py`).

## 2. Lexicon (numerals 1-99, quantity words, conventions)
- **Reference check** (`validation/refcheck.py`, files in `validation/refs/`):
  - Hindi and Urdu forms vs Unicode CLDR RBNF `spellout-cardinal` (hi, ur; unicode-org/cldr main,
    fetched 18 Nov 2026).
  - Roman forms vs the romanization grid on Wikipedia "Hindustani numerals" (fetched
    18 Nov 2026), compared on a consonant skeleton (Roman Urdu has no standard spelling).
  - Result: Urdu main form = CLDR for 92/99; Hindi 86/99 (89/99 counting variants); Roman 95/99 have
    a variant matching the Wikipedia skeleton. Every mismatch was a known orthographic alternative
    (e.g. ترپن/تریپن, -नवे/-नबे); the 17 CLDR forms that were missing were added as accepted variants.
- **Model judges:** gpt-5.4 (reasoning medium) and gemini-3.5-flash-lite (thinking high), each
  given every entry's forms and asked which are wrong, confusable, missing, or not the most common
  main form; and whether 7 conventions (clock day-parts, paune = hour−1, saadhe ≥3, sawa lakh,
  "pandrah sau", kal/parson by tense, bajne mein) match normal usage.
- Forms rejected by both judges were removed if they were variants; disputed main forms and
  disputed conventions went to the native speaker.

(gemini-3-flash-preview was planned as judge 2 but its free-tier quota is 20 requests/day; that
aborted partial run is kept in `validation/judge/aborted/` and not used.)

## 3. Items (stratified sample of 507 of 9,750)
- Sample: 39 per category (15 Urdu script, 16 Roman Urdu, 8 Devanagari) × 13 categories, seed 42
  (`validation/sampling.py`).
- Each judge sees the request and today's date, **not the gold**, and returns the tool call it
  would make, a naturalness score (1-3), an ambiguity flag and notes. We compare afterwards.
- Accepted automatically if both judges reproduce the gold and they do not both flag ambiguity.
  If one or both differ, a third model (gemma-4-31b-it, Gemini API free tier) judges blind; accepted
  if ≥2 of 3 reproduce the gold. Everything else goes to the native speaker. (gpt-5.5 was used on 3
  items before the 18 Nov no-paid-spend rule; those judgments are not used in any decision.)
- Every judgment stores a fingerprint of the exact prompt; when generator fixes changed an item,
  its old judgments were ignored and the item was re-judged.
- Naturalness is averaged per template × script; low-scoring templates were rewritten.

## 4. Flagged residue (13 decisions) - NO native-speaker review
- Planned: the user (native speaker) reviews only the flagged rows (`validation/CHHOTI_LIST.xlsx`).
- What actually happened (19 Nov 2026): the user asked Claude to fill the sheet. So these 13
  decisions were made by explicit rules, **not** by a native speaker:
  - 2 disputed items: gold re-derived from the lexicon/CLDR (baasath = 62, adtalees = 48) -> kept.
  - 7 Urdu main spellings: the form with more exact-phrase hits on Urdu Wikipedia (19 Nov) is the
    main form (`validation/urdu_spelling_wiki_hits.json`): 63 تریسٹھ, 75 پچہتر, 91 اکیانوے switched;
    53, 77, 78, 79 kept. Both forms stay accepted by the parser.
  - 1 convention (derh/dhai for 1:30/2:30): kept as a design choice.
  - 3 Roman spellings (chay 6, no 9, saath 60): kept as attested usage; homographs noted.
- Effect on v1: 32 Urdu-script items changed surface spelling only (gold unchanged); 1 of them is in
  the 507 sample and was re-checked by the two free judges (Flash-Lite agrees; Gemma-4-31B does not).
- The paper must say: no native-speaker review; flagged decisions resolved by these rules.

## Numbers (filled in when done)
See `validation/REPORT.md`.
