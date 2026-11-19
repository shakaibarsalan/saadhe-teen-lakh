# Saadhe Teen Lakh - Colab loop that closes the Drive output file after EVERY batch, so Google
# Drive syncs the results while the run is going (a file held open for hours may not upload).
# Same prompts, decoding (greedy, 128 new tokens, eos as the Kaggle worker) and output format as
# the notebook's cell 3. Run in the notebook after cells 1-2 with one line:
#   exec(open("/content/drive/MyDrive/Research Papers - Colab/stl_drive_safe.py").read())
# Resumable: skips ids already in the output file. Reuses `model`/`tok` if already loaded.
import json, os, time, gc, torch
from transformers import AutoTokenizer, AutoModelForCausalLM

SAFE_MODELS = [("google/gemma-4-E2B-it", 16)]
SAFE_MAX_NEW = 128
for _mid, _bs in SAFE_MODELS:
    _out = f"{OUT}/out_{_mid.replace('/', '__')}.jsonl"
    _done = set()
    if os.path.exists(_out):
        for _l in open(_out, encoding="utf-8"):
            try:
                _done.add(json.loads(_l)["id"])
            except Exception:
                pass
    _todo = [it for it in items if it["id"] not in _done]
    print(f"== {_mid}: {len(_done)} done, {len(_todo)} to go (drive-safe loop)", flush=True)
    if not _todo:
        continue
    if "model" not in globals() or getattr(globals().get("model"), "name_or_path", "") != _mid:
        tok = AutoTokenizer.from_pretrained(_mid); tok.padding_side = "left"
        if tok.pad_token is None:
            tok.pad_token = tok.eos_token
        try:
            model = AutoModelForCausalLM.from_pretrained(_mid, dtype=torch.bfloat16, device_map="cuda:0")
        except Exception:
            from transformers import AutoModelForImageTextToText
            model = AutoModelForImageTextToText.from_pretrained(_mid, dtype=torch.bfloat16, device_map="cuda:0")
        model.eval()
    else:
        print("reusing the loaded model", flush=True)

    def _prompt(it):
        msgs = [{"role": "system", "content": it["system"]}, {"role": "user", "content": it["user"]}]
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)

    _ps = sorted(((it, _prompt(it)) for it in _todo), key=lambda x: len(x[1]))
    _t0 = time.time()
    for _b in range(0, len(_ps), _bs):
        _batch = _ps[_b:_b + _bs]
        _enc = tok([p for _, p in _batch], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda:0")
        with torch.no_grad():
            _gen = model.generate(**_enc, max_new_tokens=SAFE_MAX_NEW, do_sample=False,
                                  pad_token_id=tok.pad_token_id, eos_token_id=[tok.eos_token_id])
        _texts = tok.batch_decode(_gen[:, _enc["input_ids"].shape[1]:], skip_special_tokens=True)
        with open(_out, "a", encoding="utf-8") as _f:   # open + close per batch -> Drive syncs it
            for (it, _), txt in zip(_batch, _texts):
                _f.write(json.dumps({"id": it["id"], "model": _mid, "dtype": "bf16-colab-t4", "out": txt}, ensure_ascii=False) + "\n")
            _f.flush(); os.fsync(_f.fileno())
        if (_b // _bs) % 10 == 0:
            print(f"{_mid} {len(_done) + _b + len(_batch)}/{len(items)} {time.time()-_t0:.0f}s", flush=True)
print("ALL DONE (drive-safe)", flush=True)
