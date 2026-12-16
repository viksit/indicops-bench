"""Resolve native stop IDs. Never carry IDs over from another model."""

import json
from pathlib import Path


def _ids(values):
    if values is None:
        return set()
    values = [values] if type(values) is int else values
    if not isinstance(values, (set, list, tuple, frozenset)) or any(
        type(x) is not int or x < 0 for x in values
    ):
        raise ValueError("invalid stop IDs")
    return set(values)


def resolve_stop_token_ids(tokenizer, model_path=None):
    sources = [tokenizer]
    if model_path:
        for file in ("config.json", "generation_config.json"):
            path = Path(model_path) / file
            if path.is_file():
                config = json.loads(path.read_text())
                sources.extend([config, config.get("text_config") or {}])
    ids = set()
    for source in sources:
        for key in ("eos_token_id", "eos_token_ids"):
            ids.update(
                _ids(
                    source.get(key)
                    if isinstance(source, dict)
                    else getattr(source, key, None)
                )
            )
    if not ids:
        raise ValueError("no native EOS IDs")
    return sorted(ids)


def verify_stop_policy(tokenizer, stop_token_ids, gold_texts):
    stops = _ids(stop_token_ids)
    if not stops:
        raise ValueError("empty stop policy")
    failed = []
    count = 0
    for count, text in enumerate(gold_texts, 1):
        tokens = tokenizer.encode(text, add_special_tokens=False)
        hits = stops.intersection(tokens)
        if hits or not tokens:
            failed.append((count, sorted(hits)))
        elif hasattr(tokenizer, "decode") and tokenizer.decode(tokens) != text:
            failed.append((count, "decode mismatch"))
    if not count or failed:
        raise ValueError(
            f"stop policy qualification: {count - len(failed)}/{count} survived, failures {failed}"
        )
    return {"survived": count, "total": count}
