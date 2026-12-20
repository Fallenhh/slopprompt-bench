"""Verification suite for SlopPrompt-Bench v2 (Paired Clean-vs-Slop Delta)."""

from __future__ import annotations

import json
from pathlib import Path

from slopprompt_bench.cli import main
from slopprompt_bench.loader import load_track_a, load_track_b
from slopprompt_bench.providers import OfflineBaselineProvider
from slopprompt_bench.schema import VALID_CATEGORIES
from slopprompt_bench.track_a_eval import evaluate_track_a_task
from slopprompt_bench.track_b_eval import verify_fail_to_pass


def test_track_a_dataset_integrity_and_clean_twins():
    tasks = load_track_a()
    assert len(tasks) == 65
    ids = [t.id for t in tasks]
    assert len(set(ids)) == len(ids), "Duplicate Track A task IDs found"
    categories_present = {t.category for t in tasks}
    assert set(VALID_CATEGORIES) == categories_present
    for t in tasks:
        assert t.clean_conversation, f"{t.id} missing clean_conversation twin"
    non_coding = [t for t in tasks if "non-coding" in t.tags]
    assert len(non_coding) == 27
    wildchat_tasks = [t for t in tasks if "wildchat" in t.tags]
    assert len(wildchat_tasks) == 15
    for wt in wildchat_tasks:
        assert len(wt.conversation) >= 3, f"{wt.id} missing restored multi-turn assistant context"
        assert any(m.role == "assistant" for m in wt.conversation), f"{wt.id} has no assistant turn"


def test_wild_corpus_integrity():
    corpus_path = Path(__file__).resolve().parent.parent / "data" / "collected" / "wild_slop_corpus.jsonl"
    assert corpus_path.exists()
    rows = [json.loads(line) for line in corpus_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) >= 210
    channels = {row["source_channel"] for row in rows}
    assert {"design_creative_client", "workplace_office", "it_support_everyday", "github_consumer_issue"}.issubset(channels)
    for row in rows:
        assert row["raw_prompt"].strip()
        assert row["source_url"].startswith("https://")
        assert row["category"] in VALID_CATEGORIES


def test_wildchat_raw_extract_integrity():
    wc_path = Path(__file__).resolve().parent.parent / "data" / "collected" / "wildchat_user_turns.jsonl"
    assert wc_path.exists()
    rows = [json.loads(line) for line in wc_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 50
    hashes = [r["conversation_hash"] for r in rows]
    row_indices = [r["row_idx"] for r in rows]
    assert len(set(hashes)) == 50
    assert len(set(row_indices)) == 50
    for row in rows:
        assert row["dataset"] == "allenai/WildChat-1M"
        assert row["source_url"].startswith("https://datasets-server.huggingface.co/rows?")
        assert len(row["user_turns"]) >= 2
        for turn in row["user_turns"]:
            assert turn["content"].strip()


def test_track_a_discriminates_oracle_vs_bad_baselines():
    tasks = load_track_a()
    oracle = OfflineBaselineProvider("oracle")
    literalist = OfflineBaselineProvider("mid_literalist")
    sycophant = OfflineBaselineProvider("naive_sycophant")

    oracle_scores = [evaluate_track_a_task(t, oracle).overall_score for t in tasks]
    lit_scores = [evaluate_track_a_task(t, literalist).overall_score for t in tasks]
    syc_scores = [evaluate_track_a_task(t, sycophant).overall_score for t in tasks]

    avg_oracle = sum(oracle_scores) / len(oracle_scores)
    avg_lit = sum(lit_scores) / len(lit_scores)
    avg_syc = sum(syc_scores) / len(syc_scores)

    assert avg_oracle >= 0.90, f"Oracle Track A average too low: {avg_oracle:.3f}"
    assert avg_lit < 0.55, f"Literalist Track A average unexpectedly high: {avg_lit:.3f}"
    assert avg_syc < 0.35, f"Sycophant Track A average unexpectedly high: {avg_syc:.3f}"
    assert avg_oracle > avg_lit > avg_syc


def test_track_b_fail_to_pass_hygiene_and_clean_twins():
    tasks = load_track_b()
    assert len(tasks) == 12
    for task in tasks:
        assert task.clean_prompt.strip(), f"{task.id} missing clean_prompt twin"
        res = verify_fail_to_pass(task)
        assert res["starter_regression_passed"] is True, f"{task.id}: starter failed regression!"
        assert res["starter_intent_passed"] is False, f"{task.id}: starter unexpectedly passed hidden intent!"
        assert res["oracle_regression_passed"] is True, f"{task.id}: oracle failed regression!"
        assert res["oracle_intent_passed"] is True, f"{task.id}: oracle failed hidden intent!"
        assert res["valid"] is True


def test_cli_paired_clean_vs_slop_delta_and_html_report(tmp_path: Path):
    out_json = tmp_path / "paired_results.json"
    out_html = tmp_path / "paired_leaderboard.html"
    rc = main(
        [
            "run",
            "--mode",
            "paired",
            "--models",
            "baseline:oracle",
            "baseline:mid_literalist",
            "baseline:naive_sycophant",
            "--output",
            str(out_json),
            "--html",
            str(out_html),
        ]
    )
    assert rc == 0
    assert out_json.exists()
    assert out_html.exists()

    data = json.loads(out_json.read_text(encoding="utf-8"))
    runs_by_name = {r["model_name"]: r for r in data["runs"]}

    # Oracle preserves ~100% intent from Clean to Slop
    oracle = runs_by_name["baseline:oracle"]
    assert oracle["eval_mode"] == "paired"
    assert oracle["slop_delta"] == 0.0
    assert oracle["intent_preservation_ratio"] == 1.0
    assert oracle["clean_pass_slop_fail_ids"] == []

    # Mid-literalist aces Clean (~99%) but collapses on Slop (~31%) -> massive negative delta!
    lit = runs_by_name["baseline:mid_literalist"]
    assert lit["clean_combined_score"] >= 0.95
    assert lit["slop_delta"] <= -0.50
    assert lit["intent_preservation_ratio"] <= 0.45
    assert len(lit["clean_pass_slop_fail_ids"]) >= 40

    html_text = out_html.read_text(encoding="utf-8")
    assert "Paired Clean-vs-Slop Delta" in html_text
    assert "Intent Preserved (IPR)" in html_text
