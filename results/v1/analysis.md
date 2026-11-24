# v1 full-benchmark analysis

Complete runs (all 9750 items): 9. Partial (not in tables): google/gemma-4-E4B-it 4541.
Frontier models (subset: 3,900 items, 300 per category, minus 0 stale ids = 3900): gemini:gemma-4-31b-it, kaggle:google/gemini-3.5-flash-lite, kaggle:google/gemini-3.6-flash, kaggle:gpt-oss-120b. Scored on the items returned: gemini:gemma-4-31b-it misses 5.

## 1. Main result, full v1 (9,750 items)

| Model | Words (4 cats) [95% CI] | Urdu | Roman | Devanagari | Digits (2 cats) | Gap (pts) | Valid JSON |
|---|---|---|---|---|---|---|---|
| Gemma 4 E2B | 30.1 [28.5, 31.8] | 27.0 | 12.5 | 50.9 | 93.4 | +63.3 | 99.4 |
| Qwen3 1.7B | 4.3 [3.7, 5.1] | 3.2 | 2.1 | 7.7 | 82.7 | +78.3 | 100.0 |
| Qwen3 4B | 10.4 [9.4, 11.5] | 11.2 | 6.3 | 13.7 | 83.5 | +73.1 | 100.0 |
| Qwen3 8B | 25.6 [24.1, 27.2] | 31.0 | 10.4 | 35.4 | 92.3 | +66.7 | 100.0 |
| Qwen3.5 2B | 3.0 [2.4, 3.6] | 1.2 | 2.8 | 4.9 | 92.3 | +89.4 | 99.6 |
| Qwen3.5 4B | 9.2 [8.2, 10.3] | 9.0 | 7.1 | 11.5 | 88.3 | +79.1 | 100.0 |
| Qwen3.5 9B | 23.1 [21.6, 24.6] | 23.0 | 14.9 | 31.3 | 93.6 | +70.5 | 100.0 |
| Qalb-1.0 8B (Urdu) | 11.8 [10.7, 13.0] | 13.5 | 2.8 | 19.2 | 78.7 | +66.8 | 99.3 |
| Alif-1.0 8B (Urdu) | 11.5 [10.4, 12.7] | 10.7 | 4.9 | 19.0 | 81.7 | +70.1 | 100.0 |

## 2. Frontier subset (3900 items), all models

| Model | Words | Urdu | Roman | Devanagari | Digits | Gap |
|---|---|---|---|---|---|---|
| Gemma 4 E2B | 30.3 | 27.8 | 13.0 | 50.2 | 93.7 | +63.3 |
| Qwen3 1.7B | 4.5 | 3.5 | 2.0 | 8.0 | 83.7 | +79.2 |
| Qwen3 4B | 10.5 | 11.5 | 6.0 | 14.0 | 83.8 | +73.3 |
| Qwen3 8B | 25.5 | 31.8 | 9.8 | 35.0 | 92.8 | +67.3 |
| Qwen3.5 2B | 3.2 | 1.2 | 3.2 | 5.2 | 92.5 | +89.2 |
| Qwen3.5 4B | 10.0 | 11.0 | 7.5 | 11.5 | 88.5 | +78.5 |
| Qwen3.5 9B | 23.3 | 23.8 | 14.0 | 32.2 | 93.8 | +70.5 |
| Qalb-1.0 8B (Urdu) | 12.1 | 14.8 | 3.2 | 18.2 | 77.5 | +65.4 |
| Alif-1.0 8B (Urdu) | 11.8 | 10.8 | 5.5 | 19.0 | 82.0 | +70.2 |
| gemini:gemma-4-31b-it | 91.5 | 91.2 | 85.1 | 98.2 | 100.0 | +8.5 |
| kaggle:google/gemini-3.5-flash-lite | 91.0 | 92.2 | 82.8 | 98.0 | 99.2 | +8.2 |
| kaggle:google/gemini-3.6-flash | 99.9 | 99.8 | 100.0 | 100.0 | 100.0 | +0.1 |
| kaggle:gpt-oss-120b | 55.5 | 60.0 | 37.5 | 69.0 | 96.8 | +41.3 |

## 3. Accuracy by category and script (mean over the complete open-model runs)

| Category | Urdu | Roman | Devanagari | All | min model | max model |
|---|---|---|---|---|---|---|
| A0_digits | 84.1 | 80.8 | 82.8 | 82.6 | 66.0 | 98.1 |
| A1_irregular | 2.0 | 0.3 | 11.1 | 4.4 | 0.0 | 10.4 |
| A2_compose | 11.8 | 1.5 | 20.2 | 11.2 | 2.1 | 20.4 |
| A3_lakh_crore | 6.9 | 3.0 | 11.0 | 7.0 | 2.0 | 12.4 |
| A4_frac_scale | 17.9 | 1.7 | 18.6 | 12.7 | 0.8 | 26.9 |
| A5_sau_over_ten | 18.0 | 2.0 | 29.1 | 16.4 | 3.2 | 30.0 |
| A6_mixed | 41.3 | 36.0 | 44.0 | 40.4 | 23.9 | 64.3 |
| D0_aaj | 99.6 | 97.9 | 99.9 | 99.1 | 96.5 | 100.0 |
| D1_deixis_tense | 18.7 | 23.6 | 37.4 | 26.5 | 9.1 | 44.3 |
| T0_digits | 95.8 | 83.5 | 97.3 | 92.2 | 81.3 | 100.0 |
| T1_plain_clock | 70.7 | 39.2 | 88.4 | 66.1 | 29.5 | 88.4 |
| T2_frac_clock | 19.2 | 2.7 | 19.0 | 13.6 | 0.0 | 44.8 |
| T3_minutes | 18.1 | 5.2 | 33.1 | 18.8 | 6.1 | 32.9 |

