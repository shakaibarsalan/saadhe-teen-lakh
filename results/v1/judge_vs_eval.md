# Flash-Lite as judge vs. as evaluated model, same items

Judge: annotation prompt, value fields in free JSON, thinking level high (validation/judge.py).
Evaluated: the benchmark's tool-call prompt via the Kaggle Benchmarks proxy, default (no) thinking.

- Judged items: 507; gold recovered by the judge: 503.
- Items in both (judge sample within the 3,900-item subset): 213; judge right 211, evaluated model right 197.
- Word items in both: 162; judge right 160, evaluated right 146 (wrong only when evaluated: 15; wrong only as judge: 1).
- Median output tokens per answer: judge 562 (incl. thinking), evaluated 32.

| category | n | judge % | evaluated % |
|---|---|---|---|
| A0 | 18 | 100.0 | 100.0 |
| A1 | 19 | 100.0 | 89.5 |
| A2 | 20 | 95.0 | 80.0 |
| A3 | 16 | 100.0 | 62.5 |
| A4 | 15 | 100.0 | 86.7 |
| A5 | 15 | 93.3 | 100.0 |
| A6 | 14 | 100.0 | 100.0 |
| D0 | 17 | 100.0 | 100.0 |
| D1 | 14 | 100.0 | 100.0 |
| T0 | 16 | 100.0 | 100.0 |
| T1 | 15 | 100.0 | 100.0 |
| T2 | 17 | 100.0 | 88.2 |
| T3 | 17 | 100.0 | 100.0 |
