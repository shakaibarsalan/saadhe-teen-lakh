# Kaggle runner for Saadhe Teen Lakh. build_kernel.py pastes the items in
# below as ITEMS_B64 (gzip+base64 JSONL) and sets MODELS / BUDGET_MIN.
# Greedy decoding, prompt-based JSON tool calls, one output line per item.
import base64, gzip, json, os, subprocess, sys, time, traceback

ITEMS_B64 = "__ITEMS__"
MODELS = __MODELS__          # list of [hf_id, dtype, batch_size]
BUDGET_MIN = __BUDGET__      # per-model wall-clock cap (minutes)
MAX_NEW = 128

SMOKE = os.environ.get("STL_SMOKE") == "1"   # local CPU code-path test
OUT = "/kaggle/working" if os.path.isdir("/kaggle") else os.path.abspath("kaggle/build/smoke_out")
if not SMOKE:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U",
                    "transformers==5.23.0", "accelerate"], check=False)

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM

items = [json.loads(l) for l in gzip.decompress(base64.b64decode(ITEMS_B64)).decode("utf-8").splitlines()]
if SMOKE:
    items = items[:3] + items[300:303] + items[450:453]
    MODELS = [["HuggingFaceTB/SmolLM2-135M-Instruct", "fp32", 4]]
print("items", len(items), "gpus", torch.cuda.device_count(), torch.__version__, flush=True)
os.makedirs(OUT, exist_ok=True)
log = open(f"{OUT}/run_log.txt", "a")


def load(mid, dtype):
    dt = {"fp16": torch.float16, "bf16": torch.bfloat16, "fp32": torch.float32}[dtype]
    tok = AutoTokenizer.from_pretrained(mid)
    tok.padding_side = "left"
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    try:
        model = AutoModelForCausalLM.from_pretrained(mid, dtype=dt, device_map="auto")
    except Exception:
        from transformers import AutoModelForImageTextToText
        model = AutoModelForImageTextToText.from_pretrained(mid, dtype=dt, device_map="auto")
    model.eval()
    return tok, model


def prompt(tok, it):
    msgs = [{"role": "system", "content": it["system"]}, {"role": "user", "content": it["user"]}]
    try:
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    except Exception:
        msgs = [{"role": "user", "content": it["system"] + "\n\n" + it["user"]}]
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)


for mid, dtype, bs in MODELS:
    slug = mid.replace("/", "__")
    out_path = f"{OUT}/out_{slug}.jsonl"
    done = set()
    if os.path.exists(out_path):
        done = {json.loads(l)["id"] for l in open(out_path, encoding="utf-8")}
    todo = [it for it in items if it["id"] not in done]
    if not todo:
        continue
    t0 = time.time()
    try:
        tok, model = load(mid, dtype)
        print(f"== {mid} loaded in {time.time()-t0:.0f}s", flush=True)
        ps = [(it, prompt(tok, it)) for it in todo]
        ps.sort(key=lambda x: len(x[1]))
        with open(out_path, "a", encoding="utf-8") as f:
            for b in range(0, len(ps), bs):
                if time.time() - t0 > BUDGET_MIN * 60:
                    print(f"!! budget hit for {mid} at {b}", flush=True)
                    break
                batch = ps[b:b + bs]
                enc = tok([p for _, p in batch], return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
                tb = time.time()
                with torch.no_grad():
                    gen = model.generate(**enc, max_new_tokens=MAX_NEW, do_sample=False,
                                         pad_token_id=tok.pad_token_id)
                texts = tok.batch_decode(gen[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
                for (it, _), txt in zip(batch, texts):
                    f.write(json.dumps({"id": it["id"], "model": mid, "dtype": dtype, "out": txt},
                                       ensure_ascii=False) + "\n")
                f.flush()
                if b == 0:
                    print("sample:", texts[0][:200], flush=True)
                print(f"{mid} {b+len(batch)}/{len(ps)} batch {time.time()-tb:.1f}s", flush=True)
        log.write(f"{mid}\t{dtype}\t{time.time()-t0:.0f}s\n"); log.flush()
    except Exception:
        traceback.print_exc()
        log.write(f"{mid}\tFAILED\t{traceback.format_exc()[-500:]}\n"); log.flush()
    finally:
        try:
            del model
        except NameError:
            pass
        torch.cuda.empty_cache()
        if not SMOKE:
            subprocess.run("rm -rf ~/.cache/huggingface/hub/models--*", shell=True)

print("ALL DONE", flush=True)
