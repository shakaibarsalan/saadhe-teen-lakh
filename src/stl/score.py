"""Score model outputs against gold and apply the week-1 kill rule.

usage: python -m stl.score data/killtest.jsonl results/raw/out_*.jsonl
Primary metric: the target argument has the right VALUE (format-lenient:
"1,75,000", "175000.0", "6:45 PM" all count if the value is right).
Strict metric: exact schema type/format as well.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from math import sqrt

_THINK = re.compile(r"<think>.*?</think>", re.S)


_GEMMA_CALL = re.compile(r"<\|tool_call>\s*call:([A-Za-z_][\w.-]*)\s*\{")
_GQ = '<|"|>'


def _gemma_value(t, i):
    """One value of Gemma 4's native call syntax at t[i]: <|"|>string<|"|>, {k:v,...}, [v,...] or a bare scalar."""
    if t.startswith(_GQ, i):
        j = t.find(_GQ, i + len(_GQ))
        if j == -1:
            raise ValueError("unclosed string")
        return t[i + len(_GQ):j], j + len(_GQ)
    if t[i] == "{":
        obj, i = {}, i + 1
        while True:
            while t[i] in " ,\n":
                i += 1
            if t[i] == "}":
                return obj, i + 1
            k = t.find(":", i)
            key = t[i:k].strip().strip('"')
            obj[key], i = _gemma_value(t, k + 1)
    if t[i] == "[":
        arr, i = [], i + 1
        while True:
            while t[i] in " ,\n":
                i += 1
            if t[i] == "]":
                return arr, i + 1
            v, i = _gemma_value(t, i)
            arr.append(v)
    j = i
    while j < len(t) and t[j] not in ",}]":
        j += 1
    raw = t[i:j].strip()
    low = raw.lower()
    if low in ("true", "false"):
        return low == "true", j
    if low in ("null", "none"):
        return None, j
    try:
        return (int(raw) if re.fullmatch(r"-?\d+", raw) else float(raw)), j
    except ValueError:
        return raw, j


def gemma_native_call(text: str):
    """Gemma 4's native tool call, '<|tool_call>call:send_money{amount:1000,recipient:<|"|>Bilal<|"|>}<tool_call|>',
    as {"name": ..., "arguments": {...}}; None if there is no such call or it does not parse."""
    m = _GEMMA_CALL.search(text or "")
    if not m:
        return None
    try:
        args, _ = _gemma_value(text, m.end() - 1)
    except (ValueError, IndexError):
        return None
    return {"name": m.group(1), "arguments": args}


_XML_FN = re.compile(r"<function=([^>\s]+)>(.*?)(?:</function>|$)", re.S)
_XML_PARAM = re.compile(r"<parameter=([^>\s]+)>\s*(.*?)\s*(?:</parameter>|(?=<parameter=)|$)", re.S)


def xml_native_call(text: str):
    """Qwen3.5's native tool call (the Qwen3-Coder XML format):
    '<tool_call>\\n<function=send_money>\\n<parameter=amount>\\n1000\\n</parameter>\\n</function>\\n</tool_call>'.
    Values are read like the official parser for an integer/string schema: JSON scalars (1000, 2.5, true) become numbers or
    booleans, anything else stays a string. None if there is no such call."""
    m = _XML_FN.search(text or "")
    if not m:
        return None
    args = {}
    for k, v in _XML_PARAM.findall(m.group(2)):
        try:
            val = json.loads(v)
            args[k] = val if isinstance(val, (int, float, bool)) or val is None else v
        except json.JSONDecodeError:
            args[k] = v
    return {"name": m.group(1), "arguments": args}


def extract_call(text: str):
    t = _THINK.sub("", text or "")
    g = gemma_native_call(t) or xml_native_call(t)
    if g:
        return g
    t = t.replace("```json", "```").strip()
    start = t.find("{")
    while start != -1:
        depth, instr, esc = 0, False, False
        for i in range(start, len(t)):
            c = t[i]
            if instr:
                esc = (c == "\\" and not esc)
                if c == '"' and not esc:
                    instr = False
                continue
            if c == '"':
                instr = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(t[start:i + 1])
                        if isinstance(obj, dict):
                            return obj
                    except json.JSONDecodeError:
                        break
                    break
        start = t.find("{", start + 1)
    return None


def _args(call):
    if not call:
        return {}
    a = call.get("arguments", call.get("parameters", {}))
    if isinstance(a, str):
        try:
            a = json.loads(a)
        except json.JSONDecodeError:
            a = {}
    return a if isinstance(a, dict) else {}


