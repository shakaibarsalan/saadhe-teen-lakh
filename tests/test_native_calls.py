"""Native tool-call formats seen in the smoke run of 2 Dec 2026 (results/raw/r3/stl-r3-smoke)."""
from stl.score import extract_call, gemma_native_call


def test_gemma4_native_call():
    out = '<|tool_call>call:send_money{amount:33000,recipient:<|"|>حمزہ<|"|>}<tool_call|><|tool_response><pad><pad>'
    assert extract_call(out) == {"name": "send_money", "arguments": {"amount": 33000, "recipient": "حمزہ"}}
    out = '<|tool_call>call:add_calendar_entry{date:<|"|>2026-11-10<|"|>,title:<|"|>बैंक, जाना<|"|>}<tool_call|>'
    assert extract_call(out)["arguments"] == {"date": "2026-11-10", "title": "बैंक, जाना"}


def test_gemma4_nested_and_scalars():
    out = '<|tool_call>call:f{a:[1,<|"|>x<|"|>],b:{c:true,d:2.5},e:null}<tool_call|>'
    assert gemma_native_call(out)["arguments"] == {"a": [1, "x"], "b": {"c": True, "d": 2.5}, "e": None}


def test_qwen_tags_and_refusal():
    out = '<tool_call>\n{"name": "send_money", "arguments": {"recipient": "Bilal", "amount": 98000}}\n</tool_call><|im_end|>'
    assert extract_call(out)["arguments"]["amount"] == 98000
    assert extract_call("I can't send money to a contact directly.<|im_end|><|endoftext|>") is None
    assert gemma_native_call('<|tool_call>call:f{a:<|"|>open') is None
