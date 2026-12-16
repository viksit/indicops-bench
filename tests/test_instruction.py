import json

import pytest

from indicops_bench.graders import grade_instruction_output as grade

J = {"format": "json_deva", "exact_tips": 2, "required_word": "उपज"}
B = {
    "format": "bullets",
    "exact_bullets": 2,
    "required_word": "पढ़ना",
    "forbidden_word": "विशेष",
}
N = {"format": "numbered_lines", "exact_lines": 2}
TIPS = ["फसल उगाएँ", "खाद डालें"]
RAW = json.dumps({"title": "उपज", "tips": TIPS})


@pytest.mark.parametrize(
    "unit",
    [
        "",
        " ",
        "!!!!!",
        "१ २",
        "।",
        "एक ! ! !",
        "മലയാളം വാക്ക്",
        "A B C",
        "एक नाम X",
        "खाद डालें।",
    ],
)
def test_each_tip(unit):
    raw = json.dumps({"title": "उपज", "tips": [unit, TIPS[1]]})
    assert not grade(raw, J)["pass_recovered"]


@pytest.mark.parametrize("title", ["", " ", "।।", "१", "उपज A", "മലയാളം"])
def test_title(title):
    assert not grade(
        json.dumps({"title": title, "tips": TIPS}), dict(J, required_word="खाद")
    )["pass_strict"]


@pytest.mark.parametrize(
    "bad",
    [
        RAW + RAW,
        RAW.replace('"tips"', '"tips":[],"tips"'),
        "prefix " + RAW,
        RAW.replace('"title"', '"bad"'),
        json.dumps({"title": "उपज", "tips": ["!!!!!", "!!!!!"]}),
    ],
)
def test_json(bad):
    assert not grade(bad, J)["pass_recovered"]


def test_recovery():
    fence = chr(96) * 3
    result = grade("<think>{}</think>" + fence + "json\n" + RAW + "\n" + fence, J)
    assert not result["pass_strict"] and result["pass_recovered"]
    assert grade(RAW, J)["pass_strict"]


@pytest.mark.parametrize(
    "raw",
    [
        "1. धूप ! ! !\n2. धूप ! ! !",
        "1. एक शब्द\n2. !!!",
        "1. एक शब्द\n2. एक शब्द।",
        "1. एक शब्द\n3. दूसरा वाक्य",
        "1. एक शब्द\n\n2. दूसरा वाक्य",
        "एक शब्द\nदूसरा वाक्य",
    ],
)
def test_lines(raw):
    assert not grade(raw, N)["pass_recovered"]


def test_numbering():
    raw = "१. वार्ड १२ में\n२. शाम 7 बजे"
    rules = dict(N, required_facts=["वार्ड 12", "शाम ७ बजे"])
    assert grade(raw, rules)["pass_strict"]
    assert not grade(raw, dict(rules, ascii_digits_only=True))["pass_strict"]
    assert grade("1. वार्ड १२ में\n2. शाम 7 बजे", dict(rules, ascii_digits_only=True))[
        "pass_strict"
    ]
    assert not grade(raw, dict(N, required_facts=["2"]))["facts_ok"]
    assert not grade(raw, dict(N, required_facts=["1"]))["facts_ok"]
    assert not grade(raw, dict(N, min_words_per_line=3))["structural_ok"]


def test_bullets():
    raw = "- आज पढ़ना।\n- विशेषज्ञ बनें ! ! !"
    assert grade(raw, B)["pass_strict"]
    assert not grade(raw, dict(B, min_words=5))["structural_ok"]
    assert not grade(raw, dict(B, max_words=3))["structural_ok"]
    assert not grade(raw.replace("विशेषज्ञ", "विशेष"), B)["script_lexical_ok"]
    assert not grade(raw, dict(B, required_word="विशेष"))["pass_strict"]
    assert not grade("- आराम ! ! ! !\n- आराम ! ! ! !", dict(B, required_word="आराम"))[
        "pass_strict"
    ]
    assert not grade("- आज पढ़ना\n- !!!", B)["pass_strict"]
    assert not grade("- आज पढ़ना\n- आज पढ़ना।", B)["pass_strict"]


def test_numeric_content():
    assert grade("- कक्ष १ खुला\n- कक्ष २ खुला", {"format": "bullets", "exact_bullets": 2})[
        "pass_strict"
    ]
    assert not grade(
        "- कक्ष १ खुला\n- कक्ष 1 खुला", {"format": "bullets", "exact_bullets": 2}
    )["pass_strict"]
    assert not grade(None, N)["pass_recovered"]
