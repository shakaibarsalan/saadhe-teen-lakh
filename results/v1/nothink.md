# Gemini 3.6 Flash with and without thinking (frontier subset)

| thinking | items | Words | Urdu | Roman | Devanagari | Digits | median output tokens |
|---|---|---|---|---|---|---|---|
| off | 3900 | 98.8 | 99.0 | 97.8 | 99.5 | 100.0 | 32 |
| on | 3900 | 99.9 | 99.8 | 100.0 | 100.0 | 100.0 | 387 |

| category | off | on |
|---|---|---|
| A0 | 100.0 | 100.0 |
| A1 | 97.3 | 100.0 |
| A2 | 99.3 | 100.0 |
| A3 | 98.7 | 99.7 |
| A4 | 97.7 | 99.7 |
| A5 | 99.0 | 100.0 |
| A6 | 99.3 | 99.7 |
| D0 | 100.0 | 100.0 |
| D1 | 100.0 | 100.0 |
| T0 | 100.0 | 100.0 |
| T1 | 100.0 | 100.0 |
| T2 | 100.0 | 100.0 |
| T3 | 100.0 | 99.7 |

## Gemini 3.5 Flash-Lite, 1,200 core word items: thinking off vs high

| thinking | Words | Urdu | Roman | Devanagari | A1 | A4 | T2 | D1 | median output tokens |
|---|---|---|---|---|---|---|---|---|---|
| off | 91.0 | 92.2 | 82.8 | 98.0 | 87.3 | 85.7 | 98.0 | 93.0 | 34 |
| on | 98.1 | 97.2 | 98.2 | 98.8 | 95.0 | 99.0 | 99.7 | 98.7 | 456 |
