# QLoRA experiment for Saadhe Teen Lakh (built by kaggle/build_qlora.py).
# 1) Train one LoRA adapter on Qwen3-8B (4-bit NF4 base, fp16 compute, LoRA weights fp32; Gemma 4 E2B: bf16 compute) on generated items
#    (data/v1/qlora/train_urhi.jsonl: Urdu + Devanagari; train_all.jsonl: all three scripts); loss on the assistant tool call only; one epoch.
# 2) Merge the adapter into the fp16 model and answer the evaluation items exactly like kaggle/runner.py
#    (chat template, thinking disabled, greedy, at most 128 new tokens).
import base64, gzip, json, os, subprocess, sys

TRAIN_B64 = "__TRAIN__"
EVAL_B64 = "__EVAL__"
MID = "__MID__"   # Qwen/Qwen3-8B (main runs) or google/gemma-4-E2B-it (other model family)
TAG = "__TAG__"
OUTNAME = "__OUTNAME__"
TRAIN_BUDGET_MIN = __TBUDGET__
EVAL_BUDGET_MIN = __EBUDGET__
EVAL_BS = 16
SEED = __SEED__   # training seed (data order, LoRA init, dropout); 0 for the main runs

OUT = "/kaggle/working" if os.path.isdir("/kaggle") else os.path.abspath("kaggle/build/smoke_out")
os.makedirs(OUT, exist_ok=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U",
                "transformers==5.23.0", "accelerate", "peft", "bitsandbytes"], check=False)
train_path, eval_path = f"{OUT}/train.jsonl", f"{OUT}/eval_items.jsonl"
open(train_path, "wb").write(gzip.decompress(base64.b64decode(TRAIN_B64)))
open(eval_path, "wb").write(gzip.decompress(base64.b64decode(EVAL_B64)))

TRAIN = r'''
import json, math, os, random, sys, time, traceback
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import LoraConfig, get_peft_model

mid, train_path, OUT, budget, seed = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), int(sys.argv[5])
BS, ACC, LR, WARM = 4, 4, 2e-4, 10
random.seed(seed); torch.manual_seed(seed)
GEMMA = "gemma" in mid.lower()   # Gemma 4: bf16, turn token <turn|>, LoRA on the language model only
DT = torch.bfloat16 if GEMMA else torch.float16
t0 = time.time()
tok = AutoTokenizer.from_pretrained(mid)
rows = [json.loads(l) for l in open(train_path, encoding="utf-8")]
END = tok.convert_tokens_to_ids("<turn|>" if GEMMA else "<|im_end|>")

def encode(r):
    msgs = [{"role": "system", "content": r["system"]}, {"role": "user", "content": r["user"]}]
    p = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    pi = tok(p, add_special_tokens=False)["input_ids"]
    ti = tok(r["target"], add_special_tokens=False)["input_ids"] + [END]
    return pi, ti

data = [encode(r) for r in rows]
print("example prompt tail:", repr(tok.decode(data[0][0][-40:])), "| target:", repr(tok.decode(data[0][1])), flush=True)
lens = [len(p) + len(t) for p, t in data]
print(f"{len(data)} examples, mean {sum(lens)/len(lens):.0f} tokens, max {max(lens)}, total {sum(lens)}", flush=True)
order = sorted(range(len(data)), key=lambda i: lens[i])
batches = [order[i:i + BS] for i in range(0, len(order), BS)]
random.shuffle(batches)
steps = math.ceil(len(batches) / ACC)

bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=DT,
                         bnb_4bit_use_double_quant=True,
                         llm_int8_skip_modules=["vision_tower", "audio_tower", "embed_vision", "embed_audio", "lm_head"] if GEMMA else None)
model = AutoModelForCausalLM.from_pretrained(mid, quantization_config=bnb, dtype=DT, device_map={"": 0})
model.config.use_cache = False
model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
model.enable_input_require_grads()
cfg = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                 target_modules=r".*language_model.*\.(q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)" if GEMMA
                 else ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
model = get_peft_model(model, cfg)
for n, p in model.named_parameters():
    if p.requires_grad:
        p.data = p.data.float()
model.print_trainable_parameters()
print(f"loaded in {time.time()-t0:.0f}s; {steps} optimizer steps of {BS}x{ACC}", flush=True)
params = [p for p in model.parameters() if p.requires_grad]
opt = torch.optim.AdamW(params, lr=LR, weight_decay=0.0)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / WARM if s < WARM else 0.5 * (1 + math.cos(math.pi * (s - WARM) / max(1, steps - WARM))))
scaler = torch.amp.GradScaler("cuda", enabled=not GEMMA)
model.train()
use_keep = True
t1 = time.time(); run_loss = []; step = 0
for bi, b in enumerate(batches):
    if time.time() - t0 > budget * 60:
        print(f"!! train budget hit at batch {bi}/{len(batches)}", flush=True)
        break
    L = max(lens[i] for i in b)
    K = max(len(data[i][1]) for i in b) + 1
    ids = torch.full((len(b), L), tok.pad_token_id or 0, dtype=torch.long)
    lab = torch.full((len(b), L), -100, dtype=torch.long)
    att = torch.zeros((len(b), L), dtype=torch.long)
    for j, i in enumerate(b):   # left padding: the target tokens sit at the end of every row
        p, t = data[i]
        s = p + t
        ids[j, L - len(s):] = torch.tensor(s)
        att[j, L - len(s):] = 1
        lab[j, L - len(t):] = torch.tensor(t)
    pos = (att.cumsum(-1) - 1).clamp(min=0)
    ids, lab, att, pos = ids.cuda(), lab.cuda(), att.cuda(), pos.cuda()
    with torch.autocast("cuda", dtype=DT):
        if use_keep:
            try:
                logits = model(input_ids=ids, attention_mask=att, position_ids=pos, logits_to_keep=K).logits
            except TypeError:
                use_keep = False
        if not use_keep:
            logits = model(input_ids=ids, attention_mask=att, position_ids=pos).logits[:, -K:]
    # logits[:, k] (position L-K+k) predicts the token at position L-K+k+1
    loss = torch.nn.functional.cross_entropy(logits[:, :-1].float().reshape(-1, logits.size(-1)), lab[:, L - K + 1:].reshape(-1), ignore_index=-100)
    scaler.scale(loss / ACC).backward()
    run_loss.append(loss.item())
    if (bi + 1) % ACC == 0 or bi == len(batches) - 1:
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True); sched.step(); step += 1
        if step % 10 == 0 or step == 1:
            print(f"step {step}/{steps} loss {sum(run_loss)/len(run_loss):.4f} lr {sched.get_last_lr()[0]:.2e} "
                  f"{(time.time()-t1)/step:.1f}s/step mem {torch.cuda.max_memory_allocated()/2**30:.1f}GiB", flush=True)
            run_loss = []
model.save_pretrained(f"{OUT}/adapter")
open(f"{OUT}/run_log.txt", "a").write(f"train\t{step} steps\t{time.time()-t0:.0f}s\n")
print("TRAIN DONE", flush=True)
'''

