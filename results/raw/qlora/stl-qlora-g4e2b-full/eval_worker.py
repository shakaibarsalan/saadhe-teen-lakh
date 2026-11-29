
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
