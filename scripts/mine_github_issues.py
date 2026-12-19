#!/usr/bin/env python3
"""Free, zero-dependency GitHub Issue Slop Prompt Miner for SlopPrompt-Bench.

Uses combined OR queries (`per_page=50`, 1 request per repo) to stay comfortably within
GitHub's unauthenticated Search API limit (10 req/min; or 30 req/min with GITHUB_TOKEN).
Automatically cleans GitHub issue template boilerplate and infers an initial SlopPrompt-Bench
category for curation.

Usage:
    python3 scripts/mine_github_issues.py \
      --repos obsproject/obs-studio jellyfin/jellyfin prusa3d/PrusaSlicer audacity/audacity \
      --per-repo 30 --out data/collected/mined_github_issues.jsonl
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_REPOS = [
    "obsproject/obs-studio",
    "jellyfin/jellyfin",
    "prusa3d/PrusaSlicer",
    "audacity/audacity",
    "godotengine/godot",
    "excalidraw/excalidraw",
    "logseq/logseq",
    "bitwarden/clients",
]

COMBINED_QUERY = '"super annoying" OR "please fix" OR "disappeared" OR "unusable" OR "keeps crashing"'


def clean_issue_body(raw: str) -> str:
    """Strip markdown checkboxes, HTML comments, images, and verbose template headers."""
    text = re.sub(r"<!--.*?-->", " ", raw, flags=re.DOTALL)
    text = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", text)
    text = re.sub(r"```.*?```", " [code/log omitted] ", text, flags=re.DOTALL)
    lines = []
    skip_prefixes = (
        "- [x]",
        "- [ ]",
        "* [x]",
        "* [ ]",
        "### ",
        "## ",
        "**os",
        "**version",
        "i have searched",
        "i confirm",
        "no response",
    )
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        low = s.lower()
        if any(low.startswith(p) for p in skip_prefixes):
            continue
        lines.append(s)
    cleaned = re.sub(r"\s+", " ", " ".join(lines)).strip()
    return cleaned[:600]


def infer_category(title: str, body: str) -> str:
    txt = f"{title} {body}".lower()
    if any(k in txt for k in ["wtf", "stupid", "horrible", "keelhaul", "rant", "super annoying", "drives me crazy", "please fix this"]):
        return "rage_noisy_text"
    if any(k in txt for k in ["revert", "undo", "back to", "roll back", "previous version", "after update"]):
        return "chaotic_pivots"
    if len(body) < 90 or any(k in txt for k in ["a lot of bugs", "fix asap", "broken in general"]):
        return "ambiguity_guardrails"
    return "vibe_to_spec"


def fetch_repo_issues(repo: str, per_page: int = 30) -> list[dict]:
    q = f"repo:{repo} is:issue is:closed {COMBINED_QUERY}"
    url = (
        "https://api.github.com/search/issues?"
        + urllib.parse.urlencode({"q": q, "sort": "updated", "order": "desc", "per_page": min(100, per_page)})
    )
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "SlopPrompt-Bench-Miner/0.2",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8")).get("items", [])
    except urllib.error.HTTPError as exc:
        if exc.code == 403 and exc.headers.get("X-RateLimit-Remaining") == "0":
            reset_ts = int(exc.headers.get("X-RateLimit-Reset", str(int(time.time()) + 60)))
            wait_s = max(5, min(65, reset_ts - int(time.time()) + 2))
            print(f"[INFO] Rate-limited; waiting {wait_s}s for window reset...")
            time.sleep(wait_s)
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8")).get("items", [])
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description="Mine non-technical closed GitHub issues for SlopPrompt-Bench.")
    parser.add_argument("--repos", nargs="+", default=DEFAULT_REPOS)
    parser.add_argument("--per-repo", type=int, default=25)
    parser.add_argument("--out", default="data/collected/mined_github_issues.jsonl")
    args = parser.parse_args()

    seen_urls: set[str] = set()
    records: list[dict] = []

    for repo in args.repos:
        try:
            items = fetch_repo_issues(repo, per_page=args.per_repo)
        except Exception as exc:  # noqa: BLE001
            print(f"[WARN] Skipped {repo}: {exc}")
            continue
        kept = 0
        for item in items:
            url = item.get("html_url", "")
            if not url or url in seen_urls:
                continue
            title = (item.get("title") or "").strip()
            raw_body = (item.get("body") or "").strip()
            cleaned = clean_issue_body(raw_body)
            if len(cleaned) < 40:
                continue
            seen_urls.add(url)
            kept += 1
            prompt_text = f"{title}: {cleaned}" if title.lower() not in cleaned.lower()[:80] else cleaned
            records.append(
                {
                    "source_channel": "github_consumer_issue",
                    "repo": repo,
                    "issue_number": item.get("number"),
                    "category": infer_category(title, cleaned),
                    "raw_prompt": prompt_text,
                    "context": f"Closed real-world user issue from {repo} (#{item.get('number')}).",
                    "true_intent": f"Resolve user-reported issue in {repo}: {title}",
                    "source_url": url,
                }
            )
        print(f"[OK] {repo}: mined {kept} cleaned issues")
        time.sleep(1.5)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"Total mined: {len(records)} issues -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
