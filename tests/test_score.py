from stl.score import extract_call, score_one, time_value, num_value


def _item(field, gold, name="send_money"):
    return {"target_field": field, "gold": {"name": name, "arguments": {field: gold}}}


def test_extract_with_think_and_fence():
    t = '<think>hmm {"a":1}</think>\n```json\n{"name": "send_money", "arguments": {"recipient": "Ali", "amount": 175000}}\n```'
    assert extract_call(t)["arguments"]["amount"] == 175000


def test_lenient_amount():
    it = _item("amount", 175000)
    assert score_one(it, '{"name":"send_money","arguments":{"amount":"1,75,000"}}')["value_ok"]
    r = score_one(it, '{"name":"send_money","arguments":{"amount":"1,75,000"}}')
    assert not r["strict_ok"]
    assert not score_one(it, '{"name":"send_money","arguments":{"amount":200000}}')["value_ok"]


def test_time_formats():
    assert time_value("6:45 PM") == "18:45"
    assert time_value("18:45:00") == "18:45"
    assert time_value("12:30 AM") == "00:30"
    assert num_value("Rs. 2,50,000") == 250000


def test_garbage():
    r = score_one(_item("amount", 5), "I cannot do that")
    assert not r["valid_json"] and not r["value_ok"]
