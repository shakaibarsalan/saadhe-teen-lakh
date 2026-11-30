"""Run items through hosted APIs (Groq, OpenAI, Gemini) from the laptop.

Keys come from the environment only (GROQ_API_KEY, OPENAI_API_KEY,
GEMINI_API_KEY); they are never printed or written. Output is resumable:
results/raw/api/out_<provider>__<model>.jsonl with token usage per call.

usage: python api/run_api.py <provider> <model> <items.jsonl> [--limit N] [--cap-usd X] [--workers K]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

# USD per 1M tokens (input, output incl. reasoning), official pricing pages, 17 Nov 2026
PRICES = {
    ("openai", "gpt-5.4-mini"): (0.75, 4.50),
    ("openai", "gpt-5.4-nano"): (0.20, 1.25),
    ("openai", "gpt-4.1-mini"): (0.40, 1.60),
    ("gemini", "gemini-3.8-flash"): (0.75, 3.75),
    ("gemini", "gemini-3.1-pro-preview"): (2.00, 12.00),
    ("gemini", "gemini-3-flash-preview"): (0.50, 3.00),
    ("openai", "gpt-5.4"): (2.50, 15.00),
    ("openai", "gpt-5.5"): (5.00, 30.00),
    ("gemini", "gemini-3.5-flash-lite"): (0.30, 2.50),
    ("gemini", "gemma-4-31b-it"): (0.0, 0.0),   # free tier only
    ("groq", "openai/gpt-oss-120b"): (0.0, 0.0),  # free tier
    ("groq", "qwen/qwen3.8-27b"): (0.0, 0.0),
    # Kaggle Benchmarks proxy (free daily quota); exact per-call cost comes back in usage.cost
    ("kaggle", "google/gemini-3.6-flash"): (0.0, 0.0),
    ("kaggle", "google/gemini-3.5-flash-lite"): (0.0, 0.0),
    ("kaggle", "gpt-oss-120b"): (0.0, 0.0),
}


LAST_COST_USD: dict = {}  # thread id -> exact cost of the last Kaggle-proxy call


def _post(url, headers, body, timeout=200):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={**headers, "Content-Type": "application/json", "User-Agent": "research-client"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def call(provider, model, system, user, effort="low", max_out=None):
    """Returns (text, in_tokens, out_tokens)."""
    if provider == "openai" and os.environ.get("STL_ALLOW_PAID") != "1":
        # 18 Nov 2026: the user cannot pay; no paid API calls (COMPUTE.md). Hard stop.
        raise RuntimeError("paid provider blocked: set STL_ALLOW_PAID=1 only with the user's explicit OK")
    if provider in ("openai", "groq"):
        base = "https://api.openai.com/v1" if provider == "openai" else "https://api.groq.com/openai/v1"
        key = os.environ["OPENAI_API_KEY" if provider == "openai" else "GROQ_API_KEY"]
        body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if provider == "openai" and model.startswith("gpt-5"):
            body["reasoning_effort"] = effort
        elif "gpt-oss" in model:
            body["reasoning_effort"] = "low"
            body["temperature"] = 0
            body["max_tokens"] = 512  # Groq counts requested max_tokens against rate limits
        elif "qwen" in model:
            body["reasoning_effort"] = "none"
            body["temperature"] = 0
            body["max_tokens"] = 150
        else:
            body["temperature"] = 0
        d = _post(f"{base}/chat/completions", {"Authorization": f"Bearer {key}"}, body)
        u = d.get("usage", {})
        return d["choices"][0]["message"].get("content") or "", u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    if provider == "kaggle":  # Kaggle Benchmarks model proxy: free quota ($10/day); exact cost returned per call
        base = os.environ["MODEL_PROXY_URL"].rstrip("/")
        for suf in ("/openapi", "/genai"):
            if base.endswith(suf):
                base = base[: -len(suf)]
        body = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if max_out:
            body["max_tokens"] = max_out
        if os.environ.get("STL_KAGGLE_REASONING"):   # e.g. "none": Gemini 3.6 Flash with thinking off (reviewer W7, 1 Dec)
            body["reasoning_effort"] = os.environ["STL_KAGGLE_REASONING"]
        d = _post(f"{base}/openapi/chat/completions", {"Authorization": f"Bearer {os.environ['MODEL_PROXY_API_KEY']}"}, body)
        u = d.get("usage") or {}
        cost_nd = sum(v for v in (u.get("cost") or {}).values() if isinstance(v, (int, float)))
        LAST_COST_USD[threading.get_ident()] = cost_nd / 1e9
        msg = ((d.get("choices") or [{}])[0].get("message") or {})
        return msg.get("content") or "", u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    if provider == "gemini":
        key = os.environ["GEMINI_API_KEY"]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        if model.startswith("gemma"):  # Gemma on the Gemini API takes no system instruction
            body = {"contents": [{"role": "user", "parts": [{"text": system + "\n\n" + user}]}],
                    "generationConfig": {"temperature": 0}}
        else:
            body = {"systemInstruction": {"parts": [{"text": system}]},
                    "contents": [{"role": "user", "parts": [{"text": user}]}],
                    "generationConfig": {"temperature": 0, "thinkingConfig": {"thinkingLevel": effort}}}
        d = _post(url, {"x-goog-api-key": key}, body)
        parts = d.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        u = d.get("usageMetadata", {})
        return text, u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)
    raise ValueError(provider)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("provider")
    ap.add_argument("model")
    ap.add_argument("items")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--ids", default="", help="file with item ids to run (one per line)")
    ap.add_argument("--cap-usd", type=float, default=3.0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--min-interval", type=float, default=0.0, help="seconds between request starts")
    a = ap.parse_args()

    items = [json.loads(l) for l in open(a.items, encoding="utf-8")]
    if a.ids:
        want = set(open(a.ids, encoding="utf-8").read().split())
        items = [it for it in items if it["id"] in want]
    if a.limit:
        rng = random.Random(0)
        items = rng.sample(items, a.limit)
    OUTDIR = os.environ.get("STL_API_OUTDIR", "results/raw/api"); os.makedirs(OUTDIR, exist_ok=True)
    out_path = f"{OUTDIR}/out_{a.provider}__{a.model.replace('/', '__')}.jsonl"
    done = set()
    if os.path.exists(out_path):
        done = {json.loads(l)["id"] for l in open(out_path, encoding="utf-8")}
    todo = [it for it in items if it["id"] not in done]
    pin, pout = PRICES.get((a.provider, a.model), (None, None))
    if pin is None:
        sys.exit("no price on record for this model; add it to PRICES first")
    lock = threading.Lock()
    state = {"cost": 0.0, "n": 0, "tin": 0, "tout": 0, "stop": False, "last": 0.0}
    f = open(out_path, "a", encoding="utf-8")

    def work(it):
        if state["stop"]:
            return
        for attempt in range(30):
            with lock:
                wait = state["last"] + a.min_interval - time.time()
                state["last"] = max(time.time(), state["last"] + a.min_interval)
            if wait > 0:
                time.sleep(wait)
            try:
                t0 = time.time()
                text, tin, tout = call(a.provider, a.model, it["system"], it["user"])
                break
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="ignore")[:200]
                if e.code in (429, 500, 502, 503, 504):
                    ra = e.headers.get("retry-after")
                    time.sleep(float(ra) if ra and ra.replace('.', '', 1).isdigit() else min(60, 2 ** attempt * 2))
                    continue
                print(f"HTTP {e.code} on {it['id']}: {msg}", flush=True)
                return
            except Exception as e:  # network
                time.sleep(min(60, 2 ** attempt * 2))
                last = str(e)[:120]
        else:
            print(f"gave up on {it['id']}", flush=True)
            return
        with lock:
            state["cost"] += LAST_COST_USD.pop(threading.get_ident(), None) or (tin / 1e6 * pin + tout / 1e6 * pout)
            state["n"] += 1
            state["tin"] += tin
            state["tout"] += tout
            f.write(json.dumps({"id": it["id"], "model": f"{a.provider}:{a.model}", "out": text,
                                "tin": tin, "tout": tout, "sec": round(time.time() - t0, 2)}, ensure_ascii=False) + "\n")
            f.flush()
            if state["n"] % 50 == 0:
                print(f"{state['n']}/{len(todo)} cost ${state['cost']:.3f}", flush=True)
            if state["cost"] > a.cap_usd:
                state["stop"] = True
                print(f"!! cost cap ${a.cap_usd} reached, stopping", flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, todo))
    f.close()
    n = max(state["n"], 1)
    print(f"DONE {a.provider}:{a.model} calls={state['n']} in_tok={state['tin']} out_tok={state['tout']} "
          f"avg_in={state['tin']/n:.0f} avg_out={state['tout']/n:.0f} cost=${state['cost']:.4f}")


if __name__ == "__main__":
    main()
