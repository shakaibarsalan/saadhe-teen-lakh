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


def test_qwen35_xml_call():
    """Qwen3.5-9B in native mode (stl-r3-native, 3 Dec 2026) answers in the Qwen3-Coder XML format."""
    out = ('<tool_call>\n<function=book_tickets>\n<parameter=event>\nشو\n</parameter>\n<parameter=count>\n23\n</parameter>\n'
           '</function>\n</tool_call><|im_end|><|endoftext|><|endoftext|>')
    assert extract_call(out) == {"name": "book_tickets", "arguments": {"event": "شو", "count": 23}}
    out = ('<tool_call>\n<function=set_reminder>\n<parameter=date>\n2026-11-10\n</parameter>\n<parameter=time>\n18:45\n'
           '</parameter>\n<parameter=text>\nbank, jana\n</parameter>\n</function>\n</tool_call>')
    assert extract_call(out)["arguments"] == {"date": "2026-11-10", "time": "18:45", "text": "bank, jana"}
    # cut off before the closing tags (max new tokens): the parameters that are there still count
    assert extract_call("<tool_call>\n<function=send_money>\n<parameter=amount>\n875000\n")["arguments"] == {"amount": 875000}
    assert extract_call("Aapne date nahi batayi hai.<|im_end|>") is None
