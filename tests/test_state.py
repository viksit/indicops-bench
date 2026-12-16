import copy
import json

import pytest

from indicops_bench.graders import grade_state_output

GOLD = {
    "order_id": "ABC-7",
    "city": "Kota",
    "delivery_slot": "morning",
    "items": [
        {"name": "bajra aata", "qty": 5, "unit_price": 10},
        {"name": "dal", "qty": 1, "unit_price": 20},
    ],
    "total_inr": 70,
}
RAW = json.dumps(GOLD)
FENCE = chr(96) * 3


@pytest.mark.parametrize(
    "wrapper", ["<think>{}</think>", "<think>calculation</think>", ""]
)
def test_wrappers(wrapper):
    result = grade_state_output(wrapper + FENCE + "json\n" + RAW + "\n" + FENCE, GOLD)
    assert not result["strict"]["json_valid"]
    assert result["recovered"]["mental_math_exact"]
    assert result["recovered"]["recovery"] == (["think"] if wrapper else []) + ["fence"]


@pytest.mark.parametrize(
    "raw",
    [
        "",
        RAW + RAW,
        "[" + RAW + "]",
        "hello " + RAW,
        RAW + " done",
        "<think>" + RAW,
        "<think>a<think>b</think>" + RAW,
        RAW.replace('"city":', '"city":"wrong","city":'),
        RAW.replace('"qty": 5', '"qty":4,"qty": 5'),
        RAW.replace("70", "NaN"),
        RAW.replace("70", "Infinity"),
        FENCE + RAW + FENCE + FENCE + RAW + FENCE,
    ],
)
def test_reject(raw):
    assert all(not x["json_valid"] for x in grade_state_output(raw, GOLD).values())


@pytest.mark.parametrize("key", ["total_inr", "unit_price", "qty"])
@pytest.mark.parametrize("bad", [True, False, 5.9, 70.9, 5.0, "5", "७०", None])
def test_integer(key, bad):
    obj = copy.deepcopy(GOLD)
    target = obj if key == "total_inr" else obj["items"][1 if bad is True else 0]
    target[key] = bad
    for grade in grade_state_output(json.dumps(obj), GOLD).values():
        assert (
            grade["json_valid"]
            and not grade["schema_valid"]
            and not grade["state_exact"]
        )


@pytest.mark.parametrize(
    "key",
    [
        "order_id",
        "city",
        "delivery_slot",
        "items",
        "total_inr",
        "name",
        "qty",
        "unit_price",
    ],
)
def test_exact_keys(key):
    obj = copy.deepcopy(GOLD)
    target = obj if key in obj else obj["items"][0]
    for extra in [True, False]:
        if extra:
            target["other"] = 1
        else:
            del target["other"], target[key]
        assert not grade_state_output(json.dumps(obj), GOLD)["strict"]["schema_valid"]


def test_items():
    obj = copy.deepcopy(GOLD)
    obj["items"].reverse()
    obj["items"][0]["name"] = "दाल"
    obj["items"][1]["name"] = " BAJRA   Aata "
    obj["city"] = "KOTA"
    obj["total_inr"] = 69
    grade = grade_state_output(
        " \n" + json.dumps(obj, sort_keys=True), GOLD, {"दाल": "dal"}
    )["strict"]
    assert grade["state_exact"] and grade["tool_total_exact"] and grade["item_f1"] == 1
    assert not grade["mental_math_exact"] and not grade["sorted_exact"]
    obj["items"][1]["name"] = "dal"
    assert not grade_state_output(json.dumps(obj), GOLD, {"dal": ["दाल"]})["strict"][
        "schema_valid"
    ]


def test_tiers():
    grade = grade_state_output(RAW.replace('"qty": 5', '"qty": 6'), GOLD)["strict"]
    assert grade["item_f1"] == 0.5 and not any(
        grade[k] for k in ("state_exact", "mental_math_exact", "tool_total_exact")
    )
    inconsistent = dict(GOLD, total_inr=71)
    grade = grade_state_output(json.dumps(inconsistent), inconsistent)["strict"]
    assert grade["mental_math_exact"] and not grade["tool_total_exact"]
    grade = grade_state_output(RAW.replace("Kota", "Delhi"), GOLD)["strict"]
    assert (
        grade["item_f1"] == 1
        and grade["reason"] == "city"
        and not grade["mental_math_exact"]
    )


def test_reason():
    key = "x" * 300
    assert (
        key
        in grade_state_output('{"' + key + '":0,"' + key + '":1}', GOLD)["strict"][
            "reason"
        ]
    )


@pytest.mark.parametrize(
    "bad", [None, RAW.replace("70", "1e999"), RAW.replace("morning", "tomorrow")]
)
def test_bad_answers(bad):
    assert not grade_state_output(bad, GOLD)["strict"]["schema_valid"]


def test_city_aliases():
    gold = dict(GOLD, city="Bengaluru")
    bangalore_out = json.dumps(dict(GOLD, city="Bangalore"))
    bengaluru_out = json.dumps(dict(GOLD, city="Bengaluru"))
    assert grade_state_output(bangalore_out, gold)["strict"]["state_exact"]
    assert grade_state_output(bengaluru_out, dict(GOLD, city="Bangalore"))["strict"][
        "state_exact"
    ]
