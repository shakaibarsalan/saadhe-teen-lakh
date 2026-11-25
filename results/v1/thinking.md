# Thinking mode on the 1,200 subset word items (A1, A4, T2, D1)

Value accuracy (%) with 95% Wilson interval. `off` = the model's full-v1 answers (thinking disabled, greedy); `on` = thinking enabled (sampled, max 3,072 new tokens; truncated replies count as wrong).

## Qwen/Qwen3-8B (600 of 1200 items)

| slice | off | on | truncated |
|---|---|---|---|
| all | 25.3 [22.0, 29.0] | 30.5 [26.9, 34.3] | 0 |
| A1 | 3.6 [1.5, 8.1] | 4.3 [2.0, 9.0] | 0 |
| A4 | 25.3 [19.2, 32.6] | 31.6 [24.9, 39.3] | 0 |
| T2 | 35.1 [27.9, 43.1] | 34.5 [27.3, 42.4] | 0 |
| D1 | 35.7 [28.6, 43.5] | 49.4 [41.6, 57.2] | 0 |
| ur | 29.9 [23.9, 36.7] | 34.0 [27.7, 40.9] | 0 |
| rom | 10.5 [7.0, 15.5] | 17.0 [12.4, 22.8] | 0 |
| hi | 35.4 [29.2, 42.2] | 40.3 [33.8, 47.1] | 0 |

Wrong without thinking but right with it: 48; the reverse: 17. Median thinking length: 939 characters.

