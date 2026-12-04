# Saadhe Teen Lakh

A grammar-generated benchmark that asks whether an LLM tool-calling agent turns Hindustani number
words, money amounts, clock times and deictic days into the right tool argument:
*"Ali ko paune do lakh bhej do"* must become `send_money(amount=175000)`, and
*"kal shaam paune saat baje"* must become `set_reminder(time="18:45")` with tomorrow's date.

Every item exists in three scripts: Urdu (Perso-Arabic), Roman Urdu with attested spelling variants
(*saadhe, sadhe, saray, saarhe*), and Hindi (Devanagari). Gold values are computed from an abstract
specification with exact rational arithmetic, never read off the text, and a separately written
parser re-reads every surface string (the test suite requires both to agree on every item).

## Contents

| Path | What |
|---|---|
| `data/v1/items.jsonl.gz` | v1 benchmark, 9,750 items (13 categories x 250 specifications x 3 scripts); `MANIFEST.json` has counts and the sha256 |
| `data/v1/frontier_subset_ids.txt` | 3,900-item subset (300 per category) used for hosted models |
| `data/killtest.jsonl` | 750-prompt diagnostic set (A1, A4, T2, D1 + digit controls) |
| `data/v1/fixes/items_fixes.jsonl` | items of the fixes experiment (`#plain`, `#table`, `#itn`) |
| `data/v1/fewshot/` | the 1,200 items of the few-shot baseline (five worked examples in each prompt) |
| `data/v1/qlora/` | generated training sets of the LoRA adapters (`train_urhi`, `train_all`, `train_allm`, `train_tplm`) and their stats |
| `src/stl/` | lexicon, generator, independent parser/normaliser, scorer |
| `results/raw/` | every model output behind the paper's numbers, one JSON line per item; `qlora/` also has the exact training and evaluation workers of each adapter run (adapter weights are not included) |
| `results/v1/` | analysis tables (`analysis.md`, `fixes.md`) recomputed from the raw outputs |
| `validation/` | blind LLM-judge validation of a stratified sample, CLDR reference check |
| `data/v1/probe/`, `data/v1/paraphrase/`, `data/v1/codemix/` | probe sets: three rewordings of the system prompt, and code-mixed Roman amounts (*1.75 lakh*, *1 lakh 75 hazaar*, *one lakh seventy five thousand*) |
| `results/raw/nothink/`, `results/raw/thinkhosted/` | Gemini 3.6 Flash with thinking off; Gemini 3.5 Flash-Lite with thinking on (core items) |
| `results/raw/itn_nemo/` | NVIDIA NeMo Hindi inverse text normalisation run on the Devanagari items (off-the-shelf baseline) |
| `tools/analyze_extra.py`, `tools/judge_vs_eval.py`, `tools/analyze_heldout.py`, `tools/analyze_itn.py`, `tools/analyze_nothink.py`, `tools/analyze_fertility.py`, `tools/analyze_probe.py` | further analyses of the paper's appendix (all from the raw outputs) |
| `kaggle/saturday/items/` | items of the later runs: digit twins and an English control, native tool calling, a reference table cut to the request's numerals, NeMo output as input, thinking off with sampling |
| `results/raw/r3/` | outputs of those runs, scored by `tools/analyze_r3.py`; `results/raw/r3-replica/` is a second run of the short-table job on another machine, with identical replies |
| `kaggle/`, `mac/`, `colab/`, `api/` | the runners used for open and hosted models; `kaggle/qlora_runner.py` trains and evaluates the adapters |
| `tools/` | analysis, table generation and number checks |

## Categories

| Code | Construction (Roman example) | Gold |
|---|---|---|
| A0 | digits control (*2,50,000 rupay*) | 250000 |
| A1 | irregular 30-99 (*untalees hazaar*) | 39000 |
| A2 | sau/hazaar (*teen sau pachaas*) | 350 |
| A3 | lakh/crore (*do lakh pachees hazaar*) | 225000 |
| A4 | fraction x scale (*paune do lakh*) | 175000 |
| A5 | 11-49 x sau (*pandrah sau*) | 1500 |
| A6 | mixed digit-word (*saadhe 3 lakh*) | 350000 |
| T0 | digits control (*shaam 6:45 baje*) | 18:45 |
| T1 | X *baje* (*raat nau baje*) | 21:00 |
| T2 | fraction clock (*shaam paune saat baje*) | 18:45 |
| T3 | minutes (*dopahar teen bajne mein das minute*) | 14:50 |
| D0 | *aaj* control | today |
| D1 | *kal/parson* by tense | today +-1, +-2 |

Each item is a system prompt (tool list and today's date) and a user request; the model must answer
with one JSON tool call. Scoring reads the first JSON object of the reply and checks the target
argument by value (`"1,75,000"` and `175000` both count; strict typing is reported separately).

## Quick start

```sh
uv run --with pytest pytest -q                                   # generator and parser tests
PYTHONPATH=src uv run python -m stl.generate full /tmp/v1.jsonl   # regenerate v1 (fixed seed): same items as
                                                                 # data/v1, which only adds an empty "pending_native" field
PYTHONPATH=src uv run python -m stl.score data/killtest.jsonl results/raw/v1/out_*.jsonl  # per-model accuracy on the 750-prompt
                                                                 # diagnostic set; the last line is our week-1 go/no-go rule
PYTHONPATH=src uv run --with matplotlib python tools/analyze_v1.py      # all v1 tables from raw outputs
PYTHONPATH=src uv run --with matplotlib python tools/check_iclr_numbers.py  # recompute the numbers quoted in the paper text
```

To evaluate your own model, write one line per item, `{"id": ..., "out": "<raw model reply>"}`, to
`results/raw/<name>/out_<model>.jsonl`, then run `tools/analyze_v1.py`.

## Limitations

Items are synthetic and template-based; real speech and typing are messier (disfluencies,
code-switching, ASR errors). Naturalness and spellings were checked with reference resources and LLM
judges only. There was no native-speaker annotation, so some items may still sound unnatural.
The normaliser front-end in the fixes experiment shares the benchmark's lexicon, so its numbers are
an in-vocabulary upper bound for rule-based normalisers.

## License

Code: MIT (`LICENSE`). Data and released model outputs: CC BY 4.0 (`LICENSE-DATA`).

## Citation

Paper and BibTeX: to be added with the preprint.
