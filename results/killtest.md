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
- Thinking mode and 4-bit not yet run (API models: see below).
- His validation of the lexicon/items is still pending: a lexicon error would show as a model
  "error". All failures shown above use standard, unambiguous forms.

## Frontier API comparison (17 Nov, laptop, $0.78 total)

Same 750 prompts, same system prompt. gpt-5.4-mini (reasoning low) and Gemini 3.5 Flash-Lite.

| Model | Valid JSON | Word items | Digit controls | Gap |
|---|---|---|---|---|
| gpt-5.4-mini | 100% | 91.7% | 100.0% | +8.3 |
| gemini-3.5-flash-lite | 99.5% | 91.5% | 99.3% | +7.8 |

**Framing consequence:** the headline is not "LLMs can't do Hindustani numbers". Small open models
that people deploy locally (8-12B) score 10-58%; cheap frontier APIs score ~92%. The paper is about
the on-device/open-model gap, plus where frontier models still fail.

Where the ~50 frontier errors per model concentrate (error rate per construction):

| Construction | gpt-5.4-mini | Flash-Lite |
|---|---|---|
| paune × lakh | 40% (12/30) | 33% (10/30) |
| paune × crore | 22% (4/18) | 22% (4/18) |
| sawa × crore | 11% (2/18) | 44% (8/18) |
| irregular 30-99 (money / count) | 12% / 12% | 5% / 16% |
| saadhe × lakh/crore | 7-8% | 7-8% |
| fraction clock (saadhe / paune) | 7% / 4% | 7% / 4% |
| past-tense kal | 3% (1/39) | 0% |
| parson (past / future) | 11% / 0% | 3% / 8% |
| by script: Roman / Urdu / Devanagari | 9% / 8% / 3% | 12% / 5% / 3% |

So: **paune (and sawa) with big scales, irregular numerals and Roman Urdu** remain frontier
problems. Past-tense *kal* is a small-model problem only. Pure lakh/crore magnitude errors (×10)
are rare for frontier models (1 case); the errors are in the fraction arithmetic
(पौने बीस लाख → 19,25,000; saray chaar crore → 4 crore).

## Size-scaling view (18 Nov)

Full table: `scaling_table.md` (Qwen3.8-27B and gpt-oss-120b via Groq free tier, Gemma-4-31B via the
Gemini free tier, same prompts). Word-item accuracy: Urdu 8B models 9-11% · Qwen3/3.5 8-9B 22% ·
Gemma-4-E4B 37% · Qwen3.8-27B 46% · gpt-oss-120b (reasoning low) 53% · Gemma-4-12B 58% ·
**Gemma-4-31B 90.5%** · Flash-Lite / gpt-5.4-mini ~92%. Digit controls are 93-100% for all of them.
Within one family the jump is steep (Gemma 4: E4B 37% → 12B 58% → 31B 90.5%; Qwen: 9B 22% → 27B
46%). Roman Urdu is the lowest script for every model, and the gap persists at 31B and frontier
(83-89% vs 96-99% Devanagari). Figure F2 in the paper: words vs digits by model size.
