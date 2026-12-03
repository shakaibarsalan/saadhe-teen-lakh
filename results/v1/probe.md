# Probe set: prompt paraphrases and code-mixed amounts

p0 and words (original) are the model's full-v1 answers (same items, greedy, thinking off) for: Qwen/Qwen3-8B, google/gemma-4-E2B-it.

## Prompt paraphrases (1,200 core word items of the frontier subset)

| model | original (p0) | p1 | p2 | p3 | range |
|---|---|---|---|---|---|
| Qwen3-8B | 25.5 | 26.1 | 25.7 | 22.9 | 3.2 |
| google/gemma-4-E2B-it | 30.3 | 29.9 | 30.5 | 29.9 | 0.6 |

## Code-mixed Roman amounts (200 A3/A4 Roman items)

| model | words (original) | decimal + scale | digits + scale words | English words |
|---|---|---|---|---|
| Qwen3-8B | 0.0 (n=200) | 94.0 (n=150) | 86.0 (n=200) | 82.5 (n=200) |
| google/gemma-4-E2B-it | 2.5 (n=200) | 36.0 (n=150) | 53.5 (n=200) | 65.5 (n=200) |
