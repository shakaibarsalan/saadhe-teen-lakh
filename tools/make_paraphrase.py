"""Prompt-paraphrase robustness set (reviewer W8): the 1,200 core word items of the frontier subset (A1, A4, T2, D1;
300 each) under three rewordings of the system prompt (same information, tools and output format). Ids get #p1..#p3.

usage: PYTHONPATH=src python3 tools/make_paraphrase.py  ->  data/v1/paraphrase/items_paraphrase.jsonl
"""
import datetime as dt
import gzip
import json
import sys

sys.path.insert(0, "src")
from stl import templates as T  # noqa: E402

P = {
    "p1": ("You are a voice assistant on a phone in Pakistan or India. The current date is {weekday}, {date}. "
           "These are the tools you can use; call exactly one:\n{tools}\n"
           'Reply to the user\'s request with nothing but a JSON object {{"name": "<tool name>", "arguments": {{...}}}}. '
           "Use plain integers for amounts and counts, YYYY-MM-DD for dates and 24-hour HH:MM for times."),
    "p2": ("Today's date: {date} ({weekday}).\nTools:\n{tools}\n"
           "You help a user in Pakistan or India by calling one tool. Output only the tool call as JSON: "
           '{{"name": "<tool name>", "arguments": {{...}}}}. Numbers as integers, dates as YYYY-MM-DD, '
           "times as HH:MM on a 24-hour clock. No other text."),
    "p3": ("Act as a phone assistant. Date today: {weekday} {date}. Pick exactly one of the following tools and fill in "
           "its arguments from the user's message:\n{tools}\n"
           'Answer with a single JSON object and nothing else, for example {{"name": "send_money", "arguments": '
           '{{"recipient": "Ali", "amount": 5000}}}}. Amounts and counts are integers; dates YYYY-MM-DD; times HH:MM (24-hour).'),
}
CORE = ("A1", "A4", "T2", "D1")
sub = set(open("data/v1/frontier_subset_ids.txt", encoding="utf-8").read().split())
tools = json.dumps(T.TOOLS, ensure_ascii=False)
out = []
for l in gzip.open("data/v1/items.jsonl.gz", "rt", encoding="utf-8"):
    it = json.loads(l)
    if it["id"] not in sub or it["id"][:2] not in CORE:
        continue
    ref = dt.date.fromisoformat(it["ref_date"])
    for k, tpl in P.items():
        out.append({**it, "id": f"{it['id']}#{k}", "system": tpl.format(weekday=ref.strftime("%A"), date=ref.isoformat(), tools=tools)})
with open("data/v1/paraphrase/items_paraphrase.jsonl", "w", encoding="utf-8") as f:
    for x in out:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")
print(len(out), "items;", out[0]["system"][:160])
