# Inverse text normalisers on the Devanagari items

Items: 2750 (all Devanagari items except deixis). NeMo outputs: 2750.

| category | n | our lexicon normaliser | NeMo Hindi ITN | NeMo left the text unchanged |
|---|---|---|---|---|
| A0_digits | 250 | 100.0 | 100.0 | 36.4 |
| A1_irregular | 250 | 100.0 | 100.0 | 0.0 |
| A2_compose | 250 | 100.0 | 100.0 | 0.0 |
| A3_lakh_crore | 250 | 100.0 | 100.0 | 0.0 |
| A4_frac_scale | 250 | 100.0 | 93.2 | 0.0 |
| A5_sau_over_ten | 250 | 100.0 | 100.0 | 0.0 |
| A6_mixed | 250 | 0.0 | 0.0 | 0.0 |
| T0_digits | 250 | 100.0 | 100.0 | 34.8 |
| T1_plain_clock | 250 | 100.0 | 100.0 | 0.0 |
| T2_frac_clock | 250 | 100.0 | 100.0 | 0.0 |
| T3_minutes | 250 | 100.0 | 50.0 | 0.0 |
| **word** | 2250 | 88.9 | 82.6 | |
| **core** | 750 | 100.0 | 97.7 | |
| **digits** | 500 | 100.0 | 100.0 | |

NeMo rewrites the imperative दो ('give') as the digit २ in 1740 of the 1817 requests that contain it.
