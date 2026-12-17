---
pretty_name: IndicOps-Bench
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
  - indic
  - hinglish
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

# IndicOps-Bench (Hindi/Hinglish v1)

**IndicOps-Bench (Hindi/Hinglish v1)** is a small, deterministically graded benchmark for Indian
operational chat. **v1.0.0 ships the Hindi/Hinglish seed track** (460 items),
built to expand into **Tanglish, Banglish, Kanglish, Tenglish, Marathi-English,
and native Indic scripts** under the same deterministic harness. It has two
tracks:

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

- **`sarvamai/samvaad-bench-v2.1`** (Sarvam AI, Apache 2.0, Nov 2026): 338
  test examples across 13 Indian languages (including code-mixed Indian
  language + English) for customer-service voice agents. It evaluates
  next-turn action/tool selection (158 speech-only, 146 silent tool call,
  34 speech+tool, 33 workflow state transitions) with 620 deterministic checks
  plus 3,340 rubric instances. IndicOps-Bench differs by testing cumulative
  multi-turn Hinglish state reconstruction and cross-script pure-Devanagari
  constrained generation with 100% deterministic grading (zero rubric or LLM
  judge).
- **`krutrim-ai-labs/VoiceAgentBench`** (Ola Krutrim, arXiv:2510.07978, Feb
  2026): A speech + text tool-calling benchmark across 7 languages (`en`, `hi`,
  `bn`, `ta`, `te`, `ml`, `mr`) covering single, parallel, sequential, and
  multi-turn tool calls plus safety refusals under a custom Krutrim community
  license. IndicOps-Bench differs by focusing on Apache 2.0 text/WhatsApp
  Hinglish cumulative state tracking and pure-Devanagari constraints rather
  than speech-first tool calling.
- **`ai4bharat/IndicIFBench` & `ai4bharat/IndicIFEval`** (AI4Bharat, Dec
  2026): Single-turn verifiable instruction-following across 14 Indic
  languages (`IndicIFBench` has 3,822 native-speaker-reviewed prompts,
  including `hi_roman` romanized configs). IndicOps-Bench adds cross-script
  noisy Hinglish -> strict pure-Devanagari constraints alongside Part A
  multi-turn state tracking.
- **`Hinglish-TOP`**: An older single-turn semantic slot-parsing set; it does
  not test edits, cancellations, or arithmetic across a conversation.
- **`Tau-bench` & `MultiWOZ`**: Multi-turn tool-use and state-tracking
  benchmarks, but in English only.

IndicOps-Bench targets the gap between them, starting with the Hindi/Hinglish
seed track and designed to extend cleanly across Tanglish, Banglish, Kanglish,
Tenglish, Marathi-English, and native Indic scripts.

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

Strict and recovered scores are identical across all `v1_synthetic` and
`natural60` splits for the `Dhīr-2B`, `Dhīr-5B-A1.7B`, and `Qwen3.5` baselines;
`Qwen3.5-2B` only differs on `v0_legacy` state rows (where recovered parsing
removes `<think>` or fence wrappers for +4.0 pp BF16, `20.0%` to `24.0%`, and
+5.0 pp 4-bit, `6.0%` to `11.0%`). By contrast, `sarvam-m (4-bit, no-think)`
and `Krutrim-2-instruct (4-bit)` frequently wrap JSON outputs in Markdown
`` ```json `` fences, creating large strict-vs-recovered gaps on `natural60`
(`sarvam-m`: `5.6%` strict vs `83.3%` recovered state, `45.8%` vs `75.0%`
instruction; `Krutrim-2-instruct`: `0.0%` vs `22.2%` state, `29.2%` vs `37.5%`
instruction) and `v1_synthetic` instructions (`sarvam-m`: `59.0%` vs `91.5%`).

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
from indicops_bench.graders import grade_state_output, grade_instruction_output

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
python3 -m indicops_bench.generator_v1
uv run --with pytest pytest
```

`legacy/v0-e8-blind200/` holds the original v0 blind-200 files untouched, so
earlier results stay reproducible. v1 never edits them. `data/synthetic/SHA256SUMS` pins the synthetic files.

