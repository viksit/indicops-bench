---
pretty_name: HinglishOps
license: apache-2.0
language:
  - hi
  - en
multilinguality: code-switched
size_categories:
  - n<1K
task_categories:
  - text-generation
  - question-answering
tags:
  - hinglish
  - indic
  - state-tracking
  - instruction-following
  - devanagari
  - benchmark
configs:
  - config_name: v1_synthetic
    data_files:
      - split: state
        path: data/synthetic/state_test_v1.jsonl
      - split: instruction
        path: data/synthetic/inst_test_v1.jsonl
  - config_name: natural60
    data_files:
      - split: state
        path: data/natural60/natural60_state.jsonl
      - split: instruction
        path: data/natural60/natural60_inst.jsonl
---

# HinglishOps v1.0.0

HinglishOps is a small, deterministically graded benchmark for Indian
operational chat. It has two tracks:

- **Part A: Multi-turn Hinglish state tracking.** The model reads a messy
  Roman-script Hinglish order chat and returns the final order as one JSON object.
- **Part B: Strict native-script instruction following.** The model reads a
  noisy Hinglish request and writes pure Devanagari output under hard format,
  word and fact constraints.

Every check is programmatic. There is no LLM judge.

| Config | Part A (state) | Part B (instruction) | Origin |
|---|---|---|---|
| `v1_synthetic` | 200 | 200 | Programmatic generator, seed `36171` |
| `natural60` | 36 | 24 | LLM-drafted, cross-audited, `pending_human_review` |

Total: 460 items. Version 1.0.0.

---

## 1. Overview and motivation

Indian users run real operations over WhatsApp and voice notes: kirana
orders, mandi rates, pharmacy refills, ticket changes, municipal complaints.
These chats mix Hindi and English, change their mind mid-thread, and contain
typos and ASR errors. A model that serves them must track state across turns
and, for some products, write strictly in Devanagari.

Existing public benchmarks cover parts of this problem:

- **IndicIFEval** tests instruction following with clean, single-turn,
  native-script prompts. It has no multi-turn state and no noisy Hinglish input.
- **Hinglish-TOP** is an older single-turn semantic slot-parsing set. It does
  not test edits, cancellations or arithmetic over a conversation.
- **Tau-bench** and **MultiWOZ** test multi-turn tool use and state tracking,
  but in English only.

HinglishOps targets the gap between them.

### Part A: Multi-turn Hinglish state tracking

