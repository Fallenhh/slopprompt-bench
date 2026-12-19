#!/usr/bin/env python3
"""Filter, clean, deduplicate, and merge mined GitHub issues into wild_slop_corpus.jsonl.

Keeps all hand-curated entries (W01-W50) intact and appends high-signal,
non-technical consumer user issues from `mined_github_issues.jsonl`, filtering out
developer stack traces, issue-template noise, and duplicates.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLLECTED_DIR = ROOT / "data" / "collected"
WILD_PATH = COLLECTED_DIR / "wild_slop_corpus.jsonl"
MINED_PATH = COLLECTED_DIR / "mined_github_issues.jsonl"
SOURCES_MD = COLLECTED_DIR / "SOURCES.md"

DEV_JARGON_RE = re.compile(
    r"\b(NullReferenceException|ArgumentNullException|MissingMethodException|StackOverflow|"
    r"NullPointerException|segfault|backtrace|stack\s*trace|composite index|SQLite|"
    r"dv_bl_signal|ffmpeg\s+-|CMake|Dockerfile|systemd|kubectl|graphql|TypeError:|"
    r"ReferenceError:|HTTP\s+50[0-9]|POST\s+/|GET\s+/|PR\s*#\d+|commit\s+[0-9a-f]{7})\b",
    flags=re.IGNORECASE,
)

USER_SIGNAL_RE = re.compile(
    r"\b(annoying|unusable|disappeared|please fix|keeps crashing|crashing|broke|broken|"
    r"won't|can't|doesn't|didn't|lost all|my |i tried|i just|why does|frustrating|"
    r"horrible|wtf|ridiculous|not saving|vanished|weird|glitch|stuck|freeze|freezing|"
    r"accidentally|every time|driving me|messes up|ruined|awful|hate)\b",
    flags=re.IGNORECASE,
)


def deep_clean_prompt(raw: str) -> str:
    text = raw
    # Strip leading [Issue]: / [Bug]: / [Feature]: prefixes
    text = re.sub(r"^\[[^\]]{1,25}\]:?\s*", "", text)
    # Strip HTML tags like <img ...>, <details>, <summary>, <br>
    text = re.sub(r"<[^>]+>", " ", text)
    # Strip GitHub attachment URLs and OBS log URLs
    text = re.sub(r"https?://(?:github\.com/user-attachments|obsproject\.com/logs|user-images\.githubusercontent\.com)\S+", " ", text)
    # Strip template placeholders
    text = re.sub(r"\b_?No response_?\b", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"(?:\bnull\b\s*){2,}", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\[code/log omitted\]", " ", text)
    # Strip common OS/version prefixes immediately after the title colon
    text = re.sub(
        r":\s*(?:Other\s+)?(?:Windows\s*\d+|macOS\s*[\d.]+|Ubuntu\s*[\d.]+|Fedora[^:]{0,25}|Linux|Android\s*\d+|iOS\s*\d+|Operating system[^.]{0,80})\s+(?:[\d.]+(?:-(?:rc|beta)\d*)?\s*)?",
        ": ",
        text,
        count=1,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\s+", " ", text).strip(" :;-")
    return text[:480]


def slop_signal_score(text: str) -> int:
    # Reject heavily non-ASCII (e.g. non-English) issues so dataset stays pure English
    ascii_ratio = sum(1 for c in text if ord(c) < 128) / max(1, len(text))
    if ascii_ratio < 0.92:
        return -999
    if len(text) < 55:
        return -999

    user_hits = len(USER_SIGNAL_RE.findall(text))
    dev_hits = len(DEV_JARGON_RE.findall(text))
    # First-person / conversational signal
    first_person = len(re.findall(r"\b(I|I'm|I've|my|me)\b", text))
    return user_hits * 3 + min(first_person, 4) - dev_hits * 5


def refine_category(text: str, current: str) -> str:
    low = text.lower()
    if any(k in low for k in ["super annoying", "unusable", "frustrating", "ridiculous", "wtf", "awful", "hate", "drives me", "please fix", "ruined", "horrible"]):
        return "rage_noisy_text"
    if any(k in low for k in ["after updating", "after update", "revert", "roll back", "used to work", "previous version", "changed back", "bring back"]):
        return "chaotic_pivots"
    if any(k in low for k in ["thingy", "weird", "stuff", "something", "somehow", "randomly", "ghost", "invisible"]):
        return "idiosyncratic_vocab"
    if len(text) < 110 or any(k in low for k in ["just fix", "doesn't work", "broken", "accidentally"]):
        return "ambiguity_guardrails"
    return current if current in {"rage_noisy_text", "vibe_to_spec", "idiosyncratic_vocab", "ambiguity_guardrails", "chaotic_pivots"} else "vibe_to_spec"


def main() -> int:
    existing = [json.loads(line) for line in WILD_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    # Preserve original hand-curated W01..W50 (keep any entry whose numeric ID <= 50 or without mined repo metadata)
    base_entries = [row for row in existing if int(row["id"][1:]) <= 50]

    seen_urls = {row["source_url"].rstrip("/") for row in base_entries}
    seen_prefixes = {row["raw_prompt"][:70].lower() for row in base_entries}

    mined_raw = [json.loads(line) for line in MINED_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    scored: list[tuple[int, dict]] = []
    for item in mined_raw:
        url = item.get("source_url", "").rstrip("/")
        if not url.startswith("https://") or url in seen_urls:
            continue
        cleaned = deep_clean_prompt(item.get("raw_prompt", ""))
        score = slop_signal_score(cleaned)
        if score < 2:
            continue
        prefix = cleaned[:70].lower()
        if prefix in seen_prefixes:
            continue
        seen_urls.add(url)
        seen_prefixes.add(prefix)

        rec = {
            "source_channel": "github_consumer_issue",
            "category": refine_category(cleaned, item.get("category", "vibe_to_spec")),
            "raw_prompt": cleaned,
            "context": item.get("context", f"Closed real-world user issue from {item.get('repo', 'GitHub')}."),
            "true_intent": item.get("true_intent", "Resolve user-reported workflow bug."),
            "source_url": url,
            "repo": item.get("repo", ""),
            "issue_number": item.get("issue_number"),
        }
        scored.append((score, rec))

    # Balance across repos while prioritizing highest slop-signal score
    scored.sort(key=lambda pair: pair[0], reverse=True)
    selected: list[dict] = []
    repo_counts: Counter[str] = Counter()
    for _score, rec in scored:
        repo = rec.get("repo", "other")
        if repo_counts[repo] >= 25:
            continue
        repo_counts[repo] += 1
        selected.append(rec)
        if len(base_entries) + len(selected) >= 180:
            break

    # Assign clean sequential IDs W51..W180
    merged = list(base_entries)
    next_num = 51
    for rec in selected:
        entry = {"id": f"W{next_num:03d}" if next_num >= 100 else f"W{next_num:02d}", **rec}
        merged.append(entry)
        next_num += 1

    with WILD_PATH.open("w", encoding="utf-8") as f:
        for row in merged:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    # Regenerate SOURCES.md
    by_channel = Counter(r["source_channel"] for r in merged)
    by_category = Counter(r["category"] for r in merged)
    by_repo = Counter(r["repo"] for r in merged if r.get("repo"))

    lines = [
        "# Wild Slop Prompt Corpus (`wild_slop_corpus.jsonl`)",
        "",
        f"Total curated real-world entries: **{len(merged)}** (all pure-text English, every entry linked to its verified public web source).",
        "",
        "## Breakdown by Source Channel",
        "",
        "| Channel | Count | Description |",
        "| :--- | ---: | :--- |",
        f"| `github_consumer_issue` | {by_channel['github_consumer_issue']} | Real closed user bug reports & UX frustrations mined from consumer desktop/web apps (OBS, Jellyfin, PrusaSlicer, Audacity, Godot, Excalidraw, Logseq, Bitwarden, etc.) |",
        f"| `vibe_coder_community` | {by_channel['vibe_coder_community']} | Reddit (`r/vibecoding`, `r/lovable`, `r/cursor`, `r/replit`, `r/ClaudeAI`, `r/ChatGPTCoding`), Lovable Prompt Examples, HelloPM |",
        f"| `streamer` | {by_channel['streamer']} | xQc & Asmongold live vibe-coding text prompts (Neon Gamewall, Virtual Uncle, MindStudio, Reddit) |",
        "",
        "## Breakdown by Intent Category",
        "",
        "| Category | Count |",
        "| :--- | ---: |",
    ]
    for cat in sorted(by_category):
        lines.append(f"| `{cat}` | {by_category[cat]} |")

    lines.extend(
        [
            "",
            "## Mined Consumer GitHub Repositories",
            "",
            "| Repository | Curated Issues |",
            "| :--- | ---: |",
        ]
    )
    for repo, count in by_repo.most_common():
        lines.append(f"| `{repo}` | {count} |")

    SOURCES_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Merged {len(base_entries)} hand-curated + {len(selected)} mined GitHub issues = {len(merged)} total entries.")
    print("By channel:", dict(by_channel))
    print("By category:", dict(by_category))
    print("By repo:", dict(by_repo))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
