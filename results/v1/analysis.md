# v1 full-benchmark analysis

Complete runs (all 9750 items): 7. Partial (not in tables): Qwen/Qwen3-8B 5040.
Frontier models (subset: 3,900 items, 300 per category, minus 13 stale ids = 3887): kaggle:google/gemini-3.5-flash-lite, kaggle:gpt-oss-120b.

## 1. Main result, full v1 (9,750 items)

| Model | Words (4 cats) [95% CI] | Urdu | Roman | Devanagari | Digits (2 cats) | Gap (pts) | Valid JSON |
|---|---|---|---|---|---|---|---|
| Qwen3 1.7B | 4.3 [3.7, 5.1] | 3.2 | 2.1 | 7.7 | 82.7 | +78.3 | 100.0 |
| Qwen3 4B | 10.4 [9.4, 11.5] | 11.2 | 6.3 | 13.7 | 83.5 | +73.1 | 100.0 |
| Qwen3.5 2B | 3.0 [2.4, 3.6] | 1.2 | 2.8 | 4.9 | 92.3 | +89.4 | 99.6 |
| Qwen3.5 4B | 9.2 [8.2, 10.3] | 9.0 | 7.1 | 11.5 | 88.3 | +79.1 | 100.0 |
| Qwen3.5 9B | 23.1 [21.6, 24.6] | 23.0 | 14.9 | 31.3 | 93.6 | +70.5 | 100.0 |
| Qalb-1.0 8B (Urdu) | 11.8 [10.7, 13.0] | 13.5 | 2.8 | 19.2 | 78.7 | +66.8 | 99.3 |
| Alif-1.0 8B (Urdu) | 11.5 [10.4, 12.7] | 10.7 | 4.9 | 19.0 | 81.7 | +70.1 | 100.0 |

## 2. Frontier subset (3887 items), all models

| Model | Words | Urdu | Roman | Devanagari | Digits | Gap |
|---|---|---|---|---|---|---|
| Qwen3 1.7B | 4.5 | 3.5 | 2.0 | 8.0 | 83.7 | +79.1 |
| Qwen3 4B | 10.5 | 11.6 | 6.0 | 14.0 | 83.8 | +73.3 |
| Qwen3.5 2B | 3.3 | 1.3 | 3.2 | 5.2 | 92.5 | +89.2 |
| Qwen3.5 4B | 10.0 | 11.1 | 7.5 | 11.5 | 88.5 | +78.5 |
| Qwen3.5 9B | 23.4 | 24.1 | 14.0 | 32.2 | 93.8 | +70.4 |
| Qalb-1.0 8B (Urdu) | 12.1 | 14.9 | 3.2 | 18.2 | 77.5 | +65.4 |
| Alif-1.0 8B (Urdu) | 11.8 | 10.9 | 5.5 | 19.0 | 82.0 | +70.2 |
| kaggle:google/gemini-3.5-flash-lite | 91.0 | 92.2 | 82.8 | 98.0 | 99.2 | +8.2 |
| kaggle:gpt-oss-120b | 55.5 | 60.0 | 37.5 | 69.0 | 96.8 | +41.4 |

## 3. Accuracy by category and script (mean over the complete open-model runs)

| Category | Urdu | Roman | Devanagari | All | min model | max model |
|---|---|---|---|---|---|---|
| A0_digits | 81.7 | 77.7 | 79.7 | 79.7 | 66.0 | 93.1 |
| A1_irregular | 2.2 | 0.1 | 9.6 | 4.0 | 0.0 | 10.4 |
| A2_compose | 10.8 | 1.0 | 16.5 | 9.4 | 2.1 | 19.6 |
| A3_lakh_crore | 6.6 | 3.0 | 9.2 | 6.3 | 2.0 | 12.4 |
| A4_frac_scale | 13.9 | 1.6 | 13.0 | 9.5 | 0.8 | 20.1 |
| A5_sau_over_ten | 17.6 | 1.3 | 25.2 | 14.7 | 3.2 | 30.0 |
| A6_mixed | 38.2 | 33.6 | 40.7 | 37.5 | 23.9 | 61.1 |
| D0_aaj | 99.5 | 97.3 | 99.9 | 98.9 | 96.5 | 100.0 |
| D1_deixis_tense | 16.8 | 19.3 | 33.0 | 23.0 | 9.1 | 44.3 |
| T0_digits | 94.6 | 84.7 | 96.6 | 92.0 | 81.3 | 100.0 |
| T1_plain_clock | 65.8 | 35.2 | 85.5 | 62.2 | 29.5 | 88.4 |
| T2_frac_clock | 8.1 | 2.3 | 5.7 | 5.4 | 0.0 | 21.3 |
| T3_minutes | 16.3 | 4.2 | 28.5 | 16.3 | 6.1 | 32.9 |

