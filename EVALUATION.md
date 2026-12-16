# IndicOps-Bench 1.0.0

Run these commands at the repository root with Python 3.11 or later.

```sh
python3 -m indicops_bench.generator_v1
uv run --with pytest pytest
python3 eval.py --backend parser --split v1_synthetic --out receipts/synthetic.json
```

The generator rewrites only the two synthetic test files. The fixed seed is 36171.
Each of the four primary operations occurs 50 times. The price comparison
explicitly leaves the order unchanged. A later slot change can still apply.
The tests compare products, cities and required words with the v0 training
catalog. They also check every state transition using only customer messages.

## How to read scores

Strict parsing requires one JSON object. Recovery can remove one leading
balanced `<think>` block and one enclosing Markdown fence. Both modes reject
duplicate keys and extra text. Each result lists the wrappers removed.

- `state_exact` checks the identifier, city, slot and unordered products.
  Each product includes its name, quantity and price. Both modes require
  an integer total. The grader folds case and whitespace and applies the
  row's product aliases. `sorted_exact` checks alphabetical order separately.
- `tool_total_exact` requires correct state and recomputes the bill from the
  prediction. It equals state accuracy for consistent gold bills. This
  calculation does not test whether a model can call a tool.
- `mental_math_exact` requires correct state and a correct submitted bill.
  For example, if 3 kg cost ₹40 per kg, a submitted bill of ₹100 loses this
  point even when the saved order is correct.
- Part B checks structure, script, words and supplied facts. NFC normalization
  gives equivalent spellings the same representation. Each body needs two
  words with Devanagari letters. A title needs one. Numbers and punctuation
  do not count as words. Duplicate bodies ignore punctuation. Numbers in facts
  accept either digit set. These checks cannot measure usefulness or fluency.

## Evaluation limits

The parser reads only customer turns. It uses known v1 and v0 templates.
It returns an empty object if it cannot recognize an opening order.
The instruction shortcut repeats a keyword and punctuation. Both are diagnostic
baselines. Report each split separately. The synthetic prompts share templates.
The local Natural-60 drafts await review. The legacy and Natural-60 files must
be present for `--split all`. The evaluator applies v1 grading to legacy rows.

Install the matching optional dependency group for a model backend.
Run `python3 eval.py --help` for the options. MLX batches prompts.
Hugging Face generates one answer at a time. Local runs qualify the effective
stop IDs against every selected gold order and one format fixture per
instruction before generation. Hosted services manage their own stop policies.
Provider options and chat templates can differ by model. Unsupported requests
can fail. Keep raw receipts private. They contain responses and may include
inline reasoning. The Apache license covers the code. Review data rights
separately before redistribution.
