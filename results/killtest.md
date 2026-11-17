# Week-1 kill test: results (17 Nov 2026)

**Verdict: GO.** Every valid model is far below 85% on word-form items, and the word-vs-digit gap
is 41-76 points (rule needed ≥10 points for ≥2 models).

Setup: `data/killtest.jsonl` (seed 20261117), 600 hard prompts (A1 irregular 30-99, A4 fraction ×
lakh/crore, T2 fraction clock, D1 kal/parson by tense; 50 paired specs × 3 scripts) + 150 digit
controls (A0 amounts, T0 clock). Greedy decoding, prompt-based JSON tool call, thinking off,
Kaggle T4 ×2 via transformers 5.23.0. Metric: value of the target argument (format-lenient).
Full tables: `killtest_scores.txt`. Raw outputs: `raw/v1`, `raw/v2`, `raw/v4`.

| Model | Precision | Valid JSON | Word items | Digit controls | Gap |
|---|---|---|---|---|---|
| Qwen3-8B | fp16 | 100% | 22.0% | 93.3% | +71.3 |
| Qwen3.5-9B | fp16 | 100% | 22.5% | 98.0% | +75.5 |
| Gemma-4-E4B-it | bf16 | 100% | 37.0% | 96.7% | +59.7 |
| Gemma-4-12B-it | bf16 | 100% | 57.9% | 98.7% | +40.8 |
| Qalb-1.0-8B (Urdu) | fp16 | 99.2% | 10.5% | 80.7% | +70.2 |
| Alif-1.0-8B (Urdu) | fp16 | 77.7% | excluded (<90% valid JSON; wrong prompt format, see below) | | |

Gemma-4-12B covers 744/750 prompts (bf16 is slow on T4; the 6 longest were cut by the time cap).

Accuracy by script (word items, all 4 hard categories pooled, n=200 per cell unless noted):

| Model | Urdu script | Roman Urdu | Devanagari |
|---|---|---|---|
| Qwen3-8B | 24.5% | 9.5% | 32.0% |
| Qwen3.5-9B | 21.5% | 12.5% | 33.5% |
| Gemma-4-E4B | 30.5% | 18.0% | 62.5% |
| Gemma-4-12B | 57.5% | 29.9% (n=194) | 85.5% |
| Qalb-8B | 9.5% | 3.5% | 18.5% |

## What fails (first look)
- **Irregular 30-99 (A1):** 5-40% overall. Typical: rounding to a ten (چوالیس 44 → 40), dropping
  the number (untalees hazaar → 1000), or copying the word into another field (event="satattar").
- **Fractions × scale (A4):** saadhe/paune/sawa dropped (saadhe sattrah lakh → 17 lakh); paune do
  lakh → 200000; scale errors (derh crore → 10 crore).
- **Fraction clock (T2):** paune X rarely becomes (X−1):45; Qalb rounds every time to the hour (0%).
- **Deixis (D1):** past-tense *kal* read as tomorrow (Qwen3-8B 26/39, Gemma-E4B 23/39); *parson*
  often treated as ±1 day. Gemma-4-12B handles it (82%).
- **Roman Urdu is worst for every model**, including canonical spellings, while Roman digit
  controls in the same templates score 80-98%. Pipeline audit (no artifact): `roman_audit.txt`.
- Hindi (Devanagari) is the easiest script, strongly so for Gemma 4: the gap is partly script /
  training-data, not only the language. This is RQ2 in PLAN.md.

## Caveats before the paper
- Alif's outputs start with "### Instruction / ### Response": it expects an Alpaca-style prompt,
  not Llama-3 chat. Rerun Alif with its own format in the full run.
- Qalb and Alif digit controls are weaker (59-81%), so part of their gap is general tool-calling
  weakness; report gap and absolute numbers together.
- 50 paired specs per category: CIs are wide (±~14 points per cell). The full benchmark has 250.
- Thinking mode, 4-bit, and API models not yet run.
- His validation of the lexicon/items is still pending: a lexicon error would show as a model
  "error". All failures shown above use standard, unambiguous forms.