## 4. Error taxonomy (open models, full v1): share of errors per category

- **A0_digits** (1066 errors): scale slip (x10^k) 93%; other 4%; missing field 1%; no valid JSON call 1%; one component misread 1%; fraction misread 0%; one component dropped 0%
- **A1_irregular** (5041 errors): numeral misread 90%; other 9%; missing field 1%; no valid JSON call 0%; scale slip (x10^k) 0%
- **A2_compose** (4755 errors): other 56%; one component misread 28%; numeral misread 8%; one component dropped 7%; missing field 1%; no valid JSON call 0%; scale slip (x10^k) 0%
- **A3_lakh_crore** (4921 errors): other 58%; numeral misread 21%; one component misread 9%; scale slip (x10^k) 6%; one component dropped 4%; missing field 1%; no valid JSON call 0%
- **A4_frac_scale** (4751 errors): fraction misread 48%; fraction dropped 33%; other 17%; scale slip (x10^k) 1%; missing field 1%
- **A5_sau_over_ten** (4478 errors): numeral misread 49%; other 39%; scale slip (x10^k) 12%; missing field 1%; no valid JSON call 0%
- **A6_mixed** (3281 errors): scale slip (x10^k) 46%; fraction misread 39%; other 14%; missing field 0%; no valid JSON call 0%
- **D0_aaj** (58 errors): kal<->parson confused 48%; missing field 33%; no valid JSON call 19%
- **D1_deixis_tense** (4040 errors): read as today 59%; kal<->parson confused 20%; tense flipped (past<->future) 17%; other 2%; missing field 1%; ignored the stated today 0%; no valid JSON call 0%
- **T0_digits** (422 errors): AM/PM (12 h) 64%; hour misread 16%; missing field 11%; hour off by one 7%; minutes wrong 2%; paune hour not decremented 0%; hour off by one + AM/PM 0%
- **T1_plain_clock** (1987 errors): hour misread 55%; hour off by one 22%; missing field 7%; minutes wrong 6%; other 5%; AM/PM (12 h) 3%; hour off by one + AM/PM 1%; no valid JSON call 0%; unparseable time 0%
- **T2_frac_clock** (4968 errors): minutes dropped (on the hour) 45%; minutes wrong 38%; hour misread 5%; other 5%; hour off by one 4%; missing field 3%; unparseable time 1%; no valid JSON call 0%; AM/PM (12 h) 0%
- **T3_minutes** (4392 errors): minutes dropped (on the hour) 25%; other 22%; minutes wrong 19%; 'bajne mein' (to) read as past 17%; unparseable time 5%; hour misread 5%; missing field 4%; hour off by one 3%; AM/PM (12 h) 0%; no valid JSON call 0%; hour off by one + AM/PM 0%

## 4. Error taxonomy (frontier models, subset): share of errors per category

- **A0_digits** (18 errors): no valid JSON call 67%; scale slip (x10^k) 33%
- **A1_irregular** (219 errors): numeral misread 90%; no valid JSON call 7%; other 2%
- **A2_compose** (192 errors): one component misread 76%; other 16%; one component dropped 4%; no valid JSON call 4%; missing field 1%
- **A3_lakh_crore** (234 errors): one component misread 37%; other 30%; numeral misread 22%; no valid JSON call 6%; scale slip (x10^k) 2%; missing field 1%; one component dropped 1%
- **A4_frac_scale** (198 errors): fraction misread 52%; fraction dropped 35%; other 5%; no valid JSON call 5%; scale slip (x10^k) 4%
- **A5_sau_over_ten** (135 errors): numeral misread 67%; other 24%; scale slip (x10^k) 4%; no valid JSON call 4%; missing field 1%
- **A6_mixed** (65 errors): fraction misread 71%; no valid JSON call 17%; scale slip (x10^k) 12%
- **D0_aaj** (27 errors): ignored the stated today 89%; no valid JSON call 7%; missing field 4%
- **D1_deixis_tense** (95 errors): ignored the stated today 36%; tense flipped (past<->future) 34%; kal<->parson confused 21%; read as today 6%; no valid JSON call 2%; missing field 1%
- **T0_digits** (6 errors): no valid JSON call 83%; missing field 17%
- **T1_plain_clock** (12 errors): hour misread 33%; no valid JSON call 25%; missing field 25%; hour off by one 17%
- **T2_frac_clock** (128 errors): minutes wrong 54%; other 26%; minutes dropped (on the hour) 9%; hour off by one 5%; no valid JSON call 2%; hour misread 2%; paune hour not decremented 1%; missing field 1%
- **T3_minutes** (135 errors): minutes dropped (on the hour) 58%; 'bajne mein' (to) read as past 24%; minutes wrong 12%; no valid JSON call 2%; other 2%; missing field 1%; hour misread 1%
