# Extra analyses (round-0 reviewer)

Complete open-model runs: 13.

## 1. Words: four headline categories vs all ten word categories

| Model | Words (A1, A4, T2, D1) | All 10 word categories | Digits (A0, T0) |
|---|---|---|---|
| Qwen3-1.7B | 4.3 | 9.9 | 82.7 |
| Qwen3-4B | 10.4 | 17.9 | 83.5 |
| Qwen3-8B | 25.6 | 30.5 | 92.3 |
| Qwen3.5-2B | 3.0 | 10.2 | 92.3 |
| Qwen3.5-4B | 9.2 | 20.2 | 88.3 |
| Qwen3.5-9B | 23.1 | 33.7 | 93.6 |
| Qalb-1.0-8B-Instruct | 11.8 | 18.1 | 78.7 |
| gemma-4-12B-it | 61.6 | 63.2 | 98.3 |
| gemma-4-E2B-it | 30.1 | 33.1 | 93.4 |
| gemma-4-E4B-it | 41.6 | 50.3 | 90.3 |
| Alif-1.0-8B-Instruct | 11.5 | 21.8 | 81.7 |
| Nemotron-4-Mini-Hindi-4B-Instruct | 22.4 | 31.0 | 86.2 |
| Llama-3.1-8B-Instruct | 21.3 | 26.9 | 85.5 |
| mean | 21.2 | 28.2 | 88.2 |

## 2. Answer validity (all 9,750 items)

| Model | valid JSON | right tool | right value, wrong tool | no JSON at all |
|---|---|---|---|---|
| Qwen3-1.7B | 100.0 | 100.0 | 0 | 2 |
| Qwen3-4B | 100.0 | 99.3 | 2 | 2 |
| Qwen3-8B | 100.0 | 99.9 | 10 | 0 |
| Qwen3.5-2B | 99.6 | 98.3 | 0 | 36 |
| Qwen3.5-4B | 100.0 | 100.0 | 0 | 0 |
| Qwen3.5-9B | 100.0 | 100.0 | 0 | 2 |
| Qalb-1.0-8B-Instruct | 99.3 | 93.9 | 0 | 67 |
| gemma-4-12B-it | 100.0 | 100.0 | 0 | 0 |
| gemma-4-E2B-it | 99.4 | 99.3 | 0 | 62 |
| gemma-4-E4B-it | 100.0 | 100.0 | 0 | 0 |
| Alif-1.0-8B-Instruct | 100.0 | 99.3 | 0 | 1 |
| Nemotron-4-Mini-Hindi-4B-Instruct | 100.0 | 99.1 | 0 | 1 |
| Llama-3.1-8B-Instruct | 98.2 | 98.0 | 0 | 174 |

## 3. Time items (T1-T3): answers exactly 12 hours off

| Model | time word items | right | 12 h off | lenient (12 h off counted right) |
|---|---|---|---|---|
| Qwen3-1.7B | 2250 | 11.9 | 21 | 12.8 |
| Qwen3-4B | 2250 | 25.6 | 25 | 26.7 |
| Qwen3-8B | 2250 | 45.9 | 18 | 46.7 |
| Qwen3.5-2B | 2250 | 17.5 | 5 | 17.7 |
| Qwen3.5-4B | 2250 | 31.6 | 20 | 32.4 |
| Qwen3.5-9B | 2250 | 47.6 | 4 | 47.7 |
| Qalb-1.0-8B-Instruct | 2250 | 27.6 | 3 | 27.7 |
| gemma-4-12B-it | 2250 | 74.5 | 0 | 74.5 |
| gemma-4-E2B-it | 2250 | 54.0 | 7 | 54.3 |
| gemma-4-E4B-it | 2250 | 67.1 | 0 | 67.1 |
| Alif-1.0-8B-Instruct | 2250 | 34.1 | 6 | 34.4 |
| Nemotron-4-Mini-Hindi-4B-Instruct | 2250 | 30.7 | 58 | 33.2 |
| Llama-3.1-8B-Instruct | 2250 | 40.0 | 1 | 40.0 |

## 4. Digit controls A0: Indian comma grouping vs plain digits