def num_value(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = re.sub(r"(?i)rs\.?|pkr|inr|rupees?|[,\s_]", "", v)
        try:
            return float(s)
        except ValueError:
            return None
    return None


def time_value(v):
    if not isinstance(v, str):
        return None
    m = re.match(r"^\s*(\d{1,2}):(\d{2})(?::\d{2})?\s*([AaPp]\.?[Mm]\.?)?\s*$", v)
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    if m.group(3):
        pm = m.group(3)[0].lower() == "p"
        h = (h % 12) + (12 if pm else 0)
    return f"{h:02d}:{mi:02d}"


def date_value(v):
    if not isinstance(v, str):
        return None
    m = re.match(r"^\s*(\d{4})-(\d{1,2})-(\d{1,2})", v)
    return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else None


def score_one(item, out_text):
    call = extract_call(out_text)
    args = _args(call)
    f = item["target_field"]
    gold = item["gold"]["arguments"][f]
    pred = args.get(f)
    if f in ("amount", "count"):
        pv = num_value(pred)
        ok = pv is not None and abs(pv - gold) < 1e-6
        strict = isinstance(pred, int) and not isinstance(pred, bool) and pred == gold
    elif f == "time":
        ok = time_value(pred) == gold
        strict = pred == gold
    else:
        ok = date_value(pred) == gold
        strict = pred == gold
    return {
        "valid_json": call is not None,
        "tool_ok": bool(call) and call.get("name") == item["gold"]["name"],
        "value_ok": bool(ok),
        "strict_ok": bool(strict),
        "pred": pred,
    }


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def main(items_path, out_paths):
    items = {json.loads(l)["id"]: json.loads(l) for l in open(items_path, encoding="utf-8")}
    rows = []
    for p in out_paths:
        for line in open(p, encoding="utf-8"):
            o = json.loads(line)
            it = items.get(o["id"])
            if not it:
                continue
            s = score_one(it, o["out"])
            rows.append({"model": o["model"], "id": o["id"], "category": it["category"],
                         "script": it["script"], "gold": it["gold"]["arguments"][it["target_field"]],
                         "meta": it["meta"], **s})
    return rows


def summarize(rows):
    agg = defaultdict(lambda: [0, 0])
    for r in rows:
        for key in [(r["model"], r["category"], r["script"]), (r["model"], r["category"], "all"),
                    (r["model"], "ALL", r["script"])]:
            agg[key][0] += r["value_ok"]
            agg[key][1] += 1
    return agg


WORD_CATS = {"A4_frac_scale", "A1_irregular", "T2_frac_clock", "D1_deixis_tense"}
DIGIT_CATS = {"A0_digits", "T0_digits"}


def kill_decision(rows):
    by_model = defaultdict(list)
    for r in rows:
        by_model[r["model"]].append(r)
    lines, any_low, gaps, all_high = [], False, {}, True
    for m, rs in sorted(by_model.items()):
        valid = sum(r["valid_json"] for r in rs) / len(rs)
        if valid < 0.90:
            lines.append(f"{m}: valid JSON {valid:.1%} < 90% -> excluded from decision")
            continue
        cell = defaultdict(lambda: [0, 0])
        for r in rs:
            cell[(r["category"], r["script"])][0] += r["value_ok"]
            cell[(r["category"], r["script"])][1] += 1
        for (c, s), (k, n) in cell.items():
            if c in WORD_CATS:
                acc = k / n
                any_low |= acc < 0.85
                all_high &= acc >= 0.97
        w = [r["value_ok"] for r in rs if r["category"] in WORD_CATS]
        d = [r["value_ok"] for r in rs if r["category"] in DIGIT_CATS]
        gaps[m] = (sum(d) / len(d) - sum(w) / len(w)) if w and d else 0.0
        lines.append(f"{m}: valid JSON {valid:.1%}, word acc {sum(w)/len(w):.1%}, "
                     f"digit acc {sum(d)/len(d):.1%}, gap {gaps[m]*100:+.1f} pts")
    big_gap = sum(g >= 0.10 for g in gaps.values())
    if all_high and all(g <= 0.02 for g in gaps.values()):
        verdict = "KILL (all >=97% and gap <=2 pts)"
    elif any_low and big_gap >= 2:
        verdict = "GO (a cell <85% and gap >=10 pts for >=2 models)"
    else:
        verdict = "REPOSITION (focus on small / 4-bit / Roman / deixis)"
    return verdict, lines


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rows = main(sys.argv[1], sys.argv[2:])
    agg = summarize(rows)
    models = sorted({r["model"] for r in rows})
    cats = sorted({r["category"] for r in rows})
    for m in models:
        print(f"\n## {m}")
        print(f"{'category':18s} " + " ".join(f"{s:>14s}" for s in ("ur", "rom", "hi", "all")))
        for c in cats:
            cells = []
            for s in ("ur", "rom", "hi", "all"):
                k, n = agg[(m, c, s)]
                cells.append(f"{k/n:6.1%} ({k}/{n})" if n else "-")
            print(f"{c:18s} " + " ".join(f"{x:>14s}" for x in cells))
    verdict, lines = kill_decision(rows)
    print("\n" + "\n".join(lines))
    print("\nKILL-TEST VERDICT:", verdict)
