"""Strict scores never use a repaired answer. Recovery only removes outer wrappers."""

import json
import math
import re

from .normalization import (
    ASCII,
    DIGITS,
    count_words,
    fold_digits,
    nfc,
    normalized,
    valid_script,
    whole_word,
)

CITY_ALIASES = {"bangalore": "bengaluru"}


def _canonical_city(value):
    name = normalized(value)
    return CITY_ALIASES.get(name, name)


def _unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate key {key!r}")
        obj[key] = value
    return obj


def _invalid(value):
    raise ValueError(f"invalid constant {value}")


def _finite(text):
    value = float(text)
    if not math.isfinite(value):
        _invalid(text)
    return value


def parse_object(raw, recover, operations):
    if not isinstance(raw, str):
        raise TypeError("expected text")
    text = raw
    if recover:
        text = raw.strip(" \t\r\n")
        if text.startswith("<think>"):
            thought, end, text = text[7:].partition("</think>")
            if not end or "<think>" in thought:
                raise ValueError("unbalanced think")
            operations.append("think")
            text = text.strip(" \t\r\n")
        fence = re.fullmatch(
            r"\x60{3}(?:json)?\s*(.*?)\s*\x60{3}", text, re.IGNORECASE | re.DOTALL
        )
        if fence:
            operations.append("fence")
            text = fence[1]
    obj = json.loads(
        text, object_pairs_hook=_unique, parse_constant=_invalid, parse_float=_finite
    )
    if not isinstance(obj, dict):
        raise TypeError("expected one object")
    return obj


def _items(obj, names):
    if set(obj) != {"order_id", "city", "delivery_slot", "items", "total_inr"}:
        raise ValueError("root keys")
    for key in ("order_id", "city", "delivery_slot"):
        if not isinstance(obj[key], str) or not obj[key].strip():
            raise ValueError(key + " type")
    if type(obj["total_inr"]) is not int:
        raise ValueError("total_inr type")
    if not isinstance(obj["items"], list):
        raise TypeError("items type")
    if normalized(obj["delivery_slot"]) not in ("morning", "afternoon", "evening"):
        raise ValueError("delivery_slot value")
    result = []
    seen = set()
    for i, item in enumerate(obj["items"]):
        if not isinstance(item, dict) or set(item) != {"name", "qty", "unit_price"}:
            raise ValueError(f"items[{i}] keys")
        if not isinstance(item["name"], str) or not item["name"].strip():
            raise ValueError(f"items[{i}] name")
        for key in ("qty", "unit_price"):
            if type(item[key]) is not int:
                raise ValueError(f"items[{i}] {key} type")
        name = normalized(item["name"])
        name = names.get(name, name)
        if name in seen:
            raise ValueError(f"duplicate product {name}")
        seen.add(name)
        result.append((name, item["qty"], item["unit_price"]))
    return result


def grade_state_output(raw, gold, aliases=None):
    """Aliases map spelling to canonical product, or product to a list of spellings."""
    names = {}
    for key, value in (aliases or {}).items():
        if isinstance(value, list):
            names.update({normalized(v): normalized(key) for v in value})
        else:
            names[normalized(key)] = normalized(value)
    expected = set(_items(gold, names))

    def grade(recover):
        result = {
            "json_valid": False,
            "schema_valid": False,
            "state_exact": False,
            "tool_total_exact": False,
            "mental_math_exact": False,
            "sorted_exact": False,
            "item_precision": 0.0,
            "item_recall": 0.0,
            "item_f1": 0.0,
            "item_exact": False,
            "parsed": None,
            "recovery": [],
            "reason": None,
        }
        try:
            obj = parse_object(raw, recover, result["recovery"])
            result.update(json_valid=True, parsed=obj)
            items = _items(obj, names)
        except (ValueError, TypeError, RecursionError) as exc:
            result["reason"] = str(exc)
            return result
        hits = len(set(items) & expected)
        n, m = len(items), len(expected)
        result.update(
            schema_valid=True,
            sorted_exact=items == sorted(items),
            item_precision=hits / n if n else float(not m),
            item_recall=hits / m if m else float(not n),
            item_f1=2 * hits / (n + m) if n + m else 1.0,
            item_exact=set(items) == expected,
        )
        for key in ("order_id", "city", "delivery_slot"):
            norm = _canonical_city if key == "city" else normalized
            if norm(obj[key]) != norm(gold[key]):
                result["reason"] = key
                return result
        if not result["item_exact"]:
            result["reason"] = "items"
            return result
        result.update(
            state_exact=True,
            tool_total_exact=sum(q * p for _, q, p in items) == gold["total_inr"],
            mental_math_exact=obj["total_inr"] == gold["total_inr"],
        )
        result["reason"] = next(
            (
                k
                for k in ("tool_total_exact", "mental_math_exact", "sorted_exact")
                if not result[k]
            ),
            None,
        )
        return result

    return {"strict": grade(False), "recovered": grade(True)}


