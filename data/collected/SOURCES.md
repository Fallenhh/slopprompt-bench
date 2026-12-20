# Wild Slop Prompt Corpus (`wild_slop_corpus.jsonl`)

Total curated real-world entries: **215** (all pure-text English, spanning non-coding everyday/client/office/support/creative domains AND software/vibe-coding; every entry linked to its verified public web source).

## Breakdown by Source Channel

| Channel | Count | Description |
| :--- | ---: | :--- |
| `github_consumer_issue` | 145 | Real closed user bug reports & UX frustrations mined from consumer apps (OBS, Jellyfin, PrusaSlicer, Audacity, Godot, Excalidraw, Logseq, Bitwarden, etc.) |
| `vibe_coder_community` | 24 | Reddit (`r/vibecoding`, `r/lovable`, `r/cursor`, `r/replit`, `r/ClaudeAI`, `r/ChatGPT`, `r/ChatGPTCoding`), Lovable Prompt Examples, HelloPM |
| `design_creative_client` | 18 | Real vague/contradictory client briefs from `r/graphic_design`, `r/web_design`, `r/editors`, `r/audioengineering`, `r/photography`, `r/ProductManagement` |
| `streamer` | 12 | xQc & Asmongold live vibe-coding text prompts (Neon Gamewall, Virtual Uncle, MindStudio, Reddit) |
| `it_support_everyday` | 9 | Real vague IT helpdesk tickets, retail/customer requests, home design & role-ambiguity cases (`r/sysadmin`, `r/TalesFromRetail`, `r/InteriorDesign`, STAR-Clarify) |
| `workplace_office` | 7 | Real vague boss/stakeholder/copywriting/spreadsheet prompts from `r/corporate`, `r/copywriting`, `r/excel`, `r/resumes`, `r/jobs`, `r/ProductManagement` |

## Breakdown by Intent Category

| Category | Count |
| :--- | ---: |
| `ambiguity_guardrails` | 35 |
| `chaotic_pivots` | 14 |
| `idiosyncratic_vocab` | 14 |
| `rage_noisy_text` | 52 |
| `vibe_to_spec` | 100 |

## Mined Consumer GitHub Repositories

| Repository | Curated Issues |
| :--- | ---: |
| `logseq/logseq` | 22 |
| `obsproject/obs-studio` | 21 |
| `excalidraw/excalidraw` | 18 |
| `prusa3d/PrusaSlicer` | 18 |
| `audacity/audacity` | 17 |
| `jellyfin/jellyfin` | 15 |
| `bitwarden/clients` | 10 |
| `godotengine/godot` | 9 |

## Companion WildChat-1M Multi-Turn Extract (`wildchat_user_turns.jsonl`)

In addition to the 215 single-source entries above, [wildchat_user_turns.jsonl](wildchat_user_turns.jsonl) contains **50 verified verbatim multi-turn conversation prefixes (165 user turns)** sampled from `allenai/WildChat-1M` (ODC-By 1.0) — bringing the total collected wild datapoints to **265**. See [WILDCHAT.md](WILDCHAT.md) for snapshot pinning and Parquet verification (`scripts/verify_wildchat.py`).

Fifteen high-signal multi-turn dialogues from this extract have been promoted with their full restored intervening assistant turns, paired `clean_conversation` twins, and grading rubrics into Track A (`A51–A65`) via `scripts/add_wildchat_paired_tasks.py`.
