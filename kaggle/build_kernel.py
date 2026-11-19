"""Build a self-contained Kaggle script kernel from an items JSONL file.

usage: python kaggle/build_kernel.py data/killtest.jsonl stl-killtest
then:  kaggle kernels push -p kaggle/build/stl-killtest --accelerator NvidiaTeslaT4
"""
import base64, gzip, json, os, sys
OWNER = os.environ["KAGGLE_OWNER"]

src, slug = sys.argv[1], sys.argv[2]
models = [
    ["Qwen/Qwen3-8B", "fp16", 24],
    ["large-traversaal/Alif-1.0-8B-Instruct", "fp16", 24],
    ["Qwen/Qwen3.5-9B", "fp16", 16],
    ["google/gemma-4-12B-it", "bf16", 12],
]
if len(sys.argv) > 3:   # JSON text, or a path to a JSON file (long skip lists exceed the Windows command-line limit)
    arg = sys.argv[3]
    models = json.load(open(arg, encoding="utf-8")) if os.path.isfile(arg) else json.loads(arg)
budget = 45

raw = open(src, "rb").read()
DATASET = os.environ.get("STL_DATASET", "")  # "owner/slug": read items from an attached dataset instead of embedding
b64 = "" if DATASET else base64.b64encode(gzip.compress(raw, 9)).decode()
here = os.path.dirname(os.path.abspath(__file__))
code = open(os.path.join(here, "runner.py"), encoding="utf-8").read()
code = code.replace("__ITEMS__", b64).replace("__MODELS__", json.dumps(models)).replace("__BUDGET__", str(budget))
out = os.path.join(here, "build", slug)
os.makedirs(out, exist_ok=True)
open(os.path.join(out, "run.py"), "w", encoding="utf-8").write(code)
meta = {
    "id": f"{OWNER}/{slug}",
    "title": slug,
    "code_file": "run.py",
    "language": "python",
    "kernel_type": "script",
    "is_private": True,
    "enable_gpu": True,
    "enable_tpu": False,
    "enable_internet": True,
    "dataset_sources": [DATASET] if DATASET else [],
    "kernel_sources": [],
    "competition_sources": [],
    "model_sources": [],
}
json.dump(meta, open(os.path.join(out, "kernel-metadata.json"), "w"), indent=2)
print(f"built {out}: {len(code)/1024:.0f} KB, {len(models)} models")
