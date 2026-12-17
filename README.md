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

# IndicOps-Bench

We started testing Indian models on standard translated quizzes, found **29% of Belebele Hindi broken**, and realized nobody was testing real Indian WhatsApp operations. **IndicOps-Bench** fills that gap with two real-world tracks — **messy Hinglish order edits** and **strict pure-Hindi rules** — graded **100% deterministically in code with zero LLM judge** (`460` public items in `v1_synthetic` + `natural60`, plus `100` sealed held-out items).

![India's Open Models on IndicOps-Bench](assets/indicops-indian-model-showdown.png)

## What It Tests

- **Part A — Messy Hinglish Orders (`36` Natural-60 + `200` synthetic):** Track quantity edits, delta math (`"+2 kg pyaj"`), cancellations, aliases (`pyaj` → `pyaaz`), and false-alarm controls across a chat, then output one exact JSON order.
- **Part B — Pure-Hindi Rules (`24` Natural-60 + `200` synthetic):** Follow a noisy Hinglish prompt and write **pure Devanagari** under hard bullet/JSON shapes, word-count bounds, required/forbidden words, and Indian facts.

```text
User:  "KIR-101 pune, kal subah: 3 kg pyaaz @40, 2 tata namak @28"
User:  "chai patti 1 @250 add karo.. aur pyaj mein 2 kilo aur jod do"
User:  "namak ek packet hata do" -> "ok ab final order ka sirf JSON bhej do"
Gold:  {"order_id": "KIR-101", "city": "Pune", "delivery_slot": "morning", "items": [{"name": "pyaaz", "qty": 5, "unit_price": 40}, {"name": "namak", "qty": 1, "unit_price": 28}, {"name": "chai patti", "qty": 1, "unit_price": 250}], "total_inr": 478}

Rule:  "EXACTLY 3 bullet points, 15-65 shabd, pure Devanagari, use 'थैला' & '४६', forbid 'बहुत'"
Pass:  "- शर्मा जनरल स्टोर में आज चीनी ४६ रुपये किलो मिल रही है। ..."
```

![How IndicOps-Bench Works and the 4-Bit Edge Tax](assets/indicops-how-it-works-and-4bit.png)

## Four Takeaways

- **Size rules messy orders, focused 2B shines on strict Indian rules.** `Sarvam-M` (`83.3%`) and `Qwen3.5-9B` (`80.6%`) lead multi-turn Hinglish order tracking, while `Dhīr-2B-Plus` (`2.2 GB`, 8-bit) hits **`66.7%`** on pure-Hindi rules — #2 overall, ahead of `Qwen3.5-9B` (`41.7%`) and `Krutrim-2` (`37.5%`).
- **The 20-point 4-bit edge tax.** Both `2B` model families collapse at 4-bit (`−21` to `−23 pts` on Hindi rules, `−14 pts` on orders). **8-bit MLX (`2.2 GB`) recovers 100%** of FP16 accuracy.
- **Never let small models do bill math in their head.** Every `2B` model scores **`0.0%`** on mental-math totals across both splits — track the order with the LLM and compute totals in code (`tool_total_exact`).
- **Anti-shortcut & anti-overfitting built in.** A deterministic template parser scores `100%` on `v1_synthetic` state and **`0.0%`** on `Natural-60`; our sealed `IndicOps-Private-v1` vault across 5 unseen industries confirms the exact same rankings.

## Leaderboards

Headline numbers lead with **Recovered** accuracy (stripping one enclosing Markdown `` ```json `` fence or leading `<think>` block); **Strict** (zero-wrapper) scores appear in parentheses wherever they differ. Every local run passed `860/860` stop-token qualification (`temp=0.0`, `max_tokens=512`). Full `v1_synthetic`, `v0_legacy`, and per-metric breakdowns live in [baselines/leaderboard_summary.json](baselines/leaderboard_summary.json) and [EVALUATION.md](EVALUATION.md).

### Natural-60 (36 Chats + 24 Pure-Hindi Tasks)

| Model | Size | Messy Orders (Recovered) | Mental-Math | Pure-Hindi Rules (Recovered) |
|---|---|---|---|---|
| `sarvam-m` (24B, 4-bit, no-think) | 13.3 GB | **83.3%** (`30/36`, strict `5.6%`) | 30.6% (strict `0.0%`) | **75.0%** (`18/24`, strict `45.8%`) |
| `Qwen3.5-9B` (9B, 4-bit, no-think) | 6.0 GB | **80.6%** (`29/36`) | 22.2% | 41.7% (`10/24`) |
| `Qwen3.5-2B` (2B, BF16, no-think) | 4.5 GB | 41.7% (`15/36`) | 0.0% | 8.3% (`2/24`) |
| `Dhīr-5B-A1.7B` (5B, 4-bit) | 2.9 GB | 30.6% (`11/36`) | 5.6% | 16.7% (`4/24`) |
| `Krutrim-2-instruct` (12B, 4-bit) | 6.9 GB | 22.2% (`8/36`, strict `0.0%`) | 2.8% | 37.5% (`9/24`, strict `29.2%`) |
| `Dhīr-5B-A1.7B` (5B, BF16) | 10.2 GB | 13.9% (`5/36`) | 2.8% | 25.0% (`6/24`) |
| **`Dhīr-2B-Plus`** (2B, 8-bit) | **2.2 GB** | 13.9% (`5/36`) | 0.0% | **66.7%** (`16/24`) |
| `Dhīr-2B-Plus` (2B, 4-bit) | 1.2 GB | 5.6% (`2/36`) | 0.0% | 45.8% (`11/24`) |
| `Stock Dhīr-2B` (2B, FP16) | 4.1 GB | 8.3% (`3/36`) | 0.0% | 8.3% (`2/24`) |
| Deterministic template parser | — | 0.0% (`0/36`) | 0.0% | 0.0% (`0/24`) |

### Sealed Private-100 (`IndicOps-Private-v1` — 50 Orders + 50 Rules)

Held-out across 5 unseen industries strictly outside public repos to prevent memorization. Access is **request-only** via blind evaluation submission or a signed no-training DUA. Pre-evaluation SHA-256 commitments:
- `private100_state.jsonl`: `190a959b9a99f3585f3609206fa3fa1a4ec36eb452aa4a80c155bed83a4618cc`
- `private100_inst.jsonl`: `327c9ac39d46f3797277a51f79272fe76105fa255abd7b1fb95c65a2ed774312`

| Model | Messy Orders (Recovered) | Mental-Math | Pure-Hindi Rules (Recovered) |
|---|---|---|---|
| `Sarvam-M` (24B, 4-bit, no-think) | **80.0%** (`40/50`, strict `4.0%`) | 0.0% | **58.0%** (`29/50`, strict `38.0%`) |
| `Qwen3.5-9B` (4-bit, no-think) | **76.0%** (`38/50`) | 2.0% | 24.0% (`12/50`) |
| `Krutrim-2-Instruct` (12B, 4-bit) | 70.0% (`35/50`, strict `2.0%`) | 0.0% | 36.0% (`18/50`, strict `32.0%`) |
| `Dhīr-5B-A1.7B` (BF16) | 48.0% (`24/50`) | 0.0% | 22.0% (`11/50`) |
| `Qwen3.5-2B` (BF16, no-think) | 38.0% (`19/50`) | 0.0% | 18.0% (`9/50`) |
| `Dhīr-2B-Plus v2 Arm A` (8-bit) | 30.0% (`15/50`) | 2.0% | 0.0% (`0/50`) |
| `Dhīr-2B-Plus v1` (8-bit) | 16.0% (`8/50`) | 0.0% | 48.0% (`24/50`) |
| **`Dhīr-2B-Plus v1`** (FP16) | 14.0% (`7/50`) | 0.0% | **52.0%** (`26/50`) |
| `Stock Dhīr-2B` (FP16) | 14.0% (`7/50`) | 0.0% | 4.0% (`2/50`) |

## Quickstart

```sh
uv run --with pytest pytest                                                    # 123 deterministic grader & leakage checks
python3 eval.py --backend mlx --model <mlx-model-path> --split all --no-thinking --out receipts/run.json
python3 eval.py --backend openai --model <model> --split natural60 --out receipts/api.json
```

## Roadmap & License

- **v1.0.0** ships the Hindi/Hinglish seed track (`460` public + `100` sealed items, Apache 2.0 — see [LICENSE](LICENSE) and [EVALUATION.md](EVALUATION.md)).
- **Next tracks** under the same deterministic harness: **Tanglish, Banglish, Kanglish, Tenglish, Marathi-English**, and native Indic scripts.

```bibtex
@misc{gaur2026indicops,
  author = {Gaur, Viksit},
  title  = {{IndicOps-Bench}: A Benchmark for Indic Operational Chat State Tracking and Strict Native-Script Instruction Following},
  year   = {2026}, version = {1.0.0}, note = {Apache-2.0},
  howpublished = {\url{https://github.com/viksit/indicops-bench}}
}
```
