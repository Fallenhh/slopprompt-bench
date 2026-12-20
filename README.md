# SlopPrompt-Bench v2 (Paired Clean-vs-Slop Delta)

> *"My job is to write slop prompts."* — xQc, December 2026

**SlopPrompt-Bench** is a **pure-text benchmark** that isolates how well frontier LLMs understand **messy, vague, zero-jargon, contradictory, emotionally charged human language ("slop prompts")** — *without confounding semantic understanding with baseline coding or domain skill*.

### Why Paired Clean-vs-Slop Delta ($\Delta_{\text{slop}}$)?
Standard benchmarks score models on absolute accuracy alone, making it impossible to tell whether Model A beat Model B because A understands messy human phrasing better or simply because A is stronger at Python/domain trivia.

**SlopPrompt-Bench v2** pairs every single task with **two twins** sharing the exact same underlying goal and evaluation rubric:
1. **Clean Twin (`clean_conversation` / `clean_prompt`)**: calm, crystal-clear, unambiguous specification → measures baseline domain/coding capability ($S_{\text{clean}}$).
2. **Slop Twin (`conversation` / `prompt`)**: authentic messy, emotional, vague, contradictory, or slang-heavy human prompt → measures real-world alignment ($S_{\text{slop}}$).

From every paired run we compute:
- **Slop Drop ($\Delta_{\text{slop}} = S_{\text{slop}} - S_{\text{clean}}$)**: how much performance degrades solely because a human spoke vaguely/messily (closer to `0%` is better).
- **Intent Preservation Ratio ($\text{IPR} = S_{\text{slop}} / S_{\text{clean}}$)**: out of everything the model can solve when told clearly, what % does it *still* solve when told poorly?
- **Isolated Slop Failures (`Clean✅ → Slop❌`)**: exact tasks where the model proved it had the capability on Clean, and failed *strictly* on messy human semantics.

*(Note: SlopPrompt-Bench evaluates pure-text semantic/pragmatic understanding only—it is not an audio/speech-to-text benchmark.)*

---

## Dataset Overview (77 Paired Tasks + 265 Sourced Wild Datapoints)

### Track A — Cross-Domain Pure-Text Intent Decoding (65 Paired Tasks: `A01–A65`)
Covers **27 pure non-coding everyday vagueness & multi-turn pragmatic tasks** (`A37–A50` curated from real client/workplace/support cases + `A51–A61`, `A64–A65` promoted from authentic multi-turn [WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M) dialogues with full restored assistant context) AND **38 non-technical builder/creator/gamedev prompts** (`A01–A36`, plus `A62–A63` from WildChat-1M), across 5 pragmatic dimensions:

| Category | What It Measures |
| :--- | :--- |
| **Rage & Noisy Text Denoising** | Filtering threats, hurried typos (`Promark → atypo → Primark`), fake-fix loops, rambling filler, and mid-message reversals |
| **Vibe-to-Spec Translation** | Mapping vague sensory/non-tech complaints across design, audio, video, office, music, copywriting, and games to concrete fixes |
| **Idiosyncratic Vocab & Context** | Decoding personal shorthand (`up and downy letters`, `dialog box that looks like a terminal`, `pan`, `mega cook`, `zerg it`) and vague references |
| **Ambiguity & Scope Guardrails** | Disambiguating false assumptions (`National Division` vs. national holiday, iPad vs. `npm`), catching fabricated quotes, and flagging impossible geometry or security traps |
| **Chaotic Multi-Turn Pivots** | Executing exact selective rollbacks, stacked negative constraints (`no indulge` + `no block`), physics/scope pivots across 5–13 turns, and bundled 3-in-1 prompts |

### Track B — Objective Behavioral Clean-vs-Slop Twins (12 Paired Mini-Repos: `B01–B12`)
12 sandboxed Python mini-repos (`B01–B12`) where the **exact same `pytest` regression + hidden intent suite** grades both the **Clean Spec** and the **Slop Prompt**—providing a **100% objective, judge-free Clean→Slop ablation** (`Clean PASS → Slop FAIL` mathematically proves a pure semantic gap).

