"""Tokenizer fertility of the quantity spans by script (reviewer W6): how many tokens does each model family spend on
the same amount, time or day word in Urdu, Roman Urdu and Devanagari? Tokenizers only (tokenizer.json from the Hugging
Face Hub, no model weights, no inference).

usage: uv run --with tokenizers --with huggingface_hub python tools/analyze_fertility.py
       ->  results/v1/fertility.md + fertility.json
"""
import collections
import gzip
import json
from pathlib import Path

from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

TOK = {"Qwen3": "Qwen/Qwen3-8B", "Qwen3.5": "Qwen/Qwen3.5-9B", "Gemma 4": "google/gemma-4-12B-it",
       "Llama-3.1 (Alif, Qalb)": "unsloth/Llama-3.1-8B-Instruct"}
items = [json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")]
word = [it for it in items if not it["category"].startswith(("A0", "T0", "D0")) and it["meta"].get("quantity")]
res = {}
for fam, mid in TOK.items():
    tk = Tokenizer.from_file(hf_hub_download(mid, "tokenizer.json"))
    by = collections.defaultdict(list)
    for it in word:
        q = it["meta"]["quantity"]
        by[it["script"]].append(len(tk.encode(q, add_special_tokens=False).ids) / max(1, len(q.split())))
    res[fam] = {s: sum(v) / len(v) for s, v in by.items()}
md = ["# Tokens per word of the quantity span (word items), by tokenizer and script", "",
      "| tokenizer | Urdu | Roman | Devanagari |", "|---|---|---|---|"]
md += [f"| {f} | {r['ur']:.2f} | {r['rom']:.2f} | {r['hi']:.2f} |" for f, r in res.items()]
Path("results/v1/fertility.md").write_text("\n".join(md) + "\n", encoding="utf-8")
Path("results/v1/fertility.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
print("\n".join(md))
