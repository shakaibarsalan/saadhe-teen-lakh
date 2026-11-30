"""Why does Gemini 3.5 Flash-Lite recover 503/507 golds as a validation judge but score ~91% on word items as an
evaluated model? (round-0 reviewer, W2). Compare the two setups on the SAME items.

Judge setup (validation/judge.py): annotation prompt, free JSON with the value fields, thinking level HIGH.
Evaluation setup (api/run_api.py via the Kaggle Benchmarks proxy): the benchmark's tool-call prompt, default
(no) thinking; ~25-35 output tokens per answer.

usage: PYTHONPATH=src python3 tools/judge_vs_eval.py  ->  results/v1/judge_vs_eval.md (+ .json)
"""
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, "src")
from stl.score import score_one, num_value, time_value, date_value, wilson  # noqa: E402

items = {json.loads(l)["id"]: json.loads(l) for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8")}
judge = {}
for l in open("validation/judge/items__gemini-3.5-flash-lite.jsonl", encoding="utf-8"):
    r = json.loads(l)
    judge[r["key"]] = r          # last line per key wins (re-judged items after generator fixes)
ev = {json.loads(l)["id"]: json.loads(l) for l in open("results/raw/api/out_kaggle__google__gemini-3.5-flash-lite.jsonl", encoding="utf-8")}


def judge_ok(it, p):
    f = it["target_field"]
    g = it["gold"]["arguments"][f]
    if not isinstance(p, dict):
        return False
    if f in ("amount", "count"):
        return num_value(p.get(f)) == g
    if f == "time":
        return time_value(p.get("time")) == g
    return date_value(p.get("date")) == g


rows = []
for k, r in judge.items():
    it = items.get(k)
    if it is None:
        continue
    j = judge_ok(it, r.get("parsed"))
    e = score_one(it, ev[k]["out"])["value_ok"] if k in ev else None
    rows.append({"id": k, "cat": it["category"][:2], "script": it["script"], "judge": j, "eval": e,
                 "judge_tout": r.get("tout"), "eval_tout": ev.get(k, {}).get("tout")})

both = [r for r in rows if r["eval"] is not None]
WORD = {"A1", "A2", "A3", "A4", "A5", "A6", "T1", "T2", "T3", "D1"}
out = {"n_judged": len(rows), "judge_ok": sum(r["judge"] for r in rows), "n_both": len(both),
       "on_shared_items": {"judge_ok": sum(r["judge"] for r in both), "eval_ok": sum(r["eval"] for r in both)},
       "shared_word_items": {}, "by_cat": {}, "tokens": {}}
w = [r for r in both if r["cat"] in WORD]
out["shared_word_items"] = {"n": len(w), "judge_ok": sum(r["judge"] for r in w), "eval_ok": sum(r["eval"] for r in w),
                            "eval_only_wrong": sum(r["judge"] and not r["eval"] for r in w),
                            "judge_only_wrong": sum(r["eval"] and not r["judge"] for r in w)}
by = defaultdict(list)
for r in both:
    by[r["cat"]].append(r)
for c in sorted(by):
    rs = by[c]
    out["by_cat"][c] = {"n": len(rs), "judge": round(100 * sum(r["judge"] for r in rs) / len(rs), 1),
                        "eval": round(100 * sum(r["eval"] for r in rs) / len(rs), 1)}
jt = [r["judge_tout"] for r in both if r["judge_tout"]]
et = [r["eval_tout"] for r in both if r["eval_tout"]]
out["tokens"] = {"judge_median_out_tokens": sorted(jt)[len(jt) // 2], "eval_median_out_tokens": sorted(et)[len(et) // 2]}

md = ["# Flash-Lite as judge vs. as evaluated model, same items", "",
      "Judge: annotation prompt, value fields in free JSON, thinking level high (validation/judge.py).",
      "Evaluated: the benchmark's tool-call prompt via the Kaggle Benchmarks proxy, default (no) thinking.", "",
      f"- Judged items: {out['n_judged']}; gold recovered by the judge: {out['judge_ok']}.",
      f"- Items in both (judge sample within the 3,900-item subset): {out['n_both']}; judge right {out['on_shared_items']['judge_ok']}, evaluated model right {out['on_shared_items']['eval_ok']}.",
      f"- Word items in both: {w and len(w)}; judge right {out['shared_word_items']['judge_ok']}, evaluated right {out['shared_word_items']['eval_ok']} "
      f"(wrong only when evaluated: {out['shared_word_items']['eval_only_wrong']}; wrong only as judge: {out['shared_word_items']['judge_only_wrong']}).",
      f"- Median output tokens per answer: judge {out['tokens']['judge_median_out_tokens']} (incl. thinking), evaluated {out['tokens']['eval_median_out_tokens']}.",
      "", "| category | n | judge % | evaluated % |", "|---|---|---|---|"]
md += [f"| {c} | {v['n']} | {v['judge']} | {v['eval']} |" for c, v in out["by_cat"].items()]
Path("results/v1/judge_vs_eval.md").write_text("\n".join(md) + "\n", encoding="utf-8")
Path("results/v1/judge_vs_eval.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
print("\n".join(md))
