"""Build the QLoRA Kaggle kernel (kaggle/qlora_runner.py with the training and evaluation items embedded).

usage: KAGGLE_OWNER=<owner> python kaggle/build_qlora.py <slug> [train_budget_min] [eval_budget_min] [urhi|all]
then:  kaggle kernels push -p kaggle/build/<slug> --accelerator NvidiaTeslaT4
Inputs: data/v1/qlora/train_urhi.jsonl and kaggle/build/specs/qlora_eval_items.jsonl (tools/make_qlora_data.py).
"""
import base64, gzip, json, os, sys

OWNER = os.environ["KAGGLE_OWNER"]
slug = sys.argv[1]
tb = sys.argv[2] if len(sys.argv) > 2 else "150"
eb = sys.argv[3] if len(sys.argv) > 3 else "180"
var = sys.argv[4] if len(sys.argv) > 4 else "urhi"
here = os.path.dirname(os.path.abspath(__file__))
pack = lambda p: base64.b64encode(gzip.compress(open(p, "rb").read(), 9)).decode()  # noqa: E731
code = open(os.path.join(here, "qlora_runner.py"), encoding="utf-8").read()
code = (code.replace("__TRAIN__", pack(f"data/v1/qlora/train_{var}.jsonl"))
            .replace("__EVAL__", pack("kaggle/build/specs/qlora_eval_items.jsonl"))
            .replace("__TBUDGET__", tb).replace("__EBUDGET__", eb)
            .replace("__TAG__", f"Qwen/Qwen3-8B+qlora-{var}").replace("__OUTNAME__", f"qlora_{var}"))
out = os.path.join(here, "build", slug)
os.makedirs(out, exist_ok=True)
open(os.path.join(out, "run.py"), "w", encoding="utf-8").write(code)
meta = {"id": f"{OWNER}/{slug}", "title": slug, "code_file": "run.py", "language": "python", "kernel_type": "script",
        "is_private": True, "enable_gpu": True, "enable_tpu": False, "enable_internet": True,
        "dataset_sources": [], "kernel_sources": [], "competition_sources": [], "model_sources": []}
json.dump(meta, open(os.path.join(out, "kernel-metadata.json"), "w"), indent=2)
print(f"built {out}: {len(code)/1024:.0f} KB, variant {var} (train budget {tb} min, eval budget {eb} min)")
