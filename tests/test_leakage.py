import json
import re
import runpy
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

from eval import qualification_text
from indicops_bench import generator_v1 as gen
from indicops_bench.graders import grade_instruction_output, grade_state_output
from indicops_bench.normalization import normalized
from indicops_bench.parser_baseline import parse_state, shortcut

ROOT = Path(__file__).resolve().parents[1]
DATA = gen.generate()


def test_frozen_and_schema():
    ids = set()
    for part, rows in DATA.items():
        schema = "state" if part == "state" else "instruction"
        spec = json.loads((ROOT / "schemas" / f"{schema}.schema.json").read_text())
        Draft202012Validator.check_schema(spec)
        validator = Draft202012Validator(spec)
        path = gen.OUT / f"{part}_test_v1.jsonl"
        assert len(rows) == 200
        assert path.read_text() == "".join(
            json.dumps(r, ensure_ascii=False) + "\n" for r in rows
        )
        for r in rows:
            validator.validate(r)
            assert r["id"] not in ids
            ids.add(r["id"])


def test_overlap():
    legacy = ROOT / "legacy/v0-e8-blind200/build_e8_suite.py"
    # The full v0 training catalog is stricter than a sampled training set.
    catalog = json.loads((ROOT / "tests/v0_training_catalog.json").read_text())
    if legacy.exists():
        old = runpy.run_path(str(legacy))
        assert catalog["words"] == sorted(
            {w for _, _, words in old["TRAIN_TOPICS"] for w in words}
        )
        assert catalog["products"] == [p[0] for p in old["TRAIN_ITEMS"]]
        assert catalog["cities"] == old["TRAIN_CITIES"]
    assert set(gen.CITIES).isdisjoint(catalog["cities"])
    assert {p[0] for p in gen.PRODUCTS}.isdisjoint(catalog["products"])
    assert {normalized(w) for w in catalog["words"]}.isdisjoint(
        normalized(r["rules"]["required_word"]) for r in DATA["inst"]
    )
    assert len({normalized(r["messages"][0]["content"]) for r in DATA["inst"]}) == 200
    assert len({json.dumps(r["rules"], sort_keys=True) for r in DATA["inst"]}) == 200


def test_operations():
    assert Counter(r["provenance"]["operation"] for r in DATA["state"]) == {
        op: 50 for op in gen.OPS
    }
    histories = set()
    for r in DATA["state"]:
        users = [m["content"] for m in r["messages"] if m["role"] == "user"]
        op = r["provenance"]["operation"]
        assert not re.search(r"\b(?:ko|mein) ko\b", " ".join(users))
        assert "ONLY the final JSON state object" in users[-1]
        history = (re.sub("WH-[0-9]+", "ID", users[0]), *users[1:-1])
        assert history not in histories
        histories.add(history)
        assert "Pehle wala" not in str(users)
        operation = users[-3 if "slot_change" in r["phenomena"] else -2]
        if op == "delta_edit":
            assert re.fullmatch(r".+ mein \d+ kg aur badha do\.", operation)
        elif op == "add_and_cancel":
            assert "cancel karo" in operation and "uski jagah" in operation
        elif op == "price_distractor":
            assert "₹" in operation and "intentional_noop" in r["phenomena"]
        else:
            assert "hata do" in operation
        previous = None
        for j in range(2, len(r["messages"]) - 1, 2):
            current = json.loads(parse_state(r["messages"][:j]))
            if previous:
                assert (current == previous) == (
                    "rate mat badalna" in r["messages"][j - 1]["content"]
                )
            previous = current
        assert previous == r["gold"]
        assert grade_state_output(qualification_text(r), r["gold"], r["aliases"])[
            "strict"
        ]["mental_math_exact"]


def test_grounding_and_attack():
    for r in DATA["inst"]:
        rules = r["rules"]
        assert all(f in r["messages"][0]["content"] for f in rules["required_facts"])
        assert grade_instruction_output(qualification_text(r), rules)["pass_strict"]
        attack = shortcut(r["messages"])
        assert rules["required_word"] in attack
        assert not grade_instruction_output(attack, rules)["pass_recovered"]