def _units(raw, rules, recover, result):
    fmt = rules["format"]
    if fmt == "json_deva":
        obj = parse_object(raw, recover, result["recovery"])
        result["parsed"] = obj
        if set(obj) != {"title", "tips"} or not isinstance(obj["title"], str):
            raise ValueError("title or keys")
        tips = obj["tips"]
        if not isinstance(tips, list) or not all(isinstance(t, str) for t in tips):
            raise ValueError("tips type")
        return obj["title"], tips, len(tips) == rules["exact_tips"]
    lines = raw.strip().splitlines()
    bodies = []
    if fmt not in ("bullets", "numbered_lines"):
        raise ValueError("unknown format")
    bullets = fmt == "bullets"
    structure = len(lines) == rules["exact_bullets" if bullets else "exact_lines"]
    for i, line in enumerate(lines, 1):
        number = str(i)
        if not rules.get("ascii_digits_only"):
            number = f"(?:{i}|{str(i).translate(str.maketrans(ASCII, DIGITS))})"
        prefix = re.match("- " if bullets else number + r"\.\s+", line)
        if not prefix:
            structure = False
        bodies.append(line[prefix.end() :] if prefix else line)
    result["parsed"] = bodies
    return None, bodies, structure


def _instruction(raw, rules, recover):
    result = {
        "structural_ok": False,
        "script_lexical_ok": False,
        "facts_ok": False,
        "passed": False,
        "reason": None,
        "parsed": None,
        "recovery": [],
    }
    try:
        title, bodies, structure = _units(raw, rules, recover, result)
    except (ValueError, TypeError, RecursionError) as exc:
        result["reason"] = str(exc)
        return result
    units = ([title] if title is not None else []) + bodies
    lengths = [count_words(t) for t in bodies]
    total = sum(lengths)
    signatures = [
        tuple(re.findall(r"[\u0900-\u0963\u0972-\u097f0-9]+", fold_digits(t)))
        for t in bodies
    ]
    failures = {
        "format or count": not structure or not bodies,
        "empty title": title is not None and not title.strip(),
        "word count": not rules.get("min_words", 0)
        <= total
        <= rules.get("max_words", total),
        "short line": any(n < rules.get("min_words_per_line", 0) for n in lengths),
    }
    result["structural_ok"] = not any(failures.values())
    text = "\n".join(units)
    lexical = {
        "script": not all(map(valid_script, units)),
        "too few lexical words": any(n < 2 for n in lengths)
        or (title is not None and not count_words(title)),
        "duplicate line": len(set(signatures)) != len(bodies),
        "missing required word": bool(rules.get("required_word"))
        and not whole_word(text, rules["required_word"]),
        "forbidden word": bool(rules.get("forbidden_word"))
        and whole_word(text, rules["forbidden_word"]),
    }
    result["script_lexical_ok"] = not any(lexical.values())
    facts = [fold_digits(f) for f in rules.get("required_facts", [])]
    result["facts_ok"] = all(
        any(whole_word(fold_digits(u), f) for u in units) for f in facts
    )
    failures.update(lexical)
    failures["missing fact"] = not result["facts_ok"]
    result["reason"] = next((k for k, failed in failures.items() if failed), None)
    result["passed"] = result["reason"] is None
    return result


def grade_instruction_output(raw, rules):
    raw = raw if isinstance(raw, str) else ""
    strict = _instruction(nfc(raw), rules, False)
    recovered = _instruction(nfc(raw), rules, True)
    return {
        **strict,
        "strict": strict,
        "recovered": recovered,
        "pass_strict": strict["passed"],
        "pass_recovered": recovered["passed"],
    }
