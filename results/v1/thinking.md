# Thinking mode on the 1,200 subset word items (A1, A4, T2, D1)

Value accuracy (%) with 95% Wilson interval. `off` = the model's full-v1 answers (thinking disabled, greedy); `on` = thinking enabled (sampled, max 3,072 new tokens; truncated replies count as wrong).

## Qwen/Qwen3-4B (1200 of 1200 items)

| slice | off | on | truncated |
|---|---|---|---|
| all | 10.5 [8.9, 12.4] | 18.3 [16.2, 20.6] | 8 |
| A1 | 0.3 [0.1, 1.9] | 0.3 [0.1, 1.9] | 0 |
| A4 | 9.7 [6.8, 13.5] | 12.3 [9.1, 16.5] | 0 |
| T2 | 6.0 [3.8, 9.3] | 20.0 [15.9, 24.9] | 1 |
| D1 | 26.0 [21.4, 31.2] | 40.7 [35.3, 46.3] | 7 |
| ur | 11.5 [8.7, 15.0] | 23.5 [19.6, 27.9] | 2 |
| rom | 6.0 [4.1, 8.8] | 7.5 [5.3, 10.5] | 2 |
| hi | 14.0 [10.9, 17.7] | 24.0 [20.1, 28.4] | 4 |

Wrong without thinking but right with it: 109; the reverse: 15. Median thinking length: 773 characters.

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