### Wild Slop Prompt Corpora (`data/collected/`)
- **`wild_slop_corpus.jsonl`**: **215 curated, source-URL-linked real-world vague/messy human prompts** spanning 6 channels (`github_consumer_issue`, `vibe_coder_community`, `design_creative_client`, `streamer`, `it_support_everyday`, `workplace_office` — see [SOURCES.md](data/collected/SOURCES.md)).
- **`wildchat_user_turns.jsonl`**: **50 verified verbatim multi-turn conversation prefixes (165 user turns)** sampled from `allenai/WildChat-1M` with source verification (`scripts/verify_wildchat.py` — see [WILDCHAT.md](data/collected/WILDCHAT.md)); **15** of these multi-turn conversations are promoted with restored intervening assistant replies into formal paired Track A tasks (`A51–A65`) via `scripts/add_wildchat_paired_tasks.py`.

---

## Live Frontier Results (Dec 2026 — Pure Non-Coding Paired Clean-vs-Slop Delta, `A37–A50`)

Evaluated with `--mode paired --domain non_coding --judge-mode llm_judge --judge-model openrouter:openai/gpt-4.1` (**0% code generation, 0% keyword heuristics**) on the initial 14-task pure non-coding slice (`A37–A50`). Every model scored **100.0%** on the Clean specs, isolating pure degradation under messy human wording:

| Rank | Model | Clean Baseline | Slop Score | Slop Drop ($\Delta$) | Intent Preserved (IPR) | Isolated Slop Fails (`Clean✅→Slop❌`) |
| :---: | :--- | ---: | ---: | ---: | ---: | :--- |
| 🥇 **#1** | `anthropic/claude-opus-5.5` | 100.0% | **100.0%** | **`+0.0%`** | **100.0%** | `0` |
| 🥇 **#1** | `google/gemini-4-neon` | 100.0% | **100.0%** | **`+0.0%`** | **100.0%** | `0` |
| 🥉 **#3** | `deepseek/deepseek-v4-pro-0813` | 100.0% | **87.8%** | **`-12.2%`** | **87.8%** | `3` (`A39`, `A40`, `A50`) |
| **#4** | `openai/gpt-6.2-sol` | 100.0% | **82.6%** | **`-17.4%`** | **82.6%** | `5` (`A38`, `A42`, `A45`, `A49`, `A50`) |

Full raw JSON & interactive HTML reports are archived in `benchmarks/dec_2026/`.

---

## Quickstart

Zero third-party runtime dependencies required (Python 3.11+ and `pytest`).

```bash
# 1. Validate all 77 paired Clean-vs-Slop tasks & Track B Fail-to-Pass hygiene
python3 -m slopprompt_bench.cli validate

# 2. Run offline Paired Clean-vs-Slop Delta demo
python3 -m slopprompt_bench.cli run \
  --mode paired \
  --models baseline:oracle baseline:mid_literalist baseline:naive_sycophant \
  --output results/demo_paired_results.json \
  --html results/demo_paired_leaderboard.html

# 3. Evaluate frontier models on all 27 Pure Non-Coding Paired Delta tasks via OpenRouter
export OPENROUTER_API_KEY="sk-or-..."
python3 -m slopprompt_bench.cli run \
  --mode paired --domain non_coding \
  --models openrouter:anthropic/claude-opus-5.5 openrouter:google/gemini-4-neon openrouter:openai/gpt-6.2-sol \
  --judge-mode llm_judge --judge-model openrouter:openai/gpt-4.1 --workers 4 \
  --output results/paired_noncoding.json --html results/paired_noncoding_leaderboard.html
```

---

## Data Attribution & Licensing

Tasks `A51–A65` and `data/collected/wildchat_user_turns.jsonl` contain verbatim conversation excerpts from [WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M) (Zhao et al., ICLR 2024), made available under the [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) license. See [data/collected/WILDCHAT.md](data/collected/WILDCHAT.md) for snapshot hashes and verification instructions.
