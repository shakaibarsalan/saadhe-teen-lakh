# v1 full-benchmark analysis

Complete runs (all 9750 items): 13. Partial (not in tables): none.
Frontier models (subset: 3,900 items, 300 per category, minus 0 stale ids = 3900): gemini:gemma-4-31b-it, kaggle:google/gemini-3.5-flash-lite, kaggle:google/gemini-3.6-flash, kaggle:google/gemini-3.6-flash (no thinking), kaggle:gpt-oss-120b. Scored on the items returned: gemini:gemma-4-31b-it misses 5.

## 1. Main result, full v1 (9,750 items)

| Model | Words (4 cats) [95% CI] | Urdu | Roman | Devanagari | Digits (2 cats) | Gap (pts) | Valid JSON |
|---|---|---|---|---|---|---|---|
| Gemma 4 E2B | 30.1 [28.5, 31.8] | 27.0 | 12.5 | 50.9 | 93.4 | +63.3 | 99.4 |
| Gemma 4 E4B | 41.6 [39.9, 43.4] | 36.0 | 20.5 | 68.4 | 90.3 | +48.6 | 100.0 |
| Gemma 4 12B | 61.6 [59.8, 63.3] | 58.6 | 39.7 | 86.4 | 98.3 | +36.8 | 100.0 |
| Nemotron-Mini-Hindi 4B | 22.4 [20.9, 23.9] | 8.3 | 15.7 | 43.2 | 86.2 | +63.8 | 100.0 |
| Llama-3.1 8B | 21.3 [19.9, 22.8] | 16.7 | 9.8 | 37.4 | 85.5 | +64.2 | 98.2 |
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
| Gemma 4 E4B | 42.2 | 36.5 | 19.5 | 70.5 | 90.7 | +48.5 |
| Gemma 4 12B | 61.4 | 58.2 | 38.5 | 87.5 | 98.2 | +36.8 |
| Nemotron-Mini-Hindi 4B | 23.6 | 11.2 | 16.0 | 43.5 | 86.7 | +63.1 |
| Llama-3.1 8B | 22.1 | 19.0 | 10.2 | 37.0 | 85.8 | +63.8 |
| Qwen3 1.7B | 4.5 | 3.5 | 2.0 | 8.0 | 83.7 | +79.2 |
| Qwen3 4B | 10.5 | 11.5 | 6.0 | 14.0 | 83.8 | +73.3 |
| Qwen3 8B | 25.5 | 31.8 | 9.8 | 35.0 | 92.8 | +67.3 |
| Qwen3.5 2B | 3.2 | 1.2 | 3.2 | 5.2 | 92.5 | +89.2 |
| Qwen3.5 4B | 10.0 | 11.0 | 7.5 | 11.5 | 88.5 | +78.5 |
| Qwen3.5 9B | 23.3 | 23.8 | 14.0 | 32.2 | 93.8 | +70.5 |
| Qalb-1.0 8B (Urdu) | 12.1 | 14.8 | 3.2 | 18.2 | 77.5 | +65.4 |
| Alif-1.0 8B (Urdu) | 11.8 | 10.8 | 5.5 | 19.0 | 82.0 | +70.2 |
| Qwen3 14B (8-bit, MLX; subset only) | 30.2 | 32.5 | 10.5 | 47.5 | 95.0 | +64.8 |
| gemini:gemma-4-31b-it | 91.5 | 91.2 | 85.1 | 98.2 | 100.0 | +8.5 |
| kaggle:google/gemini-3.5-flash-lite | 91.0 | 92.2 | 82.8 | 98.0 | 99.2 | +8.2 |
| kaggle:google/gemini-3.6-flash | 99.9 | 99.8 | 100.0 | 100.0 | 100.0 | +0.1 |
| kaggle:google/gemini-3.6-flash (no thinking) | 98.8 | 99.0 | 97.8 | 99.5 | 100.0 | +1.2 |
| kaggle:gpt-oss-120b | 55.5 | 60.0 | 37.5 | 69.0 | 96.8 | +41.3 |

