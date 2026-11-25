"""Run one model on the v1 items on the Mac (Apple silicon), same prompts and decoding as kaggle/runner.py.

Same as the Kaggle worker: chat template with enable_thinking=False, greedy (do_sample=False),
max_new_tokens=128, left padding, prompts sorted by length, one JSON line per item, resumable.
Backends:
  hf  (default) transformers on MPS, fp16. Same code path and dtype as the Kaggle T4 run.
  mlx           mlx-lm (faster on Apple silicon; different kernels, so a recheck is even more important).

Qwen3-8B part 2 (the 4,710 items part 1 did not reach), from the paper folder on the Mac:
  uv run --with torch --with "transformers==5.23.0" --with accelerate python mac/run_mac.py \
      --model Qwen/Qwen3-8B --items data/v1/items.jsonl.gz \
      --skip-done results/raw/v1full/a1/out_Qwen__Qwen3-8B.jsonl \
      --out results/raw/v1full/mac --recheck 200
--recheck N also re-runs N part-1 items (fixed seed) into out_<model>__recheck.jsonl, so we can
report how often the Mac answer differs from the Kaggle T4 answer for the same item.
"""
import argparse, gzip, json, os, random, sys, time

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--name", default="", help="model name for the output file/records (default: --model; set it when --model is a local folder)")
ap.add_argument("--items", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--skip-done", nargs="*", default=[], help="output files whose ids are already answered")
ap.add_argument("--recheck", type=int, default=0, help="re-run N already-answered ids (agreement check)")
ap.add_argument("--backend", choices=["hf", "mlx"], default="hf")
ap.add_argument("--dtype", default="fp16")
ap.add_argument("--bs", type=int, default=8)
ap.add_argument("--limit", type=int, default=0, help="smoke test: only the first N items")
ap.add_argument("--allow-cpu", action="store_true", help="smoke test off the Mac (use with --dtype fp32 and a tiny model)")
a = ap.parse_args()

MAX_NEW = 128
op = gzip.open if a.items.endswith(".gz") else open
items = [json.loads(l) for l in op(a.items, "rt", encoding="utf-8") if l.strip()]
done_elsewhere = set()
for p in a.skip_done:
    done_elsewhere |= {json.loads(l)["id"] for l in open(p, encoding="utf-8") if l.strip()}
os.makedirs(a.out, exist_ok=True)
name = a.name or a.model
slug = name.replace("/", "__")
label = f"{a.dtype}-mac-{a.backend}"


def done_ids(path):
    return {json.loads(l)["id"] for l in open(path, encoding="utf-8") if l.strip()} if os.path.exists(path) else set()


main_path = f"{a.out}/out_{slug}.jsonl"
jobs = [(main_path, [it for it in items if it["id"] not in done_elsewhere])]
if a.recheck:
    pool = sorted(i for i in (it["id"] for it in items) if i in done_elsewhere)
    pick = set(random.Random(20261119).sample(pool, min(a.recheck, len(pool))))
    jobs.append((f"{a.out}/out_{slug}__recheck.jsonl", [it for it in items if it["id"] in pick]))
jobs = [(p, [it for it in todo if it["id"] not in done_ids(p)]) for p, todo in jobs]
if a.limit:
    jobs = [(p, todo[:a.limit]) for p, todo in jobs]
print({p: len(t) for p, t in jobs}, flush=True)

t0 = time.time()
if a.backend == "hf":
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    if dev == "cpu" and not a.allow_cpu:
        sys.exit("MPS not available: run this on the Mac (Apple silicon)")
    dt = {"fp16": torch.float16, "bf16": torch.bfloat16, "fp32": torch.float32}[a.dtype]
    tok = AutoTokenizer.from_pretrained(a.model)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(a.model, dtype=dt).to(dev).eval()
else:
    from mlx_lm import load, generate
    model, tok = load(a.model)
print(f"== {a.model} loaded in {time.time()-t0:.0f}s ({label})", flush=True)


NL2 = chr(10) * 2
LLAMA3 = ("<|begin_of_text|><|start_header_id|>system<|end_header_id|>" + NL2 + "{s}<|eot_id|>"
          "<|start_header_id|>user<|end_header_id|>" + NL2 + "{u}<|eot_id|>"
          "<|start_header_id|>assistant<|end_header_id|>" + NL2)
NO_TEMPLATE = not getattr(tok, "chat_template", None)
EOS = [tok.eos_token_id]
if NO_TEMPLATE:   # as kaggle/runner.py: Llama-3 format (e.g. Qalb, base Llama-3.1), stop at <|eot_id|> too
    print("no chat_template: using Llama-3 format", flush=True)
    eot = tok.convert_tokens_to_ids("<|eot_id|>")
    if isinstance(eot, int) and eot >= 0:
        EOS.append(eot)
        if a.backend == "mlx":
            tok.add_eos_token("<|eot_id|>")


def prompt(it):   # identical to kaggle/runner.py for chat models
    if NO_TEMPLATE:
        return LLAMA3.format(s=it["system"], u=it["user"])
    msgs = [{"role": "system", "content": it["system"]}, {"role": "user", "content": it["user"]}]
    try:
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except Exception:
        msgs = [{"role": "user", "content": it["system"] + "\n\n" + it["user"]}]
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)


for path, todo in jobs:
    ps = sorted(((it, prompt(it)) for it in todo), key=lambda x: len(x[1]))
    with open(path, "a", encoding="utf-8") as f:
        for b in range(0, len(ps), a.bs if a.backend == "hf" else 1):
            batch = ps[b:b + (a.bs if a.backend == "hf" else 1)]
            tb = time.time()
            if a.backend == "hf":
                enc = tok([p for _, p in batch], return_tensors="pt", padding=True, add_special_tokens=False).to(dev)
                with torch.no_grad():
                    gen = model.generate(**enc, max_new_tokens=MAX_NEW, do_sample=False,
                                         pad_token_id=tok.pad_token_id, eos_token_id=EOS)
                texts = tok.batch_decode(gen[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
            else:   # mlx-lm default sampler is greedy (temp 0)
                texts = [generate(model, tok, prompt=batch[0][1], max_tokens=MAX_NEW, verbose=False)]
            for (it, _), txt in zip(batch, texts):
                f.write(json.dumps({"id": it["id"], "model": name, "dtype": label, "out": txt}, ensure_ascii=False) + "\n")
            f.flush()
            n = b + len(batch)
            if n % 200 < len(batch) or n == len(ps):
                el = time.time() - t0
                print(f"{os.path.basename(path)} {n}/{len(ps)}  last batch {time.time()-tb:.1f}s  elapsed {el/60:.0f} min", flush=True)
print(f"ALL DONE in {(time.time()-t0)/60:.0f} min", flush=True)