| Model | grouped (2,50,000) | plain (250000) |
|---|---|---|
| Qwen3-1.7B | 67.9 | 100.0 |
| Qwen3-4B | 61.8 | 100.0 |
| Qwen3-8B | 96.3 | 100.0 |
| Qwen3.5-2B | 86.1 | 100.0 |
| Qwen3.5-4B | 57.2 | 99.5 |
| Qwen3.5-9B | 74.3 | 100.0 |
| Qalb-1.0-8B-Instruct | 35.6 | 96.3 |
| gemma-4-12B-it | 93.3 | 100.0 |
| gemma-4-E2B-it | 74.3 | 100.0 |
| gemma-4-E4B-it | 61.0 | 100.0 |
| Alif-1.0-8B-Instruct | 36.4 | 100.0 |
| Nemotron-4-Mini-Hindi-4B-Instruct | 91.2 | 98.1 |
| Llama-3.1-8B-Instruct | 48.1 | 100.0 |
| mean | 68.0 | 99.5 |

## 5. Roman word items: all main spellings vs at least one variant spelling

Items: 445 canonical, 2055 with a variant.

| Model | Roman, canonical | Roman, variant | Urdu (same categories) | Devanagari (same categories) |
|---|---|---|---|---|
| Qwen3-1.7B | 10.1 | 5.0 | 9.2 | 14.8 |
| Qwen3-4B | 21.8 | 6.0 | 19.2 | 25.7 |
| Qwen3-8B | 32.4 | 11.5 | 33.0 | 43.2 |
| Qwen3.5-2B | 12.6 | 4.7 | 8.0 | 16.4 |
| Qwen3.5-4B | 24.3 | 8.4 | 21.6 | 27.8 |
| Qwen3.5-9B | 36.4 | 18.4 | 35.0 | 44.3 |
| Qalb-1.0-8B-Instruct | 12.8 | 6.0 | 20.2 | 26.9 |
| gemma-4-12B-it | 56.0 | 44.0 | 60.7 | 82.9 |
| gemma-4-E2B-it | 33.0 | 13.8 | 31.6 | 50.6 |
| gemma-4-E4B-it | 39.1 | 29.7 | 49.7 | 69.8 |
| Alif-1.0-8B-Instruct | 18.4 | 8.7 | 24.1 | 31.0 |
| Nemotron-4-Mini-Hindi-4B-Instruct | 31.5 | 20.3 | 14.6 | 56.0 |
| Llama-3.1-8B-Instruct | 30.1 | 11.9 | 26.3 | 39.3 |
| mean | 27.6 | 14.5 | 27.2 | 40.7 |

Same comparison within the same number of quantity words (4 = four or more), mean over models:

| words | canonical items | variant items | canonical acc | variant acc |
|---|---|---|---|---|
| 1 | 271 | 198 | 33.9 | 26.3 |
| 2 | 120 | 928 | 22.1 | 21.1 |
| 3 | 29 | 376 | 8.2 | 3.4 |
| 4 | 25 | 553 | 8.3 | 6.6 |

## 6. Word-item accuracy by sentence template (mean over models)

Templates: 14.

| template | items | accuracy |
|---|---|---|
| cal0 | 279 | 35.2 |
| cal1 | 225 | 29.9 |
| cal2 | 246 | 32.1 |
| rem0 | 729 | 37.7 |
| rem1 | 771 | 38.4 |
| rem2 | 750 | 41.1 |
| send0 | 825 | 21.6 |
| send1 | 759 | 28.0 |
| send2 | 759 | 22.3 |
| send3 | 864 | 22.9 |
| send4 | 918 | 21.0 |
| tix0 | 126 | 13.9 |
| tix1 | 126 | 10.9 |
| tix2 | 123 | 9.0 |

Range within each tool: cal 29.9-35.2; rem 37.7-41.1; send 21.0-28.0; tix 9.0-13.9

## 7. Words (4 categories): Wilson CI vs CI clustered by specification (2,000 bootstrap draws)