---

## 5. Baseline leaderboard

All headline numbers below use **recovered mode** (stripping one enclosing Markdown code fence such as `` ```json `` or a leading `<think>` block before grading), with **strict** (zero-wrapper raw output) shown right beside it whenever they differ. Source:
[baselines/leaderboard_summary.json](baselines/leaderboard_summary.json).
Per-model raw results are in `baselines/results/`. Part A reports
**exact state**, with tool-computed total equal to it for every model below.
Part B reports **full pass rate**. Small splits carry wide error
(Natural-60 state: 1 item = 2.8 pp; instruction: 1 item = 4.2 pp).

> **Arm A2 prompt clarification:** Specifying `total_inr (a single plain integer only, never write a math formula or expression)` eliminated formula-leak JSON crashes on state rows.
> `Dhīr-2B-Plus` Natural-60 JSON validity rose from ~44% to `86.1%`–`88.9%` (`13.9%` exact state for FP16/8-bit), and `Qwen3.5-2B` BF16 rose to `100.0%` JSON validity and `41.7%` exact state.

### v1 Synthetic (200 state + 200 instruction)

| Model | Size | State exact (Recovered / Strict) | Mental-math | Instruction pass (Recovered / Strict) |
|---|---|---|---|---|
| Deterministic template parser | — | 100.0% (200/200) | 100.0% (200/200) | 0.0% (0/200) |
| Stock Dhīr-2B | 4.07 GB | 15.0% (30/200) | 0.0% (0/200) | 33.0% (66/200) |
| Dhīr-2B-Plus (FP16) | 4.07 GB | 31.5% (63/200) | 0.0% (0/200) | 44.5% (89/200) |
| Dhīr-2B-Plus (8-bit) | 2.17 GB | 32.5% (65/200) | 0.0% (0/200) | 45.0% (90/200) |
| Dhīr-2B-Plus (4-bit mixed8) | 1.29 GB | 26.5% (53/200) | 0.0% (0/200) | 30.5% (61/200) |
| Dhīr-2B-Plus (4-bit) | 1.15 GB | 22.0% (44/200) | 0.0% (0/200) | 22.5% (45/200) |
| Qwen3.5-2B (BF16, no-think) | 4.45 GB | 15.0% (30/200) | 0.0% (0/200) | 53.5% (107/200) |
| Qwen3.5-2B (4-bit, no-think) | 1.75 GB | 12.5% (25/200) | 0.0% (0/200) | 30.5% (61/200) |
| Qwen3.5-9B (4-bit, no-think) | 5.98 GB | 75.0% (150/200) | 0.0% (0/200) | 47.0% (94/200) |
| Dhīr-5B-A1.7B (BF16) | 10.20 GB | 16.5% (33/200) | 0.0% (0/200) | 39.5% (79/200) |
| Dhīr-5B-A1.7B (8-bit) | 5.42 GB | 17.5% (35/200) | 0.0% (0/200) | 42.5% (85/200) |
| Dhīr-5B-A1.7B (4-bit) | 2.88 GB | 17.5% (35/200) | 0.0% (0/200) | 55.0% (110/200) |
| Krutrim-2-instruct (4-bit) | 6.91 GB | 50.0% (100/200) | 0.0% (0/200) | 17.5% (35/200) |
| sarvam-m (4-bit, no-think) | 13.28 GB | 69.5% (139/200) | 0.5% (1/200) | **91.5%** (183/200) / strict 59.0% |
| GPT / Claude / Gemini | — | TBD | TBD | TBD |

### Natural-60 (36 state + 24 instruction)

| Model | Size | State exact (Recovered / Strict) | Mental-math | Instruction pass (Recovered / Strict) |
|---|---|---|---|---|
| Deterministic template parser | — | 0.0% (0/36) | 0.0% (0/36) | 0.0% (0/24) |
| Stock Dhīr-2B | 4.07 GB | 8.3% (3/36) | 0.0% (0/36) | 8.3% (2/24) |
| Dhīr-2B-Plus (FP16) | 4.07 GB | 13.9% (5/36) | 0.0% (0/36) | 66.7% (16/24) |
| Dhīr-2B-Plus (8-bit) | 2.17 GB | 13.9% (5/36) | 0.0% (0/36) | 66.7% (16/24) |
| Dhīr-2B-Plus (4-bit mixed8) | 1.29 GB | 8.3% (3/36) | 0.0% (0/36) | 45.8% (11/24) |
| Dhīr-2B-Plus (4-bit) | 1.15 GB | 5.6% (2/36) | 0.0% (0/36) | 45.8% (11/24) |
| Qwen3.5-2B (BF16, no-think) | 4.45 GB | 41.7% (15/36) | 0.0% (0/36) | 8.3% (2/24) |
| Qwen3.5-2B (4-bit, no-think) | 1.75 GB | 27.8% (10/36) | 0.0% (0/36) | 4.2% (1/24) |
| Qwen3.5-9B (4-bit, no-think) | 5.98 GB | 80.6% (29/36) | 22.2% (8/36) | 41.7% (10/24) |
| Dhīr-5B-A1.7B (BF16) | 10.20 GB | 13.9% (5/36) | 2.8% (1/36) | 25.0% (6/24) |
| Dhīr-5B-A1.7B (8-bit) | 5.42 GB | 16.7% (6/36) | 2.8% (1/36) | 20.8% (5/24) |
| Dhīr-5B-A1.7B (4-bit) | 2.88 GB | 30.6% (11/36) | 5.6% (2/36) | 16.7% (4/24) |
| Krutrim-2-instruct (4-bit) | 6.91 GB | **22.2%** (8/36) / strict 0.0% | 2.8% (1/36) | **37.5%** (9/24) / strict 29.2% |
| sarvam-m (4-bit, no-think) | 13.28 GB | **83.3%** (30/36) / strict 5.6% | **30.6%** (11/36) / strict 0.0% | **75.0%** (18/24) / strict 45.8% |
| GPT / Claude / Gemini | — | TBD | TBD | TBD |

> **Strict vs. recovered note:** All headline numbers above strip one enclosing Markdown code fence (`` ```json ``) so fence-wrapping models (`sarvam-m` and `Krutrim-2-instruct`) are judged fairly on underlying accuracy. Strict zero-wrapper pass rates are shown alongside recovered scores whenever they differ.

