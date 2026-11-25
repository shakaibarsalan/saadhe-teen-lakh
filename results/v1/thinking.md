# Thinking mode on the 1,200 subset word items (A1, A4, T2, D1)

Value accuracy (%) with 95% Wilson interval. `off` = the model's full-v1 answers (thinking disabled, greedy); `on` = thinking enabled (sampled, max 3,072 new tokens; truncated replies count as wrong).

## Qwen/Qwen3-8B (1200 of 1200 items)

| slice | off | on | truncated |
|---|---|---|---|
| all | 25.5 [23.1, 28.0] | 29.5 [27.0, 32.1] | 0 |
| A1 | 4.3 [2.5, 7.3] | 3.7 [2.1, 6.4] | 0 |
| A4 | 22.7 [18.3, 27.7] | 30.0 [25.1, 35.4] | 0 |
| T2 | 39.0 [33.7, 44.6] | 36.7 [31.4, 42.3] | 0 |
| D1 | 36.0 [30.8, 41.6] | 47.7 [42.1, 53.3] | 0 |
| ur | 31.8 [27.4, 36.5] | 35.5 [31.0, 40.3] | 0 |
| rom | 9.8 [7.2, 13.1] | 13.0 [10.1, 16.7] | 0 |
| hi | 35.0 [30.5, 39.8] | 40.0 [35.3, 44.9] | 0 |

Wrong without thinking but right with it: 89; the reverse: 41. Median thinking length: 919 characters.