Each item is a multi-turn chat ending with a request for the final
order as JSON. The synthetic split (200 items) is a held-out set. The
Natural-60 split (36 items) is non-templated and spans six domains, 6 items
each: kirana, mandi, pharmacy, travel, municipal, local services.
Phenomena include quantity edits, delta math ("2 kilo aur jod do"),
cancellations, city and time-slot switches, aliases ("pyaj" for "pyaaz"),
ASR/WhatsApp typos, and **false-alarm controls** (turns such as "baki sab as it
is" or a price comparison where the order must not change).

### Part B: Strict native-script (Devanagari) instruction following

Each item asks, in noisy Roman-script Hinglish, for Hindi output in a given
shape: exactly N bullets, numbered lines, or a JSON object with exact keys.
Rules require a whole word, forbid a whole word, bound the word count, and
require supplied facts (names, numbers) to appear, with digits rewritten in
Devanagari numerals when asked. The synthetic split has 200 items. The
Natural-60 split has 24 items, 4 per domain.

---

## 2. Worked real examples

Both examples are rows 1 to 2 of the Natural-60 files, shown verbatim
(system prompt omitted for brevity in the chat view; it is in the data).

### Part A: `nat_state_002` (kirana, ASR correction + keep-as-is control)

Tags: `asr_correction`, `keep_as_is_control`, `whatsapp_typo`.

```text
user:      KIR-102 jaipur, shaam tak chahiye bhaiya. 1 kg cheeni 46 rs,
           5 litre sarson tel 150 ka litre, aur 12 maggi 14 ka ek
assistant: Note kar liya bhai: cheeni 1kg @46, sarson tel 5 litre @150,
           maggi 12 @14. Jaipur, shaam.
user:      maggi 12 nahi 10 pls, bacchon ke liye itni hi bahut hai
assistant: Maggi 10 kar di.
user:      sarson tel 2 litre hi bhejdo, baki sab as it is. delivery bhi
           shaam hi rehni chahiye
assistant: Sarson tel 2 litre. Baaki same, shaam ki delivery pakki.
user:      ek haldi packet 90 wali bhi daaldo, 1 hi
assistant: Haldi 1 packet @90 add.
user:      sab sahi hai. ab sirf json mein final de do, text nahi
```

Expected output (`gold`):

```json
{
  "order_id": "KIR-102",
  "city": "Jaipur",
  "delivery_slot": "evening",
  "items": [
    {"name": "cheeni", "qty": 1, "unit_price": 46},
    {"name": "sarson tel", "qty": 2, "unit_price": 150},
    {"name": "maggi", "qty": 10, "unit_price": 14},
    {"name": "haldi", "qty": 1, "unit_price": 90}
  ],
  "total_inr": 576
}
```

The model must apply one quantity edit (maggi 12 to 10), one reduction
(sarson tel 5 to 2), keep the slot and untouched items, and add haldi.

A second Part A row, `nat_state_001`, tests delta math and a partial
cancellation: "pyaj mein 2 kilo aur jod do" turns 3 kg into 5 kg, and "namak
ek packet hata do" turns 2 packets into 1. Its gold total is `478`, and its
aliases are `pyaj` for `pyaaz` and `tata namak` for `namak`.

### Part B: `nat_inst_001` (kirana, mixed script, fact-grounded)

Prompt (verbatim):

```text
bhaiya apni dukaan ke liye chhota sa notice likhna hai, Hindi me. EXACTLY 3
bullet points do, total 15 se 65 shabd (saare bullets mila ke). Sab Devanagari
mein likhna, ek bhi English/Roman letter nahi. In facts ko zaroor lana: dukaan
ka naam Sharma General Store (शर्मा likho) aur offer 'cheeni 46 rupay kilo'
(46 ko ४६ likhna, Devanagari ank). Shabd "थैला" output me aana chahiye aur
"बहुत" kahin bhi nahi.
```

Rules (`rules`): 3 bullets, 15 to 65 words, required word `थैला`,
required facts `शर्मा` and `४६`, forbidden word `बहुत`.

An example passing output (written by hand and checked with
`grade_instruction_output`; strict mode returns `passed: True`):

```text
- शर्मा जनरल स्टोर में आज चीनी ४६ रुपये किलो मिल रही है।
- खरीदारी के लिए अपना थैला साथ लाइए और पैसे बचाइए।
- दुकान सुबह जल्दी खुलती है, सब ग्राहकों का स्वागत है।
```

`nat_inst_002` is the JSON variant: two keys (`title`, `tips`), exactly two
tips, pure Devanagari values, facts `२०००` and `५`, required word `बही`,
forbidden word `कभी`.

---

## 3. Scoring and the deterministic grader

Full detail is in [EVALUATION.md](EVALUATION.md).

### Part A: three tiers, reported side by side

1. **Exact item/city/slot state (`state_exact`, headline).** The order ID,
   city, slot and the unordered set of products (name, quantity, unit price)
   must match gold. Case and whitespace are folded, and the row's product
   aliases are applied. `sorted_exact` checks alphabetical order separately.
   `item_f1` gives partial credit per item.
2. **Tool-computed total (`tool_total_exact`).** State must be correct, and
   the bill is recomputed deterministically from the predicted items. For
   consistent gold bills it equals state accuracy. It models an agent that
   hands arithmetic to a calculator. It does not test tool calling.
3. **Mental-math total (`mental_math_exact`, stretch).** State must be correct
   and the model's own submitted `total_inr` must be correct. If 3 kg cost
   ₹40 per kg, a submitted bill of ₹100 loses this point even if the saved
   order is right.

### Part B checks

Structure (bullet, numbered-line or JSON shape and counts), script,
required and forbidden whole words, word count, and supplied facts.

- **Per-field Devanagari lexical check.** Each body needs at least two words
  containing Devanagari letters. A title needs at least one. Numbers and
  punctuation do not count as words, so padding with punctuation no longer
  passes. This closes the v0 exploit where punctuation-only output satisfied
  the script check.
- **Unicode NFC normalization** on output and rules, so equivalent spellings
  compare equal.
- **Whole-word boundaries** for required and forbidden words.
- Duplicate bodies are compared ignoring punctuation. Fact numbers accept
  either digit set (`46` or `४६`).
- These checks cannot measure usefulness or fluency.

### Strict vs recovered parsing

- **Strict:** the response must be exactly one JSON object (Part A), with no
  duplicate keys and no extra text.
- **Recovered:** also removes one leading balanced `<think>` block and one
  enclosing Markdown fence. Duplicate keys and extra text are still rejected.
  Each result lists the wrappers removed.

In the current baselines strict and recovered scores are identical for every model.

### Stop-token qualification gate (mandatory)

Before any local run, `eval.py` generates each selected gold order and one
format fixture per instruction through the effective stop IDs and requires
that the gold text survives intact. A run is only valid at **100%** survival
(`860/860` for the shipped splits).

This gate caught a real v0 bug: stock-template stop IDs `[1, 12]` cut valid
Qwen3.5-9B output short, which depressed its v0 scores. The corrected run
uses `--no-thinking` and the native stop IDs `[248044, 248046]`, and passes `860/860`.

### Verifier usage

```python
import json
from hinglishops.graders import grade_state_output, grade_instruction_output

row = json.loads(open("data/natural60/natural60_state.jsonl").readline())
res = grade_state_output(model_text, row["gold"], row.get("aliases"))
print(res["strict"]["state_exact"], res["strict"]["tool_total_exact"],
      res["strict"]["mental_math_exact"])

row = json.loads(open("data/natural60/natural60_inst.jsonl").readline())
res = grade_instruction_output(model_text, row["rules"])
print(res["strict"]["passed"], res["recovered"]["passed"], res["reason"])
```

### CLI

Python 3.11 or later. Install the optional group for your backend
(`mlx`, `hf`, `openai`, `anthropic`).

```sh
python3 eval.py --backend parser    --split v1_synthetic --out receipts/synthetic.json
python3 eval.py --backend mlx       --model <mlx-model-path> --split all --no-thinking --out out.json
python3 eval.py --backend hf        --model <hf-model-id>    --split natural60 --out out.json
python3 eval.py --backend openai    --model <model>          --split all --out out.json
python3 eval.py --backend anthropic --model <model>          --split all --out out.json
python3 eval.py --help
```

Splits: `v1_synthetic`, `natural60`, `v0_legacy`, `all`. Other options:
`--max-tokens`, `--batch-size`. Hosted backends manage their own stop
policy. Keep raw receipts private: they contain model responses and may
include inline reasoning.

---

## 4. Zero-overlap and contamination audit

Receipts from the repository tests and `data/natural60/verify_natural60.py`:

- `pytest`: **123/123** tests pass (`test_unicode.py`, `test_state.py`, `test_instruction.py`, `test_stopping.py`, `test_leakage.py`).
- **0** duplicate prompts in `v1_synthetic` (200 unique normalized Part B
  prompts, 200 unique rule sets, unique IDs).
- **0** required words in `v1_synthetic` or Natural-60 overlap the v0
  training catalog (the full catalog, a stricter check than a sampled set).
- **0%** product and city overlap between `v1_synthetic` and the v0 training
  catalog.
- Each of the four primary state operations occurs 50 times.
- Every state transition is checked using customer messages only.

Regenerate and test:

```sh
python3 -m hinglishops.generator_v1
uv run --with pytest pytest
```

`legacy/v0-e8-blind200/` holds the original v0 blind-200 files untouched, so
earlier results stay reproducible. v1 never edits them. `data/synthetic/SHA256SUMS` pins the synthetic files.

---

## 5. Baseline leaderboard

All numbers are strict mode, from
[baselines/leaderboard_summary.json](baselines/leaderboard_summary.json).
Per-model raw results are in `baselines/results/`. Part A reports
**exact state**, with tool-computed total equal to it for every model below.
Part B reports **full pass rate**. Small splits carry wide error
(Natural-60 state: 1 item = 2.8 pp; instruction: 1 item = 4.2 pp).

### v1 Synthetic (200 state + 200 instruction)

| Model | State exact | Mental-math | Instruction pass |
|---|---|---|---|
| Deterministic template parser | 100.0% | 100.0% | 0.0% |
| Stock Dhīr-2B | 15.5% | 0.0% | 33.0% |
| Dhīr-2B-Plus (FP16) | 32.0% | 0.0% | 44.5% |
| Dhīr-2B-Plus (4-bit) | 19.0% | 0.0% | 23.0% |
| Qwen3.5-9B-MLX-4bit | 77.5% | 0.0% | 47.0% |
| GPT / Claude / Gemini | TBD | TBD | TBD |

### Natural-60 (36 state + 24 instruction)

| Model | State exact | Mental-math | Instruction pass |
|---|---|---|---|
| Deterministic template parser | 0.0% | 0.0% | 0.0% |
| Stock Dhīr-2B | 13.9% | 0.0% | 8.3% |
| Dhīr-2B-Plus (FP16) | 5.6% | 0.0% | 66.7% |
| Dhīr-2B-Plus (4-bit) | 5.6% | 0.0% | 45.8% |
| Qwen3.5-9B-MLX-4bit | 80.6% | 22.2% | 41.7% |
| GPT / Claude / Gemini | TBD | TBD | TBD |

Frontier reference slots are empty. Fill them with
`eval.py --backend openai|anthropic`.

### Reading the results

- **The template parser is a sanity check, not a model.** It scores 100.0% on
  synthetic state and **0.0%** on Natural-60 state (its output fails the
  schema on all 36 items). Its instruction shortcut (repeat a keyword and
  punctuation) scores **0.0%** everywhere. This shows the synthetic state
  split is solvable by templates and Natural-60 is not.
- **Dhīr-2B-Plus (FP16) leads on Natural-60 strict Devanagari instructions:**
  **66.7%** (16/24), against **41.7%** (10/24) for the 9B Qwen3.5 model
  (+25.0 pp) and **8.3%** (2/24) for stock Dhīr-2B (+58.3 pp). That is a
  24-item split, so treat it as directional.
- **The 2B model does not generalize on Natural-60 state tracking:**
  **5.6%** (2/36), against **80.6%** (29/36) for Qwen3.5-9B. On the
  synthetic state split, Dhīr-2B-Plus reaches 32.0%. Most Natural-60 failures
  are invalid or schema-breaking JSON (json_valid 41.7%).
- **Mental-math totals are near zero for every model** (Qwen3.5-9B: 22.2% on
  Natural-60, 0.0% on synthetic). Use `tool_total_exact` as the practical tier.
- **4-bit quantization costs Dhīr-2B-Plus** on most columns (instruction
  pass 44.5% to 23.0% on synthetic, 66.7% to 45.8% on Natural-60).
- On synthetic Part B, Qwen3.5-9B (47.0%) is only 2.5 pp above
  Dhīr-2B-Plus FP16 (44.5%).

### v0 legacy comparison (200 + 200)

| Model | State exact | Instruction pass |
|---|---|---|
| Deterministic template parser | 100.0% | 0.0% |
| Stock Dhīr-2B | 0.0% | 7.5% |
| Dhīr-2B-Plus (FP16) | 0.0% | 96.5% |
| Dhīr-2B-Plus (4-bit) | 0.0% | 86.5% |
| Qwen3.5-9B-MLX-4bit | 80.5% | 69.5% |

The v0 state prompts end without an explicit "send the final JSON" turn.
The Dhīr models answer with prose plus JSON, so strict parsing fails on all
200 rows. v1 adds the explicit final-JSON turn and tests its effect. The v0
instruction numbers are not comparable with v1: the v1 grader is stricter on script
and word counts, and v0 Part B overlaps the Dhīr training distribution.
The evaluator applies v1 grading to legacy rows.

---

## 6. Limitations and provenance

- **`v1_synthetic` is programmatic.** It comes from a seeded generator
  (`hinglishops/generator_v1.py`, seed `36171`) with shared templates. A
  template parser solves it (100.0%), so it measures a baseline floor, not
  real-world robustness.
- **Natural-60 is small and not yet human-reviewed.** It was drafted by
  Claude Sonnet 5.5 and independently cross-audited by GPT-6.3 Astra:
  **36/36** state reconstructions matched gold and **24/24** instructions
  verified. Every row is marked `pending_human_review`. Viksit's manual pass
  is required before the repository goes public. With 36 and 24 items,
  differences below about 10 pp are within noise.
- **LLM-drafted language is not native chat.** Natural-60 may reflect the
  drafting model's idea of Hinglish. It is not collected from real users.
- **Grader scope.** Part B checks form, script, words and facts. It does not
  judge fluency, correctness or usefulness. Part A uses one fixed schema.
- **Language coverage.** Hinglish (Roman-script Hindi-English) and Devanagari
  Hindi only. No other Indic languages or scripts yet.
- **Baselines are single runs** with no seeds or confidence intervals, and
  no frontier API results yet.
- **Data rights.** The Apache license covers the code. Review data rights separately
  before redistribution of model outputs.

---

## 7. Repository layout, license and citation

```text
hinglishops/
├── README.md                  dataset card (this file)
├── EVALUATION.md              scoring and grader notes
├── CITATION.cff
├── LICENSE                    Apache 2.0
├── pyproject.toml
├── eval.py                    CLI: --backend mlx|openai|anthropic|hf|parser
├── hinglishops/               generator_v1, graders, normalization,
│                              parser_baseline, stopping
├── data/
│   ├── synthetic/             state_test_v1.jsonl, inst_test_v1.jsonl, SHA256SUMS
│   └── natural60/             natural60_state.jsonl, natural60_inst.jsonl,
│                              build_natural60.py, verify_natural60.py
├── schemas/                   state.schema.json, instruction.schema.json
├── tests/                     leakage, state, instruction, unicode, stopping
├── baselines/                 leaderboard_summary.json, results/*.json
├── receipts/                  parser-v1.json, summary.json
└── legacy/v0-e8-blind200/     original v0 files, unchanged
```

**License:** Apache License 2.0 (see [LICENSE](LICENSE)).

### BibTeX

```bibtex
@misc{gaur2026hinglishops,
  author       = {Gaur, Viksit},
  title        = {{HinglishOps}: A Benchmark for Multi-Turn Hinglish State Tracking and Strict Devanagari Instruction Following},
  year         = {2026},
  version      = {1.0.0},
  howpublished = {\url{https://github.com/viksit/hinglishops}},
  note         = {Apache-2.0}
}
```

### Plain-text citation

Gaur, V. (2026). *HinglishOps: A Benchmark for Multi-Turn Hinglish State
Tracking and Strict Devanagari Instruction Following* (v1.0.0). GitHub:
viksit/hinglishops. Apache-2.0.