Frontier reference slots are empty. Fill them with
`eval.py --backend openai|anthropic`.

### Reading the results

- **The template parser is a sanity check, not a model.** It scores 100.0% on
  synthetic state and **0.0%** on Natural-60 state (its output fails the
  schema on all 36 items). Its instruction shortcut (repeat a keyword and
  punctuation) scores **0.0%** everywhere. This shows the synthetic state
  split is solvable by templates and Natural-60 is not.
- **Observed 4-bit quantization drop across Dhīr-2B-Plus and Qwen3.5-2B,
  fully recovered by 8-bit MLX.** Standard 4-bit affine quantization severely
  degrades both 2B model families on Indic operational tasks:
  - `Dhīr-2B-Plus` loses **22.0 pts** on `v1_synthetic` instructions (`44.5%`
    FP16 to `22.5%` 4-bit), **20.8 pts** on Natural-60 instructions (`66.7%`
    to `45.8%`), and **9.5 pts** on `v1_synthetic` state (`31.5%` to `22.0%`).
    Keeping embeddings in 8-bit (`4-bit mixed8`, `1.29 GB`) only partially
    recovers `v1_synthetic` (`30.5%` inst, `26.5%` state) and leaves
    Natural-60 at `45.8%` inst / `8.3%` state. **8-bit MLX (`2.17 GB`)**
    fully recovers FP16 performance: **`66.7%` (`16/24`)** Natural-60 inst,
    **`45.0%` (`90/200`)** `v1_synthetic` inst, **`32.5%` (`65/200`)**
    `v1_synthetic` state, and **`13.9%` (`5/36`)** Natural-60 state.
  - `Qwen3.5-2B` (no-think) drops **23.0 pts** on `v1_synthetic` instructions
    (`53.5%` BF16 `107/200` at `4.45 GB` to `30.5%` 4-bit `61/200` at `1.75 GB`)
    and **13.9 pts** on Natural-60 state (`41.7%` `15/36` to `27.8%` `10/36`),
    while Natural-60 instruction drops from `8.3%` (`2/24`) to `4.2%` (`1/24`).