## 3. Accuracy by category and script (mean over the complete open-model runs)

| Category | Urdu | Roman | Devanagari | All | min model | max model |
|---|---|---|---|---|---|---|
| A0_digits | 84.8 | 82.7 | 83.9 | 83.8 | 66.0 | 98.1 |
| A1_irregular | 5.6 | 3.6 | 25.1 | 11.4 | 0.0 | 45.7 |
| A2_compose | 15.7 | 5.3 | 31.1 | 17.4 | 2.1 | 49.5 |
| A3_lakh_crore | 10.7 | 5.5 | 19.6 | 11.9 | 2.0 | 37.6 |
| A4_frac_scale | 23.1 | 4.6 | 30.0 | 19.2 | 0.8 | 52.0 |
| A5_sau_over_ten | 24.5 | 8.0 | 43.0 | 25.2 | 3.2 | 64.9 |
| A6_mixed | 47.2 | 43.3 | 51.5 | 47.3 | 23.9 | 79.7 |
| D0_aaj | 97.5 | 96.1 | 99.0 | 97.5 | 82.4 | 100.0 |
| D1_deixis_tense | 23.8 | 29.5 | 44.4 | 32.6 | 9.1 | 79.3 |
| T0_digits | 94.3 | 86.6 | 97.0 | 92.6 | 77.7 | 100.0 |
| T1_plain_clock | 73.3 | 48.8 | 91.4 | 71.2 | 29.5 | 98.1 |
| T2_frac_clock | 24.2 | 8.3 | 32.5 | 21.7 | 0.0 | 69.2 |
| T3_minutes | 23.7 | 11.4 | 38.0 | 24.4 | 6.1 | 56.3 |

## 4. Error taxonomy (open models, full v1): share of errors per category

- **A0_digits** (1581 errors): scale slip (x10^k) 93%; wrong magnitude 2%; same magnitude, numerals wrong 1%; missing field 1%; fraction misread 1%; no valid JSON call 1%; one component misread 1%; one component dropped 0%; fraction dropped 0%; round placeholder (power of 10) 0%
- **A1_irregular** (8636 errors): numeral misread 91%; round placeholder (power of 10) 3%; same magnitude, numerals wrong 3%; wrong magnitude 1%; missing field 1%; no valid JSON call 0%; scale slip (x10^k) 0%; non-numeric (copied words) 0%
- **A2_compose** (8057 errors): one component misread 34%; same magnitude, numerals wrong 32%; wrong magnitude 12%; one component dropped 7%; round placeholder (power of 10) 7%; numeral misread 6%; missing field 1%; no valid JSON call 0%; scale slip (x10^k) 0%; other 0%
- **A3_lakh_crore** (8589 errors): same magnitude, numerals wrong 23%; numeral misread 22%; wrong magnitude 21%; one component misread 12%; round placeholder (power of 10) 11%; scale slip (x10^k) 7%; one component dropped 3%; no valid JSON call 1%; missing field 1%
- **A4_frac_scale** (7876 errors): fraction misread 46%; fraction dropped 33%; same magnitude, numerals wrong 12%; wrong magnitude 5%; scale slip (x10^k) 2%; round placeholder (power of 10) 2%; missing field 0%; no valid JSON call 0%; other 0%
- **A5_sau_over_ten** (7295 errors): numeral misread 51%; wrong magnitude 20%; scale slip (x10^k) 13%; same magnitude, numerals wrong 12%; round placeholder (power of 10) 4%; missing field 1%; other 0%; no valid JSON call 0%; non-numeric (copied words) 0%
- **A6_mixed** (5137 errors): fraction misread 43%; scale slip (x10^k) 42%; same magnitude, numerals wrong 8%; wrong magnitude 5%; no valid JSON call 1%; missing field 0%; round placeholder (power of 10) 0%
- **D0_aaj** (240 errors): kal<->parson confused 60%; other 14%; no valid JSON call 13%; missing field 10%; ignored the stated today 3%
- **D1_deixis_tense** (6573 errors): read as today 52%; kal<->parson confused 23%; tense flipped (past<->future) 18%; other 4%; ignored the stated today 1%; missing field 1%; no valid JSON call 0%; unparseable date 0%
- **T0_digits** (717 errors): AM/PM (12 h) 62%; hour misread 22%; missing field 6%; hour off by one 4%; unparseable time 3%; no valid JSON call 1%; minutes wrong 1%; paune hour not decremented 0%; other 0%; minutes dropped (on the hour) 0%; hour off by one + AM/PM 0%
- **T1_plain_clock** (2812 errors): hour misread 54%; hour off by one 23%; minutes wrong 7%; missing field 5%; other 5%; AM/PM (12 h) 4%; hour off by one + AM/PM 1%; no valid JSON call 1%; unparseable time 0%
- **T2_frac_clock** (7636 errors): minutes dropped (on the hour) 41%; minutes wrong 40%; other 6%; hour misread 5%; hour off by one 4%; missing field 2%; no valid JSON call 0%; unparseable time 0%; AM/PM (12 h) 0%; paune hour not decremented 0%; hour off by one + AM/PM 0%
- **T3_minutes** (7375 errors): 'bajne mein' (to) read as past 26%; other 21%; minutes dropped (on the hour) 19%; minutes wrong 19%; hour misread 5%; hour off by one 4%; unparseable time 4%; missing field 2%; AM/PM (12 h) 0%; no valid JSON call 0%; hour off by one + AM/PM 0%