## 4. Error taxonomy (open models, full v1): share of errors per category

- **A0_digits** (1176 errors): scale slip (x10^k) 93%; other 4%; missing field 1%; no valid JSON call 1%; one component misread 1%; one component dropped 0%; fraction misread 0%
- **A1_irregular** (6450 errors): numeral misread 91%; other 8%; missing field 1%; no valid JSON call 0%; scale slip (x10^k) 0%
- **A2_compose** (5996 errors): other 54%; one component misread 31%; one component dropped 7%; numeral misread 7%; missing field 1%; no valid JSON call 0%; scale slip (x10^k) 0%
- **A3_lakh_crore** (6280 errors): other 57%; numeral misread 22%; one component misread 9%; scale slip (x10^k) 7%; one component dropped 4%; missing field 1%; no valid JSON call 1%
- **A4_frac_scale** (5891 errors): fraction misread 49%; fraction dropped 33%; other 16%; scale slip (x10^k) 2%; missing field 0%; no valid JSON call 0%
- **A5_sau_over_ten** (5646 errors): numeral misread 51%; other 37%; scale slip (x10^k) 12%; missing field 1%; no valid JSON call 0%
- **A6_mixed** (4021 errors): scale slip (x10^k) 46%; fraction misread 40%; other 12%; no valid JSON call 1%; missing field 0%
- **D0_aaj** (58 errors): kal<->parson confused 48%; missing field 33%; no valid JSON call 19%
- **D1_deixis_tense** (4958 errors): read as today 55%; kal<->parson confused 24%; tense flipped (past<->future) 17%; other 2%; missing field 1%; ignored the stated today 0%; no valid JSON call 0%
- **T0_digits** (527 errors): AM/PM (12 h) 68%; hour misread 16%; missing field 9%; hour off by one 6%; minutes wrong 2%; paune hour not decremented 0%; hour off by one + AM/PM 0%
- **T1_plain_clock** (2289 errors): hour misread 54%; hour off by one 22%; minutes wrong 7%; missing field 6%; other 6%; AM/PM (12 h) 3%; hour off by one + AM/PM 1%; no valid JSON call 0%; unparseable time 0%
- **T2_frac_clock** (5829 errors): minutes dropped (on the hour) 44%; minutes wrong 37%; other 6%; hour misread 5%; hour off by one 4%; missing field 3%; unparseable time 0%; AM/PM (12 h) 0%; no valid JSON call 0%
- **T3_minutes** (5482 errors): minutes dropped (on the hour) 22%; other 21%; 'bajne mein' (to) read as past 21%; minutes wrong 20%; hour misread 5%; unparseable time 4%; hour off by one 3%; missing field 3%; AM/PM (12 h) 0%; no valid JSON call 0%; hour off by one + AM/PM 0%

## 4. Error taxonomy (frontier models, subset): share of errors per category

- **A0_digits** (18 errors): no valid JSON call 67%; scale slip (x10^k) 33%
- **A1_irregular** (289 errors): numeral misread 93%; no valid JSON call 6%; other 2%
- **A2_compose** (254 errors): one component misread 80%; other 14%; one component dropped 3%; no valid JSON call 3%; missing field 0%
- **A3_lakh_crore** (293 errors): one component misread 41%; numeral misread 26%; other 24%; no valid JSON call 5%; scale slip (x10^k) 2%; missing field 1%; one component dropped 1%
- **A4_frac_scale** (214 errors): fraction misread 53%; fraction dropped 35%; other 4%; no valid JSON call 4%; scale slip (x10^k) 4%
- **A5_sau_over_ten** (158 errors): numeral misread 72%; other 20%; scale slip (x10^k) 4%; no valid JSON call 3%; missing field 1%
- **A6_mixed** (70 errors): fraction misread 73%; no valid JSON call 16%; scale slip (x10^k) 11%
- **D0_aaj** (27 errors): ignored the stated today 89%; no valid JSON call 7%; missing field 4%
- **D1_deixis_tense** (95 errors): ignored the stated today 36%; tense flipped (past<->future) 34%; kal<->parson confused 21%; read as today 6%; no valid JSON call 2%; missing field 1%
- **T0_digits** (6 errors): no valid JSON call 83%; missing field 17%
- **T1_plain_clock** (12 errors): hour misread 33%; no valid JSON call 25%; missing field 25%; hour off by one 17%
- **T2_frac_clock** (146 errors): minutes wrong 52%; other 25%; minutes dropped (on the hour) 10%; hour off by one 8%; no valid JSON call 2%; hour misread 1%; paune hour not decremented 1%; missing field 1%
- **T3_minutes** (169 errors): minutes dropped (on the hour) 46%; 'bajne mein' (to) read as past 37%; minutes wrong 11%; no valid JSON call 2%; other 2%; missing field 1%; hour misread 1%