- **Dhīr-2B-Plus (FP16 / 8-bit) leads on Natural-60 strict Devanagari
  instructions:** **`66.7%` (`16/24`)**, against **`41.7%` (`10/24`)** for
  the 9B Qwen3.5 model (`+25.0` pp), **`8.3%` (`2/24`)** for `Qwen3.5-2B`
  BF16 (`+58.3` pp), and **`8.3%` (`2/24`)** for stock Dhīr-2B (`+58.3` pp).
  That is a 24-item split, so treat it as directional.
- **2B models split on Natural-60 state vs. Devanagari instructions:**
  `Qwen3.5-2B` BF16 reaches **`41.7%` (`15/36`)** on Natural-60 state
  (`15.0%` `30/200` on `v1_synthetic` state, `53.5%` `107/200` on
  `v1_synthetic` inst) while failing Natural-60 Devanagari instructions
  (`2/24 = 8.3%`). `Dhīr-2B-Plus (8-bit)` does the inverse (`16/24 = 66.7%`
  Natural-60 inst, `5/36 = 13.9%` Natural-60 state). Both trail
  `Qwen3.5-9B` (`29/36 = 80.6%`) on Natural-60 state tracking.
- **Mental-math totals remain weak across every model (honest `Qwen3.5-9B`
  note):** `Qwen3.5-9B` gets **`8/36 (22.2%)`** on Natural-60 mental-math
  totals and **`0/200 (0.0%)`** on `v1_synthetic` mental-math; `sarvam-m (4-bit)`
  reaches **`11/36 (30.6%)`** on Natural-60 mental-math only in recovered mode
  (`0.0%` strict due to fences, `0.5%` `1/200` on `v1_synthetic`); every 2B model
  scores `0.0%` on mental-math across both splits. Use `tool_total_exact` as
  the practical tier and keep arithmetic in a deterministic calculator/tool.
