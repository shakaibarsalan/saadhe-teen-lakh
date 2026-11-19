# Validation report (18 Nov 2026)

Method: VALIDATION.md. Numbers below are from `validation/agg_items.json` and `agg_lexicon.json`.

## Items (stratified sample, n = 507)
- Judge 1 gpt-5.4 (blind) reproduced the gold on 506/507; judge 2 gemini-3.5-flash-lite on 503/507; both on 502.
- Status: accepted by both judges 502; accepted 2-of-3 with the Gemma-4-31B tie-breaker 3; sent to the native speaker 2.
- Naturalness (both judges, 1-3): mean 2.96; share rated 3: 96.4%; rated 1: 0.
- Real problems found and fixed in the generator: Urdu-script homograph بہتر (72 / "better") before a plural noun (counts 72 -> 73);
  "X sau" restricted to 11-49; "bajne mein ... par" -> without "par". Changed items were re-judged (prompt fingerprints).
- Model misreadings seen while validating (not gold errors): उनसठ (59) read as 69 by gpt-5.4 and gpt-5.5; baasath (62) read as 65;
  ikaanway (91) read as 51; adtalees (48) read as 43.

## Lexicon
- Reference check: see VALIDATION.md section 2 (CLDR/Wikipedia; 17 CLDR variants added).
- Both judges agreed on: 5 bad/confusable Roman variants replaced in place (choda -> chowdah, tarpan -> terpan,
  artis -> arhtees, saw -> sou; Hindi छै -> छे); 19 missing Roman spellings added as parser-only accepted forms
  (`EXTRA_ROMAN`), so generation is unchanged.
- Kept despite a "confusable" flag (realistic Roman usage, asked to the native speaker): chay (6), no (9), saath (60).

## Flagged residue (13 rows)
`validation/CHHOTI_LIST.xlsx`: 2 items, 7 Urdu main spellings, 1 convention, 3 Roman spellings.
Resolved 19 Nov 2026 by explicit rules on the user's instruction, NOT by a native speaker (see VALIDATION.md section 4).