EVAL = r'''
import json, os, sys, time, traceback
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel

mid, tag, adapter, items_path, OUT, bs, budget, outname = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], int(sys.argv[6]), float(sys.argv[7]), sys.argv[8]
t0 = time.time()
items = [json.loads(l) for l in open(items_path, encoding="utf-8")]
out_path = f"{OUT}/out_{outname}.jsonl"
done = {json.loads(l)["id"] for l in open(out_path, encoding="utf-8")} if os.path.exists(out_path) else set()
todo = [it for it in items if it["id"] not in done]
tok = AutoTokenizer.from_pretrained(mid)
tok.padding_side = "left"
ngpu = torch.cuda.device_count()
max_memory = {i: ("12GiB" if i == 0 else "13GiB") for i in range(ngpu)}
max_memory["cpu"] = "1GiB"
GEMMA = "gemma" in mid.lower()
model = AutoModelForCausalLM.from_pretrained(mid, dtype=torch.bfloat16 if GEMMA else torch.float16, device_map="auto", max_memory=max_memory)
model = PeftModel.from_pretrained(model, adapter).merge_and_unload()
model.eval()
print(f"== {tag} loaded + merged in {time.time()-t0:.0f}s on {sorted({str(p.device) for p in model.parameters()})}", flush=True)

def prompt(it):
    msgs = [{"role": "system", "content": it["system"]}, {"role": "user", "content": it["user"]}]
    return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)

ps = sorted(((it, prompt(it)) for it in todo), key=lambda x: len(x[1]))
with open(out_path, "a", encoding="utf-8") as f:
    for b in range(0, len(ps), bs):
        if time.time() - t0 > budget * 60:
            print(f"!! eval budget hit at {b}", flush=True)
            break
        batch = ps[b:b + bs]
        enc = tok([p for _, p in batch], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda:0")
        tb = time.time()
        with torch.no_grad():
            gen = model.generate(**enc, max_new_tokens=128, do_sample=False, pad_token_id=tok.pad_token_id, eos_token_id=[tok.eos_token_id] + ([tok.convert_tokens_to_ids("<turn|>")] if GEMMA else []))
        texts = tok.batch_decode(gen[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
        for (it, _), txt in zip(batch, texts):
            f.write(json.dumps({"id": it["id"], "model": tag, "dtype": ("bf16" if GEMMA else "fp16") + "+merged-qlora", "out": txt}, ensure_ascii=False) + "\n")
        f.flush()
        if b == 0:
            print("sample:", texts[0][:200], flush=True)
        if (b // bs) % 20 == 0:
            print(f"{b+len(batch)}/{len(ps)} batch {time.time()-tb:.1f}s", flush=True)
open(f"{OUT}/run_log.txt", "a").write(f"eval\t{tag}\t{time.time()-t0:.0f}s\n")
print("EVAL DONE", flush=True)
'''
open(f"{OUT}/train_worker.py", "w", encoding="utf-8").write(TRAIN)
open(f"{OUT}/eval_worker.py", "w", encoding="utf-8").write(EVAL)

print("#### training", flush=True)
r = subprocess.run([sys.executable, f"{OUT}/train_worker.py", MID, train_path, OUT, str(TRAIN_BUDGET_MIN), str(SEED)],
                   env={**os.environ, "CUDA_VISIBLE_DEVICES": "0"})
if r.returncode != 0 or not os.path.isdir(f"{OUT}/adapter"):
    print("TRAINING FAILED: no evaluation", flush=True)
    sys.exit(1)
print("#### evaluation", flush=True)
subprocess.run([sys.executable, f"{OUT}/eval_worker.py", MID, TAG, f"{OUT}/adapter", eval_path, OUT, str(EVAL_BS), str(EVAL_BUDGET_MIN), OUTNAME])
for p in (train_path, eval_path):
    os.remove(p)
subprocess.run("rm -rf ~/.cache/huggingface/hub/models--*", shell=True)
print("ALL DONE", flush=True)