| Model | Words | Wilson 95% | cluster bootstrap 95% |
|---|---|---|---|
| Qwen3-1.7B | 4.3 | [3.7, 5.1] | [3.4, 5.3] |
| Qwen3-4B | 10.4 | [9.4, 11.5] | [8.9, 11.9] |
| Qwen3-8B | 25.6 | [24.1, 27.2] | [23.5, 27.8] |
| Qwen3.5-2B | 3.0 | [2.4, 3.6] | [2.3, 3.7] |
| Qwen3.5-4B | 9.2 | [8.2, 10.3] | [7.6, 10.8] |
| Qwen3.5-9B | 23.1 | [21.6, 24.6] | [21.0, 25.2] |
| Qalb-1.0-8B-Instruct | 11.8 | [10.7, 13.0] | [10.4, 13.3] |
| gemma-4-12B-it | 61.6 | [59.8, 63.3] | [59.5, 63.7] |
| gemma-4-E2B-it | 30.1 | [28.5, 31.8] | [28.0, 32.1] |
| gemma-4-E4B-it | 41.6 | [39.9, 43.4] | [39.6, 43.6] |
| Alif-1.0-8B-Instruct | 11.5 | [10.4, 12.7] | [10.0, 13.1] |
| Nemotron-4-Mini-Hindi-4B-Instruct | 22.4 | [20.9, 23.9] | [20.6, 24.0] |
| Llama-3.1-8B-Instruct | 21.3 | [19.9, 22.8] | [19.5, 23.3] |

## 7b. Paired exact McNemar tests on the 3,000 Words items, neighbouring models by score

| lower | higher | only higher right | only lower right | p |
|---|---|---|---|---|
| Qwen3.5-2B | Qwen3-1.7B | 96 | 55 | 0.0011 |
| Qwen3-1.7B | Qwen3.5-4B | 196 | 50 | 1.3e-21 |
| Qwen3.5-4B | Qwen3-4B | 119 | 83 | 0.014 |
| Qwen3-4B | Alif-1.0-8B-Instruct | 170 | 136 | 0.059 |
| Alif-1.0-8B-Instruct | Qalb-1.0-8B-Instruct | 110 | 101 | 0.58 |
| Qalb-1.0-8B-Instruct | Llama-3.1-8B-Instruct | 389 | 105 | 2.3e-39 |
| Llama-3.1-8B-Instruct | Nemotron-4-Mini-Hindi-4B-Instruct | 417 | 384 | 0.26 |
| Nemotron-4-Mini-Hindi-4B-Instruct | Qwen3.5-9B | 407 | 387 | 0.5 |
| Qwen3.5-9B | Qwen3-8B | 325 | 249 | 0.0017 |
| Qwen3-8B | gemma-4-E2B-it | 282 | 146 | 4.7e-11 |
| gemma-4-E2B-it | gemma-4-E4B-it | 432 | 87 | 5.5e-56 |
| gemma-4-E4B-it | gemma-4-12B-it | 658 | 60 | 3.5e-128 |

## 8. D1 (kal/parson) by tense: share of answers per resolved day

| Model | past: right | past: today | past: future | future: right | future: today | future: past |
|---|---|---|---|---|---|---|
| Qwen3-1.7B | 13.1 | 59.7 | 10.7 | 18.1 | 51.5 | 26.1 |
| Qwen3-4B | 6.4 | 44.0 | 49.6 | 44.5 | 34.7 | 0.0 |
| Qwen3-8B | 27.2 | 13.9 | 44.3 | 47.2 | 19.5 | 1.1 |
| Qwen3.5-2B | 0.0 | 88.8 | 8.8 | 18.1 | 77.9 | 0.0 |
| Qwen3.5-4B | 2.4 | 35.7 | 61.6 | 45.3 | 31.5 | 0.3 |
| Qwen3.5-9B | 32.3 | 21.3 | 37.6 | 56.3 | 19.7 | 0.5 |
| Qalb-1.0-8B-Instruct | 0.3 | 53.6 | 44.0 | 35.7 | 36.5 | 0.0 |
| gemma-4-12B-it | 67.5 | 18.9 | 4.3 | 91.2 | 4.3 | 1.3 |
| gemma-4-E2B-it | 32.3 | 30.7 | 30.7 | 48.5 | 29.3 | 11.7 |
| gemma-4-E4B-it | 18.4 | 16.3 | 62.1 | 69.3 | 16.5 | 4.0 |
| Alif-1.0-8B-Instruct | 5.9 | 43.7 | 46.4 | 44.3 | 38.1 | 2.4 |
| Nemotron-4-Mini-Hindi-4B-Instruct | 6.9 | 30.7 | 58.4 | 28.5 | 20.5 | 0.5 |
| Llama-3.1-8B-Instruct | 45.9 | 38.1 | 4.5 | 41.6 | 38.1 | 6.7 |
