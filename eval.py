"""Evaluate from a repository checkout. Optional model libraries load on demand."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

from indicops_bench import __version__, parser_baseline
from indicops_bench.graders import grade_instruction_output, grade_state_output
from indicops_bench.stopping import resolve_stop_token_ids, verify_stop_policy

ROOT = Path(__file__).resolve().parent
SPLITS = {
    "v1_synthetic": "data/synthetic",
    "natural60": "data/natural60",
    "v0_legacy": "legacy/v0-e8-blind200",
}


def digest(value):
    return sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def load_rows(split):
    rows = []
    for name, folder in SPLITS.items():
        if split not in ("all", name):
            continue
        base = ROOT / folder
        files = (
            [base / "natural60_state.jsonl", base / "natural60_inst.jsonl"]
            if name == "natural60"
            else [
                base
                / f"{part}_test_{'v1' if name == 'v1_synthetic' else 'blind200'}.jsonl"
                for part in ("state", "inst")
            ]
        )
        batch = [
            json.loads(line)
            for file in files
            for line in file.read_text(encoding="utf8").splitlines()
            if line.strip()
        ]
        expected = 60 if name == "natural60" else 400
        if len(batch) != expected or len({r["id"] for r in batch}) != expected:
            raise ValueError(
                f"{base}: need {expected} unique examples, found {len(batch)} rows"
            )
        rows.extend((name, r) for r in batch)
    return rows


def qualification_text(row):
    if "gold" in row:
        return json.dumps(row["gold"], ensure_ascii=False)
    # Part B has no unique answer. Exercise its format, facts and keywords.
    rules = row["rules"]
    word = rules.get("required_word", "सूचना")
    facts = " ".join(rules.get("required_facts", []))
    n = next(
        rules[k] for k in ("exact_lines", "exact_bullets", "exact_tips") if k in rules
    )
    verbs = ["लिखें", "देखें", "बताएँ", "पढ़ें", "समझें"]
    bodies = [f"{word} की पूरी जानकारी यहाँ {verbs[i % 5]}।" for i in range(n)]
    if facts:
        bodies[0] += " " + facts
    if rules["format"] == "json_deva":
        return json.dumps({"title": word, "tips": bodies}, ensure_ascii=False)
    return "\n".join(
        ("- " if rules["format"] == "bullets" else f"{i}. ") + s
        for i, s in enumerate(bodies, 1)
    )


def render(tokenizer, messages, no_thinking):
    kwargs = {"tokenize": False, "add_generation_prompt": True}
    if no_thinking:
        kwargs["enable_thinking"] = False
    prompt = tokenizer.apply_chat_template(messages, **kwargs)
    if no_thinking and prompt.rstrip().endswith("<think>"):
        raise ValueError("chat template left thinking enabled")
    return prompt


def local_outputs(args, rows, meta):
    path = Path(args.model).expanduser()
    if not path.is_dir():
        from huggingface_hub import snapshot_download

        path = Path(
            snapshot_download(
                args.model,
                ignore_patterns=["*.bin", "*.gguf", "*.pth"]
                if args.backend == "mlx"
                else None,
            )
        )
    config = json.loads((path / "config.json").read_text())
    mlx = args.backend == "mlx"
    mx = None
    if mlx:
        try:
            import mlx.core as mx
        except ImportError:
            mx = None
        import mlx_lm

        model, tok = mlx_lm.load(str(path), lazy=True)
    else:
        import transformers

        tok = transformers.AutoTokenizer.from_pretrained(path)
    ids = resolve_stop_token_ids(tok, path)
    if mlx:
        tok.eos_token_ids = set(ids)
        if set(tok.eos_token_ids) != set(ids):
            raise ValueError("failed to install stop policy")
    gate = verify_stop_policy(tok, ids, (qualification_text(r) for _, r in rows))
    context = (config.get("text_config") or config).get("max_position_embeddings")
    meta.update(
        stop_token_ids=ids,
        qualification=gate,
        gold_states=sum("gold" in r for _, r in rows),
        instruction_fixtures=sum("rules" in r for _, r in rows),
        context=context,
        backend_version=version("mlx-lm" if mlx else "transformers"),
        revision=path.name if path.parent.name == "snapshots" else None,
        model_path=str(path),
        config_hash=digest(config),
        quantization=config.get("quantization", config.get("quantization_config")),
    )
    if not mlx:
        model_class = (
            transformers.AutoModelForImageTextToText
            if "vision_config" in config
            else transformers.AutoModelForCausalLM
        )
        model = model_class.from_pretrained(path, torch_dtype="auto")
    for start in range(0, len(rows), args.batch_size):
        prompts = [
            render(tok, row["messages"], args.no_thinking)
            for _, row in rows[start : start + args.batch_size]
        ]
        encoded = [tok.encode(p, add_special_tokens=False) for p in prompts]
        if context and max(map(len, encoded)) + args.max_tokens > context:
            raise ValueError("prompt plus output budget exceeds context")
        if mlx:
            batch = mlx_lm.batch_generate(
                model,
                tok,
                prompts=encoded,
                max_tokens=args.max_tokens,
                return_token_ids=True,
                completion_batch_size=args.batch_size,
                prefill_batch_size=min(8, args.batch_size),
            )
            if mx is not None:
                mx.clear_cache()
            for prompt, tokens, raw in zip(
                prompts, batch.token_ids, batch.texts, strict=True
            ):
                yield {
                    "raw": raw,
                    "prompt_hash": digest(prompt),
                    "generated_tokens": len(tokens),
                    "finish_reason": "length"
                    if len(tokens) >= args.max_tokens
                    else "stop",
                }
        else:
            import torch

            for prompt, tokens in zip(prompts, encoded, strict=True):
                x = torch.tensor([tokens], device=model.device)
                result = model.generate(
                    input_ids=x,
                    attention_mask=torch.ones_like(x),
                    do_sample=False,
                    max_new_tokens=args.max_tokens,
                    eos_token_id=ids,
                    pad_token_id=ids[0],
                )
                answer = result[0, len(tokens) :].tolist()
                stopped = bool(answer and answer[-1] in ids)
                if stopped:
                    answer.pop()
                yield {
                    "raw": tok.decode(answer),
                    "prompt_hash": digest(prompt),
                    "generated_tokens": len(answer),
                    "finish_reason": "stop" if stopped else "length",
                }


def outputs(args, rows, meta):
    if args.backend in ("mlx", "hf"):
        yield from local_outputs(args, rows, meta)
        return
    if args.backend == "openai":
        from openai import OpenAI

        client = OpenAI()
    elif args.backend == "anthropic":
        from anthropic import Anthropic

        client = Anthropic()
    meta["backend_version"] = (
        __version__ if args.backend == "parser" else version(args.backend)
    )
    for _, row in rows:
        messages = row["messages"]
        info = {
            "prompt_hash": digest(messages),
            "generated_tokens": None,
            "finish_reason": "rule",
        }
        if args.backend == "parser":
            info["raw"] = (
                parser_baseline.parse_state
                if "gold" in row
                else parser_baseline.shortcut
            )(messages)
        elif args.backend == "openai":
            options = {"reasoning": {"effort": "none"}} if args.no_thinking else {}
            response = client.responses.create(
                model=args.model,
                input=messages,
                max_output_tokens=args.max_tokens,
                **options,
            )
            info.update(
                raw=response.output_text,
                generated_tokens=response.usage.output_tokens,
                finish_reason=response.incomplete_details.reason
                if response.incomplete_details
                else response.status,
                response_id=response.id,
                model=response.model,
            )
        else:
            options = {"thinking": {"type": "disabled"}} if args.no_thinking else {}
            if messages[0]["role"] == "system":
                options["system"] = messages[0]["content"]
                messages = messages[1:]
            response = client.messages.create(
                model=args.model,
                messages=messages,
                max_tokens=args.max_tokens,
                **options,
            )
            info.update(
                raw="".join(b.text for b in response.content if b.type == "text"),
                generated_tokens=response.usage.output_tokens,
                finish_reason=response.stop_reason,
                response_id=response.id,
                model=response.model,
            )
        yield info


def summarize(results):
    groups = defaultdict(list)
    for r in results:
        groups[r["split"] + "/" + r["task"]].append(r)
    summary = {}
    for name, group in groups.items():
        stats = {
            "count": len(group),
            "truncated": sum(
                r["finish_reason"] in {"length", "max_tokens", "max_output_tokens"}
                for r in group
            ),
        }
        for mode in ("strict", "recovered"):
            grades = [r["grade"][mode] for r in group]
            scores = {
                k: sum(g[k] for g in grades) / len(group)
                for k, v in grades[0].items()
                if isinstance(v, (bool, float))
            }
            if "state_exact" in scores:
                correct = sum(g["state_exact"] for g in grades)
                scores["conditional_arithmetic"] = (
                    sum(g["mental_math_exact"] for g in grades) / correct
                    if correct
                    else None
                )
            scores["reasons"] = dict(Counter(g["reason"] or "pass" for g in grades))
            stats[mode] = scores
        summary[name] = stats
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--backend",
        choices=["mlx", "openai", "anthropic", "hf", "parser"],
        required=True,
    )
    p.add_argument("--split", choices=[*SPLITS, "all"], default="v1_synthetic")
    p.add_argument("--model")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--max-tokens", type=int, default=512)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--no-thinking", action="store_true")
    args = p.parse_args()
    if args.out.resolve().is_relative_to(
        ROOT / "legacy"
    ) or args.out.resolve().is_relative_to(ROOT / "data"):
        p.error("save receipts outside benchmark data and legacy directories")
    if args.backend != "parser" and not args.model:
        p.error("--model required for model backends")
    if min(args.max_tokens, args.batch_size) < 1:
        p.error("token and batch limits must be positive")
    try:
        rows = load_rows(args.split)
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    meta = dict(
        vars(args), out=str(args.out), grader_version=__version__, python=sys.version
    )
    results = []
    for (split, row), answer in zip(rows, outputs(args, rows, meta), strict=True):
        state = "gold" in row
        raw = answer["raw"]
        grade = (
            grade_state_output(raw, row["gold"], row.get("aliases"))
            if state
            else grade_instruction_output(raw, row["rules"])
        )
        results.append(
            dict(
                id=row["id"],
                split=split,
                task="state" if state else "instruction",
                row_hash=digest(row),
                domain=row.get("domain"),
                phenomena=row.get("phenomena"),
                provenance=row.get("provenance"),
                reference=row["gold"] if state else row["rules"],
                aliases=row.get("aliases"),
                messages=row["messages"],
                grade=grade,
                **answer,
            )
        )
    summary = summarize(results)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(
            {"metadata": meta, "summary": summary, "results": results},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf8",
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
