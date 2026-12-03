# NeMo Hindi ITN: why A6 collapses (checked on kaggle/saturday/items/nemo.jsonl, 900 items)

- A6 is mixed digits + scale word ("1.75 लाख रुपये", "पौने 15 लाख"). In all 100 A6 items NeMo rewrites only the scale word,
  so "1.75 लाख रुपये" becomes "1.75 ₹१०००००". The digits and the scale are now two separate numbers and the models send
  the scale alone (Qwen3-8B answers 100000 / 1000000 / 50000). A6 accuracy falls to 0% (Qwen3-8B), 6% (Qalb), 1% (Gemma 4 E2B).
- NeMo also reads the imperative "दो" (give) as the number 2: "सेंड कर दो प्लीज़" becomes "सेंड कर २ प्लीज़".
  This hits 460 of 900 items (every category). It does not hurt much: outside A6, value accuracy on those items vs the
  rest is 92.2 vs 87.1 (Qwen3-8B), 73.2 vs 76.7 (Qalb), 85.1 vs 84.2 (Gemma 4 E2B). The models ignore the stray digit.
- So a text normaliser in front of the model fixes most pure-word numbers (+26 to +40 pts overall) but creates a new
  failure on exactly the code-mixed form that ASR output produces.