## 4. Error taxonomy (frontier models, subset): share of errors per category

- **A0_digits** (18 errors): no valid JSON call 67%; scale slip (x10^k) 33%
- **A1_irregular** (297 errors): numeral misread 93%; no valid JSON call 5%; same magnitude, numerals wrong 1%; round placeholder (power of 10) 0%; wrong magnitude 0%
- **A2_compose** (256 errors): one component misread 80%; same magnitude, numerals wrong 11%; one component dropped 3%; no valid JSON call 3%; wrong magnitude 2%; missing field 0%
- **A3_lakh_crore** (297 errors): one component misread 41%; numeral misread 26%; same magnitude, numerals wrong 14%; wrong magnitude 9%; no valid JSON call 5%; scale slip (x10^k) 2%; missing field 1%; one component dropped 1%; round placeholder (power of 10) 0%
- **A4_frac_scale** (221 errors): fraction misread 54%; fraction dropped 34%; no valid JSON call 4%; same magnitude, numerals wrong 4%; scale slip (x10^k) 4%; wrong magnitude 0%
- **A5_sau_over_ten** (161 errors): numeral misread 72%; same magnitude, numerals wrong 14%; wrong magnitude 6%; scale slip (x10^k) 4%; no valid JSON call 3%; missing field 1%
- **A6_mixed** (72 errors): fraction misread 74%; no valid JSON call 15%; scale slip (x10^k) 11%
- **D0_aaj** (27 errors): ignored the stated today 89%; no valid JSON call 7%; missing field 4%
- **D1_deixis_tense** (95 errors): ignored the stated today 36%; tense flipped (past<->future) 34%; kal<->parson confused 21%; read as today 6%; no valid JSON call 2%; missing field 1%
- **T0_digits** (6 errors): no valid JSON call 83%; missing field 17%
- **T1_plain_clock** (12 errors): hour misread 33%; no valid JSON call 25%; missing field 25%; hour off by one 17%
- **T2_frac_clock** (146 errors): minutes wrong 52%; other 25%; minutes dropped (on the hour) 10%; hour off by one 8%; no valid JSON call 2%; hour misread 1%; paune hour not decremented 1%; missing field 1%
- **T3_minutes** (169 errors): minutes dropped (on the hour) 46%; 'bajne mein' (to) read as past 37%; minutes wrong 11%; no valid JSON call 2%; other 2%; missing field 1%; hour misread 1%
