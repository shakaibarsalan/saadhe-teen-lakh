# Kaggle runner for Saadhe Teen Lakh. build_kernel.py pastes the items in
# below as ITEMS_B64 (gzip+base64 JSONL) and sets MODELS / BUDGET_MIN.
# Each model runs in its own Python process (no GPU memory carried over).
# Greedy decoding, prompt-based JSON tool calls, one output line per item.
import base64, gzip, json, os, subprocess, sys

ITEMS_B64 = "__ITEMS__"
MODELS = __MODELS__          # list of [hf_id, dtype, batch_size]
BUDGET_MIN = __BUDGET__      # per-model wall-clock cap (minutes)

OUT = "/kaggle/working" if os.path.isdir("/kaggle") else os.path.abspath("kaggle/build/smoke_out")
os.makedirs(OUT, exist_ok=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U",
                "transformers==5.23.0", "accelerate", "torchao>=0.16"], check=False)

items_path = f"{OUT}/items.jsonl"
if ITEMS_B64:
    open(items_path, "wb").write(gzip.decompress(base64.b64decode(ITEMS_B64)))
else:  # items come from an attached private dataset (large benchmark)
    import glob
    src = sorted(glob.glob("/kaggle/input/**/items.jsonl*", recursive=True))
    print("dataset items:", src, flush=True)
    data = open(src[0], "rb").read()
    open(items_path, "wb").write(gzip.decompress(data) if src[0].endswith(".gz") else data)

