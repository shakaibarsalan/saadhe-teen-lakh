# Paired differences (bootstrap over specifications, 2,000 draws)

| comparison | A | B | B - A | 95% CI | n |
|---|---|---|---|---|---|
| Gemma 4 E2B: +table vs plain (4 core) | 30.2 | 53.4 | +23.2 | [+20.2, +26.2] | 1200 |
| Gemma 4 E2B: +table vs plain (A1) | 8.7 | 28.3 | +19.7 | [+14.7, +24.3] | 300 |
| Gemma 4 E2B: +table vs plain (A4) | 26.3 | 31.7 | +5.3 | [+1.7, +9.0] | 300 |
| Gemma 4 E2B: +table vs plain (T2) | 45.0 | 78.0 | +33.0 | [+28.3, +38.0] | 300 |
| Gemma 4 E2B: +table vs plain (D1) | 41.0 | 75.7 | +34.7 | [+27.0, +42.0] | 300 |
| Gemma 4 E2B: normaliser vs plain (A1, A4, T2) | 26.7 | 99.8 | +73.1 | [+69.8, +76.6] | 900 |
| Gemma 4 E2B: +short table vs plain (4 core) | 30.2 | 52.7 | +22.4 | [+19.7, +25.3] | 1200 |
| Gemma 4 E2B: +short table vs +table (4 core) | 53.4 | 52.7 | -0.8 | [-2.8, +1.3] | 1200 |
| Gemma 4 E2B: +short table vs +table (A1) | 28.3 | 28.3 | +0.0 | [-6.3, +6.7] | 300 |
| Gemma 4 E2B: +short table vs +table (A4) | 31.7 | 32.0 | +0.3 | [-3.0, +4.0] | 300 |
| Gemma 4 E2B: +short table vs +table (T2) | 78.0 | 77.7 | -0.3 | [-3.7, +3.3] | 300 |
| Gemma 4 E2B: +short table vs +table (D1) | 75.7 | 72.7 | -3.0 | [-5.3, -1.0] | 300 |
| Qwen3-8B: +table vs plain (4 core) | 25.5 | 48.2 | +22.8 | [+18.7, +26.6] | 1200 |
| Qwen3-8B: +table vs plain (A1) | 4.3 | 24.0 | +19.7 | [+14.3, +25.3] | 300 |
| Qwen3-8B: +table vs plain (A4) | 22.7 | 39.7 | +17.0 | [+11.7, +22.3] | 300 |
| Qwen3-8B: +table vs plain (T2) | 39.0 | 75.0 | +36.0 | [+30.3, +41.7] | 300 |
| Qwen3-8B: +table vs plain (D1) | 36.0 | 54.3 | +18.3 | [+6.3, +30.7] | 300 |
| Qwen3-8B: normaliser vs plain (A1, A4, T2) | 22.0 | 94.0 | +72.0 | [+68.0, +76.2] | 900 |
| Qwen3-8B: +short table vs plain (4 core) | 25.5 | 67.8 | +42.2 | [+37.6, +47.1] | 1200 |
| Qwen3-8B: +short table vs +table (4 core) | 48.2 | 67.8 | +19.5 | [+15.6, +23.3] | 1200 |
| Qwen3-8B: +short table vs +table (A1) | 24.0 | 94.7 | +70.7 | [+64.3, +77.0] | 300 |
| Qwen3-8B: +short table vs +table (A4) | 39.7 | 45.0 | +5.3 | [+1.3, +9.7] | 300 |
| Qwen3-8B: +short table vs +table (T2) | 75.0 | 74.0 | -1.0 | [-4.3, +2.3] | 300 |
| Qwen3-8B: +short table vs +table (D1) | 54.3 | 57.3 | +3.0 | [-1.3, +7.7] | 300 |
| Qalb-1.0 8B: +table vs plain (4 core) | 12.1 | 18.2 | +6.1 | [+3.8, +8.4] | 1200 |
| Qalb-1.0 8B: +table vs plain (A1) | 11.7 | 18.7 | +7.0 | [+3.3, +11.0] | 300 |
| Qalb-1.0 8B: +table vs plain (A4) | 15.3 | 13.0 | -2.3 | [-6.3, +2.0] | 300 |
| Qalb-1.0 8B: +table vs plain (T2) | 2.0 | 8.3 | +6.3 | [+3.0, +9.7] | 300 |
| Qalb-1.0 8B: +table vs plain (D1) | 19.3 | 32.7 | +13.3 | [+7.3, +20.0] | 300 |
| Qalb-1.0 8B: normaliser vs plain (A1, A4, T2) | 9.7 | 94.6 | +84.9 | [+82.2, +87.3] | 900 |
| Qalb-1.0 8B: +short table vs plain (4 core) | 12.1 | 35.2 | +23.1 | [+19.9, +26.3] | 1200 |
| Qalb-1.0 8B: +short table vs +table (4 core) | 18.2 | 35.2 | +17.0 | [+14.1, +19.8] | 1200 |
| Qalb-1.0 8B: +short table vs +table (A1) | 18.7 | 57.0 | +38.3 | [+32.7, +44.0] | 300 |
| Qalb-1.0 8B: +short table vs +table (A4) | 13.0 | 15.0 | +2.0 | [-1.7, +5.7] | 300 |
| Qalb-1.0 8B: +short table vs +table (T2) | 8.3 | 22.7 | +14.3 | [+9.7, +19.0] | 300 |
| Qalb-1.0 8B: +short table vs +table (D1) | 32.7 | 46.0 | +13.3 | [+7.7, +19.0] | 300 |
| Qwen3-4B: thinking on vs off (4 core) | 10.5 | 18.3 | +7.8 | [+5.8, +9.9] | 1200 |
| Qwen3-4B: thinking on vs off (T2) | 6.0 | 20.0 | +14.0 | [+9.3, +19.0] | 300 |
| Qwen3-4B: thinking on vs off (D1) | 26.0 | 40.7 | +14.7 | [+10.0, +19.7] | 300 |
| Qwen3-8B: thinking on vs off (4 core) | 25.5 | 29.5 | +4.0 | [+1.7, +6.3] | 1200 |
| Qwen3-8B: thinking on vs off (T2) | 39.0 | 36.7 | -2.3 | [-6.0, +1.0] | 300 |
| Qwen3-8B: thinking on vs off (D1) | 36.0 | 47.7 | +11.7 | [+5.3, +18.3] | 300 |
| Gemini 3.5 Flash-Lite: high thinking vs off (4 core) | 91.0 | 98.1 | +7.1 | [+5.2, +8.9] | 1200 |
| Gemini 3.6 Flash: default thinking vs off (4 core) | 98.8 | 99.9 | +1.2 | [+0.5, +1.9] | 1200 |
| Qwen3-8B: three-script adapter vs base (4 core) | 25.5 | 94.3 | +68.8 | [+65.0, +72.3] | 1200 |
| Qwen3-8B adapter: all three vs ur+hi, Roman | 40.0 | 91.8 | +51.8 | [+46.8, +56.8] | 400 |
| Qwen3-8B adapter: seed 1 vs seed 0 (4 core) | 94.3 | 94.4 | +0.1 | [-1.0, +1.2] | 1200 |
| Qwen3-8B adapter: all three vs same size, Urdu | 86.5 | 95.0 | +8.5 | [+5.8, +11.5] | 400 |
| Qwen3-8B adapter: all three vs same size, Devanagari | 88.5 | 96.2 | +7.8 | [+5.2, +10.5] | 400 |
| Qwen3-8B adapter: templates held out vs trained (items with those templates) | 83.2 | 83.8 | +0.6 | [-3.2, +4.4] | 339 |
| Full benchmark Words: Qwen3.5-9B vs Qwen3-8B | 25.6 | 23.1 | -2.5 | [-4.2, -0.7] | 3000 |
| Full benchmark all ten: Qwen3.5-9B vs Qwen3-8B | 30.5 | 33.7 | +3.2 | [+2.1, +4.2] | 7500 |
| Full benchmark Words: Gemma 4 E2B vs Qwen3-8B | 25.6 | 30.1 | +4.5 | [+3.1, +6.1] | 3000 |
| Full benchmark all ten: Gemma 4 E2B vs Qwen3-8B | 30.5 | 33.1 | +2.7 | [+1.6, +3.8] | 7500 |
| Gemma 4 E2B: NeMo ITN input vs words (Devanagari, 9 number categories) | 49.4 | 75.3 | +25.9 | [+22.1, +29.6] | 900 |
| Qwen3-8B: NeMo ITN input vs words (Devanagari, 9 number categories) | 45.0 | 79.7 | +34.7 | [+30.7, +38.9] | 900 |
| Qalb-1.0 8B: NeMo ITN input vs words (Devanagari, 9 number categories) | 27.2 | 67.3 | +40.1 | [+36.2, +43.9] | 900 |
| Qwen3-4B: sampled 3-seed mean vs greedy (4 core) | 10.5 | 10.4 | -0.1 | [-0.5, +0.2] | 1200 |
| Qwen3-8B: sampled 3-seed mean vs greedy (4 core) | 25.5 | 25.5 | -0.0 | [-0.3, +0.2] | 1200 |
| Gemma 4 E2B: digit twin vs words (9 number categories) | 32.5 | 99.7 | +67.1 | [+64.9, +69.5] | 2700 |
| Gemma 4 E4B: digit twin vs words (9 number categories) | 52.0 | 100.0 | +48.0 | [+45.4, +50.7] | 2700 |
| Gemma 4 12B: digit twin vs words (9 number categories) | 62.3 | 100.0 | +37.7 | [+35.4, +40.1] | 2700 |
| Qwen3-1.7B: digit twin vs words (9 number categories) | 9.3 | 93.3 | +84.0 | [+82.1, +85.8] | 2700 |
| Qwen3-4B: digit twin vs words (9 number categories) | 17.9 | 95.8 | +77.9 | [+75.9, +80.0] | 2700 |
| Qwen3-8B: digit twin vs words (9 number categories) | 30.7 | 96.8 | +66.1 | [+63.5, +68.5] | 2700 |
| Qwen3.5-2B: digit twin vs words (9 number categories) | 11.0 | 96.7 | +85.7 | [+84.0, +87.4] | 2700 |
| Qwen3.5-4B: digit twin vs words (9 number categories) | 20.0 | 99.1 | +79.1 | [+77.0, +81.2] | 2700 |
| Qwen3.5-9B: digit twin vs words (9 number categories) | 33.2 | 99.8 | +66.6 | [+64.1, +69.0] | 2700 |
| Llama-3.1-8B: digit twin vs words (9 number categories) | 25.6 | 98.4 | +72.8 | [+70.5, +75.1] | 2700 |
| Qalb-1.0 8B: digit twin vs words (9 number categories) | 18.3 | 95.5 | +77.2 | [+75.1, +79.4] | 2700 |
| Alif-1.0 8B: digit twin vs words (9 number categories) | 21.6 | 98.3 | +76.7 | [+74.6, +79.1] | 2700 |
| Nemotron-Mini-Hindi 4B: digit twin vs words (9 number categories) | 33.2 | 92.9 | +59.6 | [+57.4, +62.0] | 2700 |
| Qwen3-8B: native tools vs JSON prompt (4 core) | 25.5 | 24.2 | -1.3 | [-2.2, -0.6] | 1200 |
| Qwen3.5-9B: native tools vs JSON prompt (4 core) | 23.3 | 23.1 | -0.2 | [-2.0, +1.5] | 1200 |
| Gemma 4 E4B: native tools vs JSON prompt (4 core) | 42.2 | 36.6 | -5.6 | [-7.3, -3.8] | 1200 |
| Nemotron-Mini-Hindi 4B: native tools vs JSON prompt (4 core) | 23.6 | 21.7 | -1.9 | [-3.7, -0.2] | 1200 |
| Llama-3.1-8B: native tools vs JSON prompt (4 core) | 22.1 | 19.8 | -2.3 | [-4.2, -0.3] | 1200 |

## Three-script adapter, 1,200 core items: number phrase seen in training or not

| category | seen | unseen |
|---|---|---|
| A1 | 87.4 (n=199) | 61.4 (n=101) |
| A4 | 100.0 (n=149) | 99.3 (n=151) |
| T2 | 100.0 (n=207) | 100.0 (n=93) |
| D1 | 99.0 (n=300) | - |
| all | 96.7 (n=855) | 88.4 (n=345) |