- **Open Indian model showdown takeaways (all `860/860` stop-token qualified):**
  - `Dhīr-2B-Plus (8-bit)` (`2.17 GB`) outperforms stock `Dhīr-5B-A1.7B` BF16
    (`10.20 GB`) on `v1_synthetic` state (`32.5%` vs `16.5%`), `v1_synthetic`
    instruction (`45.0%` vs `39.5%`), and `natural60` instruction (`66.7%` vs
    `25.0%`). Stock `Dhīr-5B-A1.7B` has `97.2%` JSON validity on `natural60`
    state, with `27/36` errors on `delivery_slot` values in BF16.
  - **4-bit quantization on `Dhīr-5B-A1.7B` MoE is non-monotonic (3rd Indian
    model family test):** Unlike the uniform `-20+ pp` 4-bit drop seen on dense
    2B models (`Dhīr-2B-Plus`, `Qwen3.5-2B`), `Dhīr-5B-A1.7B` (with MLX `qwen3_moe`
    keeping `mlp.gate` routers in 8-bit) rises on template/JSON adherence at
    4-bit (`39.5%` BF16 to `55.0%` 4-bit on `v1_synthetic` instructions; `13.9%`
    to `30.6%` on `natural60` state), while **pure Devanagari instruction pass
    rates still degrade** (`25.0%` to `16.7%` on `natural60`, `50.5%` to `37.0%`
    on `v0_legacy`).
  - `Krutrim-2-instruct (4-bit)` (`12B`, `6.91 GB`) reaches `50.0%` (`100/200`) on
    `v1_synthetic` state but drops to `17.5%` (`35/200`) on `v1_synthetic`
    instructions and `22.2%` (`8/36`) recovered `natural60` state (`0.0%` strict
    due to `` ```json `` fences).
  - `sarvam-m (4-bit, no-think)` (`24B`, `13.28 GB`) is the strongest open
    Indian model in **recovered** mode (`83.3%` `30/36` `natural60` state,
    `75.0%` `18/24` `natural60` inst, `91.5%` `183/200` `v1_synthetic` inst),
    ahead of `Qwen3.5-9B (4-bit)` on recovered `natural60` instruction (`+33.3 pp`)
    and `natural60` state (`+2.7 pp`), but loses heavily under **strict** JSON
    grading (`5.6%` `natural60` state) because it emits `` ```json `` fences.
  - **Fail-closed candidate exclusions:** `bharatgenai/Param-1-2.9B-Instruct`
    was skipped (`403` gated repo on HuggingFace); `bharatgenai/Param2-17B-A2.4B-Thinking`
    was skipped (both `403` gated official repo and unsupported `param2moe`
    architecture in `mlx-lm 0.32.2`).

### v0 legacy comparison (200 + 200)

| Model | State exact | Instruction pass |
|---|---|---|
| Deterministic template parser | 100.0% | 0.0% |
| Stock Dhīr-2B | 0.0% | 7.5% |
| Dhīr-2B-Plus (FP16) | 0.0% | 96.5% |
| Dhīr-2B-Plus (8-bit) | 0.0% | 95.5% |
| Dhīr-2B-Plus (4-bit mixed8) | 0.0% | 89.0% |
| Dhīr-2B-Plus (4-bit) | 0.0% | 86.5% |
| Qwen3.5-2B (BF16, no-think) | 20.0% | 10.0% |
| Qwen3.5-2B (4-bit, no-think) | 6.0% | 5.0% |
| Qwen3.5-9B (4-bit, no-think) | 80.5% | 69.5% |
| Dhīr-5B-A1.7B (BF16) | 1.0% | 50.5% |
| Dhīr-5B-A1.7B (8-bit) | 1.0% | 49.0% |
| Dhīr-5B-A1.7B (4-bit) | 0.0% | 37.0% |
| Krutrim-2-instruct (4-bit) | 0.0% | 71.0% |
| sarvam-m (4-bit, no-think) | 0.0% | 45.0% |

The v0 state prompts end without an explicit "send the final JSON" turn.
The Dhīr models answer with prose plus JSON, so strict parsing fails on all
200 rows. v1 adds the explicit final-JSON turn and tests its effect. The v0
instruction numbers are not comparable with v1: the v1 grader is stricter on script
and word counts, and v0 Part B overlaps the Dhīr training distribution.
The evaluator applies v1 grading to legacy rows.

### Sealed Private Validation Split (`IndicOps-Private-v1`)

`IndicOps-Private-v1` (`100` items: `50` multi-turn Hinglish state-tracking + `50` strict pure-Devanagari instruction-following) is a held-out out-of-domain validation split kept strictly outside public repositories to guard against training-set contamination and benchmark memorization.

- **Cryptographic SHA-256 commitment hashes (frozen prior to evaluation):**
  - `private100_state.jsonl`: `190a959b9a99f3585f3609206fa3fa1a4ec36eb452aa4a80c155bed83a4618cc`
  - `private100_inst.jsonl`: `327c9ac39d46f3797277a51f79272fe76105fa255abd7b1fb95c65a2ed774312`
- **Request-only access policy:** Raw prompts, conversations, reference labels, and per-item predictions are never published to GitHub, Hugging Face, or public buckets. Access is granted solely via (1) **blind evaluation submission** returning aggregate metrics only, or (2) a signed **no-training Data Use Agreement (DUA)** prohibiting redistribution, mirroring, or inclusion in pretraining, SFT, RL, or synthetic-data corpora.

All runs below ran sequentially on Apple Silicon MLX (`temp=0.0`, `max_tokens=512`), passing `100/100` stop-token qualification (`0` leaked stop tokens across all `900` generations; `1/50` instruction truncation on `Qwen3.5-2B`, `0` elsewhere).

| Model | State Recov (Strict) | Mental-Math | JSON Valid Recov (Strict) | Item F1 Recov (Strict) | Formula Leaks | Inst Recov (Strict) |
|---|---|---|---|---|---|---|
| Stock Dhīr-2B (FP16) | 14.0% (14.0%) 7/50 | 0.0% (0/50) | 72.0% (72.0%) 36/50 | 0.3997 (0.3997) | 0 | 4.0% (4.0%) 2/50 |
| Dhīr-2B-Plus v1 (FP16) | 14.0% (14.0%) 7/50 | 0.0% (0/50) | 76.0% (76.0%) 38/50 | 0.2973 (0.2973) | 9 | 52.0% (52.0%) 26/50 |
| Dhīr-2B-Plus v1 (8-bit) | 16.0% (16.0%) 8/50 | 0.0% (0/50) | 80.0% (80.0%) 40/50 | 0.2853 (0.2853) | 8 | 48.0% (48.0%) 24/50 |
| Dhīr-2B-Plus v2 Arm A (8-bit) | 30.0% (30.0%) 15/50 | 2.0% (1/50) | 98.0% (98.0%) 49/50 | 0.5298 (0.5298) | 0 | 0.0% (0.0%) 0/50 |
| Qwen3.5-2B (BF16, no-think) | 38.0% (38.0%) 19/50 | 0.0% (0/50) | 100.0% (100.0%) 50/50 | 0.8180 (0.8180) | 0 | 18.0% (18.0%) 9/50 |
| Qwen3.5-9B (4-bit, no-think) | 76.0% (76.0%) 38/50 | 2.0% (1/50) | 100.0% (100.0%) 50/50 | 0.9033 (0.9033) | 0 | 24.0% (24.0%) 12/50 |
| Dhīr-5B-A1.7B (BF16) | 48.0% (48.0%) 24/50 | 0.0% (0/50) | 100.0% (100.0%) 50/50 | 0.8209 (0.8209) | 0 | 22.0% (22.0%) 11/50 |
| Krutrim-2-Instruct (12B, 4-bit) | **70.0%** (2.0%) 35/50 | 0.0% (0/50) | **98.0%** (2.0%) 49/50 | **0.8978** (0.0200) | 1 | **36.0%** (32.0%) 18/50 |
| Sarvam-M (24B, 4-bit, no-think) | **80.0%** (4.0%) 40/50 | 0.0% (0/50) | **90.0%** (4.0%) 45/50 | **0.8667** (0.0400) | 5 | **58.0%** (38.0%) 29/50 |

---

## 6. Limitations and provenance

- **`v1_synthetic` is programmatic.** It comes from a seeded generator
  (`indicops_bench/generator_v1.py`, seed `36171`) with shared templates. A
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
- **Language coverage.** v1.0.0 is the Hindi/Hinglish (Roman-script
  Hindi-English) and Devanagari Hindi seed track. Expansion tracks for
  Tanglish, Banglish, Kanglish, Tenglish, Marathi-English, and native Indic
  scripts are planned next.
- **Baselines are single runs** with no seeds or confidence intervals, and
  no frontier API results yet.
- **Data rights.** The Apache license covers the code. Review data rights separately
  before redistribution of model outputs.

---

## 7. Repository layout, license and citation

```text
indicops-bench/
├── README.md                  dataset card (this file)
├── EVALUATION.md              scoring and grader notes
├── CITATION.cff
├── LICENSE                    Apache 2.0
├── pyproject.toml
├── eval.py                    CLI: --backend mlx|openai|anthropic|hf|parser
├── indicops_bench/            generator_v1, graders, normalization,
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
@misc{gaur2026indicops,
  author       = {Gaur, Viksit},
  title        = {{IndicOps-Bench}: A Benchmark for Indic Operational Chat State Tracking and Strict Native-Script Instruction Following},
  year         = {2026},
  version      = {1.0.0},
  howpublished = {\url{https://github.com/viksit/indicops-bench}},
  note         = {Apache-2.0}
}
```

### Plain-text citation

Gaur, V. (2026). *IndicOps-Bench: A Benchmark for Indic Operational Chat State
Tracking and Strict Native-Script Instruction Following* (v1.0.0). GitHub:
viksit/indicops-bench. Apache-2.0.