WORKER = r'''
import gc, json, os, sys, time, traceback
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

mid, dtype, bs, budget, items_path, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), sys.argv[5], sys.argv[6]
skip = set(json.loads(sys.argv[7])) if len(sys.argv) > 7 else set()
FMT = sys.argv[8] if len(sys.argv) > 8 else "chat"   # "chat" | "alpaca" (Alif) | "think" (thinking on, sampled) | "llama3" (plain Llama-3 format, as for Qalb: no injected "Today Date")
# round 3 (2 Dec): "sample:SEED" = thinking off, sampled exactly like the thinking runs (decoding confound);
# "tools" = the model's native tool-calling chat template (items carry "system_native" and "tools")
SEED = int(FMT.split(":")[1]) if FMT.startswith("sample:") else 0
MAX_NEW = 3072 if FMT == "think" else 192 if FMT == "tools" else 128
GEN = (dict(do_sample=True, temperature=0.6, top_p=0.95, top_k=20) if FMT == "think" or FMT.startswith("sample")
       else dict(do_sample=False))   # Qwen3 thinking-mode recommendation
torch.manual_seed(SEED)
items = [json.loads(l) for l in open(items_path, encoding="utf-8")]
items = [it for it in items if it["id"] not in skip]
log = open(f"{OUT}/run_log.txt", "a")
dt = {"fp16": torch.float16, "bf16": torch.bfloat16, "fp32": torch.float32}[dtype]
ngpu = torch.cuda.device_count()
max_memory = {i: ("12GiB" if i == 0 else "13GiB") for i in range(ngpu)}
max_memory["cpu"] = "1GiB"

slug = mid.replace("/", "__") + ("__" + FMT.replace(":", "") if FMT.startswith("sample") or FMT == "tools" else "")
out_path = f"{OUT}/out_{slug}.jsonl"
done = set()
if os.path.exists(out_path):
    done = {json.loads(l)["id"] for l in open(out_path, encoding="utf-8")}
todo = [it for it in items if it["id"] not in done]
t0 = time.time()
try:
    tok = AutoTokenizer.from_pretrained(mid)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    kw = dict(dtype=dt, device_map="auto", max_memory=max_memory)
    try:
        model = AutoModelForCausalLM.from_pretrained(mid, **kw)
    except Exception as e:
        print("CausalLM load failed, trying ImageTextToText:", str(e)[:300], flush=True)
        from transformers import AutoModelForImageTextToText
        model = AutoModelForImageTextToText.from_pretrained(mid, **kw)
    model.eval()
    devs = sorted({str(p.device) for p in model.parameters()})
    print(f"== {mid} loaded in {time.time()-t0:.0f}s on {devs}", flush=True)
    if any(d in ("cpu", "meta") for d in devs):
        raise RuntimeError(f"model offloaded to {devs}; too big for this setup")

    NL2 = chr(10) * 2
    LLAMA3 = ("<|begin_of_text|><|start_header_id|>system<|end_header_id|>" + NL2 + "{s}<|eot_id|>"
              "<|start_header_id|>user<|end_header_id|>" + NL2 + "{u}<|eot_id|>"
              "<|start_header_id|>assistant<|end_header_id|>" + NL2)
    eos = [tok.eos_token_id]
    gce = getattr(model.generation_config, "eos_token_id", None)   # end-of-turn ids the model's own config lists (Gemma 4 12B
    for e in (gce if isinstance(gce, list) else [gce]):              # never stopped without them); greedy text is unchanged
        if isinstance(e, int) and e not in eos:
            eos.append(e)
    if not tok.chat_template or FMT == "llama3":
        print("using the plain Llama-3 format (base is Llama-3.1)", flush=True)
        eot = tok.convert_tokens_to_ids("<|eot_id|>")
        if isinstance(eot, int) and eot >= 0:
            eos.append(eot)

    ALPACA = ("Below is an instruction that describes a task, paired with an input that provides further context. "
              "Write a response that appropriately completes the request." + chr(10) * 2 +
              "### Instruction:" + chr(10) + "{s}" + chr(10) * 2 + "### Input:" + chr(10) + "{u}" + chr(10) * 2 + "### Response:" + chr(10))

    def prompt(it):
        if FMT == "alpaca":
            return (tok.bos_token or "") + ALPACA.format(s=it["system"], u=it["user"])
        if not tok.chat_template or FMT == "llama3":
            return LLAMA3.format(s=it["system"], u=it["user"])
        if FMT == "tools":
            msgs = [{"role": "system", "content": it["system_native"]}, {"role": "user", "content": it["user"]}]
            return tok.apply_chat_template(msgs, tools=it["tools"], tokenize=False, add_generation_prompt=True, enable_thinking=False)
        msgs = [{"role": "system", "content": it["system"]}, {"role": "user", "content": it["user"]}]
        try:
            return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=(FMT == "think"))
        except Exception:
            msgs = [{"role": "user", "content": it["system"] + "\n\n" + it["user"]}]
            return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)

    ps = sorted(((it, prompt(it)) for it in todo), key=lambda x: len(x[1]))
    print("prompt0:", ps[0][1][-300:], flush=True)
    with open(out_path, "a", encoding="utf-8") as f:
        for b in range(0, len(ps), bs):
            if time.time() - t0 > budget * 60:
                print(f"!! budget hit for {mid} at {b}", flush=True)
                break
            batch = ps[b:b + bs]
            enc = tok([p for _, p in batch], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda:0")
            tb = time.time()
            with torch.no_grad():
                gen = model.generate(**enc, max_new_tokens=MAX_NEW, **GEN, pad_token_id=tok.pad_token_id, eos_token_id=eos)
            texts = tok.batch_decode(gen[:, enc["input_ids"].shape[1]:], skip_special_tokens=(FMT != "tools"))   # native calls (Gemma 4) use special tokens
            for (it, _), txt in zip(batch, texts):
                f.write(json.dumps({"id": it["id"], "model": mid, "dtype": dtype, "out": txt, **({"fmt": FMT} if FMT != "chat" else {})}, ensure_ascii=False) + "\n")
            f.flush()
            if b == 0:
                print("sample:", texts[0][:200], flush=True)
            print(f"{mid} {b+len(batch)}/{len(ps)} batch {time.time()-tb:.1f}s", flush=True)
    log.write(f"{mid}\t{dtype}\t{time.time()-t0:.0f}s\n")
except Exception:
    traceback.print_exc()
    log.write(f"{mid}\tFAILED\t{traceback.format_exc()[-600:]}\n")
log.close()
'''
worker_path = f"{OUT}/worker.py"
open(worker_path, "w", encoding="utf-8").write(WORKER)

for entry in MODELS:
    mid, dtype, bs = entry[:3]
    budget = entry[3] if len(entry) > 3 else BUDGET_MIN
    skip = entry[4] if len(entry) > 4 else []
    fmt = entry[5] if len(entry) > 5 else "chat"
    print(f"#### starting {mid} ({fmt})", flush=True)
    subprocess.run([sys.executable, worker_path, mid, dtype, str(bs), str(budget), items_path, OUT, json.dumps(skip), fmt])
    subprocess.run("rm -rf ~/.cache/huggingface/hub/models--*", shell=True)

os.remove(items_path)
print("ALL DONE", flush=True)
