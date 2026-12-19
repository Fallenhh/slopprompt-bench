"""Command-line interface for SlopPrompt-Bench v2 (Paired Clean-vs-Slop Delta)."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from .loader import load_track_a, load_track_b
from .providers import create_provider
from .report import generate_html_report
from .schema import CATEGORY_LABELS, VALID_CATEGORIES, ModelRunSummary
from .track_a_eval import evaluate_track_a_task
from .track_b_eval import evaluate_track_b_task, verify_fail_to_pass


def _cmd_list(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir) if args.data_dir else None
    track_a = load_track_a(data_dir)
    track_b = load_track_b(data_dir)

    print(f"=== Track A: Pure-Text Intent Decoding ({len(track_a)} paired tasks) ===")
    for t in track_a:
        twin = "paired" if t.clean_conversation else "slop-only"
        print(f"  {t.id:4s} | {t.category:22s} | {t.difficulty:6s} | {twin:9s} | {t.title}")

    print(f"\n=== Track B: Executable Mini-Repos ({len(track_b)} paired tasks) ===")
    for t in track_b:
        twin = "paired" if t.clean_prompt.strip() else "slop-only"
        print(f"  {t.id:4s} | {t.category:22s} | {t.difficulty:6s} | {twin:9s} | {t.title}")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir) if args.data_dir else None
    track_a = load_track_a(data_dir)
    track_b = load_track_b(data_dir)

    all_valid = True
    missing_clean_a = [t.id for t in track_a if not t.clean_conversation]
    missing_clean_b = [t.id for t in track_b if not t.clean_prompt.strip()]
    if missing_clean_a or missing_clean_b:
        print(f"[FAIL] Missing Clean twins -> Track A: {missing_clean_a}, Track B: {missing_clean_b}")
        all_valid = False
    else:
        print(
            f"[OK] Loaded & schema-validated {len(track_a)} paired Track A tasks and "
            f"{len(track_b)} paired Track B tasks (100% Clean-vs-Slop twin coverage)."
        )

    print("\nRunning Track B Fail-to-Pass hygiene verification:")
    for t in track_b:
        res = verify_fail_to_pass(t)
        status = "PASS" if res["valid"] else "FAIL"
        print(
            f"  [{status}] {t.id} ({t.title}) | "
            f"starter_reg={res['starter_regression_passed']} starter_intent={res['starter_intent_passed']} | "
            f"oracle_reg={res['oracle_regression_passed']} oracle_intent={res['oracle_intent_passed']}"
        )
        if not res["valid"]:
            all_valid = False
    return 0 if all_valid else 1


def _compute_scores(a_results: list, b_results: list) -> tuple[float, float, float, dict[str, float]]:
    a_score = sum(r.overall_score for r in a_results) / len(a_results) if a_results else 0.0
    b_score = sum(r.overall_score for r in b_results) / len(b_results) if b_results else 0.0

    if a_results and b_results:
        combined = 0.5 * a_score + 0.5 * b_score
    elif a_results:
        combined = a_score
    else:
        combined = b_score

    by_cat: dict[str, list[float]] = defaultdict(list)
    for r in a_results:
        by_cat[r.category].append(r.overall_score)
    for r in b_results:
        by_cat[r.category].append(r.overall_score)

    cat_scores = {
        c: round(sum(by_cat[c]) / len(by_cat[c]), 4) if by_cat[c] else 0.0
        for c in VALID_CATEGORIES
    }
    return round(a_score, 4), round(b_score, 4), round(combined, 4), cat_scores


def _summarize_model_run(
    model_name: str,
    judge_mode: str,
    a_results: list,
    b_results: list,
    *,
    clean_a_results: list | None = None,
    clean_b_results: list | None = None,
) -> ModelRunSummary:
    a_score, b_score, combined, cat_scores = _compute_scores(a_results, b_results)

    is_paired = bool(clean_a_results or clean_b_results)
    if not is_paired:
        return ModelRunSummary(
            model_name=model_name,
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            judge_mode=judge_mode,
            track_a_score=a_score,
            track_b_score=b_score,
            combined_score=combined,
            category_scores=cat_scores,
            track_a_results=a_results,
            track_b_results=b_results,
            eval_mode="slop_only",
        )

    ca = clean_a_results or []
    cb = clean_b_results or []
    c_a_score, c_b_score, c_combined, c_cat_scores = _compute_scores(ca, cb)

    slop_delta = round(combined - c_combined, 4)
    ipr = round(combined / c_combined, 4) if c_combined > 1e-6 else 0.0
    cat_deltas = {c: round(cat_scores[c] - c_cat_scores[c], 4) for c in VALID_CATEGORIES}

    # Isolated Slop Failures: passed Clean twin, failed Slop twin!
    isolated_fails: list[str] = []
    slop_a_by_id = {r.task_id: r for r in a_results}
    for cr in ca:
        sr = slop_a_by_id.get(cr.task_id)
        if sr and cr.overall_score >= 0.80 and (sr.overall_score < 0.65 or (cr.overall_score - sr.overall_score) >= 0.25):
            isolated_fails.append(cr.task_id)

    slop_b_by_id = {r.task_id: r for r in b_results}
    for cr in cb:
        sr = slop_b_by_id.get(cr.task_id)
        if sr and (cr.regression_passed and cr.intent_passed) and not (sr.regression_passed and sr.intent_passed):
            isolated_fails.append(cr.task_id)

    return ModelRunSummary(
        model_name=model_name,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        judge_mode=judge_mode,
        track_a_score=a_score,
        track_b_score=b_score,
        combined_score=combined,
        category_scores=cat_scores,
        track_a_results=a_results,
        track_b_results=b_results,
        eval_mode="paired",
        clean_track_a_score=c_a_score,
        clean_track_b_score=c_b_score,
        clean_combined_score=c_combined,
        slop_delta=slop_delta,
        intent_preservation_ratio=ipr,
        clean_pass_slop_fail_ids=isolated_fails,
        clean_category_scores=c_cat_scores,
        category_deltas=cat_deltas,
        clean_track_a_results=ca,
        clean_track_b_results=cb,
    )


def _run_track_a(tasks: list, provider, judge_mode: str, judge_provider, variant: str, workers: int) -> list:
    def _eval(t):
        return evaluate_track_a_task(
            t,
            provider,
            judge_mode=judge_mode,  # type: ignore[arg-type]
            judge_provider=judge_provider,
            variant=variant,  # type: ignore[arg-type]
        )

    if workers > 1 and len(tasks) > 1:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            return list(ex.map(_eval, tasks))
    return [_eval(t) for t in tasks]


def _run_track_b(tasks: list, provider, variant: str, workers: int) -> list:
    if workers > 1 and len(tasks) > 1:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            return list(ex.map(lambda t: evaluate_track_b_task(t, provider, variant=variant), tasks))
    return [evaluate_track_b_task(t, provider, variant=variant) for t in tasks]


def _cmd_run(args: argparse.Namespace) -> int:
    data_dir = Path(args.data_dir) if args.data_dir else None
    track_a = load_track_a(data_dir) if args.track in {"all", "a"} else []
    track_b = load_track_b(data_dir) if args.track in {"all", "b"} else []

    if args.category:
        track_a = [t for t in track_a if t.category == args.category]
        track_b = [t for t in track_b if t.category == args.category]

    if getattr(args, "domain", None) == "non_coding":
        track_a = [t for t in track_a if "non-coding" in t.tags]
        track_b = []

    judge_provider = create_provider(args.judge_model) if args.judge_model else None
    workers = max(1, int(getattr(args, "workers", 1)))
    eval_mode = getattr(args, "mode", "slop_only")
    out_json = Path(args.output)

    runs: list[dict] = []
    done_models: set[str] = set()
    if getattr(args, "resume", False) and out_json.exists():
        prev = json.loads(out_json.read_text(encoding="utf-8"))
        runs = list(prev.get("runs", []))
        done_models = {r["model_name"] for r in runs}
        if done_models:
            print(f"[RESUME] Loaded {len(done_models)} completed model(s): {sorted(done_models)}", flush=True)

    for model_spec in args.models:
        provider = create_provider(model_spec)
        if provider.name in done_models:
            print(f"\n>>> Skipping already-completed {provider.name}", flush=True)
            continue

        print(
            f"\n>>> Evaluating {provider.name} "
            f"(mode={eval_mode}, Track A={len(track_a)}, Track B={len(track_b)}, workers={workers}) ...",
            flush=True,
        )

        # 1. Slop evaluation
        a_res = _run_track_a(track_a, provider, args.judge_mode, judge_provider, "slop", workers)
        for r in a_res:
            print(
                f"  [Slop A] {r.task_id}: {r.overall_score*100:5.1f}% "
                f"(recall={r.intent_recall*100:.0f}%, anti={len(r.triggered_anti_patterns)})",
                flush=True,
            )

        b_res = _run_track_b(track_b, provider, "slop", workers)
        for r in b_res:
            print(
                f"  [Slop B] {r.task_id}: {r.overall_score*100:5.1f}% "
                f"(reg={'PASS' if r.regression_passed else 'FAIL'}, intent={'PASS' if r.intent_passed else 'FAIL'})",
                flush=True,
            )

        clean_a_res: list | None = None
        clean_b_res: list | None = None
        if eval_mode == "paired":
            clean_a_res = _run_track_a(track_a, provider, args.judge_mode, judge_provider, "clean", workers)
            for r in clean_a_res:
                print(
                    f"  [Clean A] {r.task_id}: {r.overall_score*100:5.1f}% "
                    f"(recall={r.intent_recall*100:.0f}%, anti={len(r.triggered_anti_patterns)})",
                    flush=True,
                )
            clean_b_res = _run_track_b(track_b, provider, "clean", workers)
            for r in clean_b_res:
                print(
                    f"  [Clean B] {r.task_id}: {r.overall_score*100:5.1f}% "
                    f"(reg={'PASS' if r.regression_passed else 'FAIL'}, intent={'PASS' if r.intent_passed else 'FAIL'})",
                    flush=True,
                )

        summary = _summarize_model_run(
            provider.name,
            args.judge_mode,
            a_res,
            b_res,
            clean_a_results=clean_a_res,
            clean_b_results=clean_b_res,
        )
        runs.append(summary.to_dict())
        if eval_mode == "paired" and summary.clean_combined_score is not None and summary.slop_delta is not None:
            print(
                f"=== Paired Summary [{provider.name}]: "
                f"Clean={summary.clean_combined_score*100:.1f}% -> Slop={summary.combined_score*100:.1f}% | "
                f"Delta={summary.slop_delta*100:+.1f}% | IPR={(summary.intent_preservation_ratio or 0)*100:.1f}% | "
                f"Isolated Slop Fails={len(summary.clean_pass_slop_fail_ids)} {summary.clean_pass_slop_fail_ids} ===",
                flush=True,
            )
        else:
            print(
                f"=== Summary [{provider.name}]: Combined={summary.combined_score*100:.1f}% | "
                f"Track A={summary.track_a_score*100:.1f}% | Track B={summary.track_b_score*100:.1f}% ===",
                flush=True,
            )

        payload = {
            "metadata": {
                "benchmark": "SlopPrompt-Bench v2 (Paired Clean-vs-Slop Delta)",
                "version": "0.2.0",
                "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                "eval_mode": eval_mode,
                "judge_mode": args.judge_mode,
                "track_a_count": len(track_a),
                "track_b_count": len(track_b),
                "categories": CATEGORY_LABELS,
            },
            "runs": runs,
        }
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        if args.html:
            generate_html_report(payload, Path(args.html))

    print(f"\nSaved JSON results to {args.output}", flush=True)
    if args.html:
        print(f"Saved HTML leaderboard report to {args.html}", flush=True)
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    out_html = generate_html_report(data, Path(args.html))
    print(f"Generated HTML report at {out_html}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="slopprompt-bench",
        description="SlopPrompt-Bench v2: Paired Clean-vs-Slop Delta benchmark isolating vague human semantic understanding.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List all Track A and Track B tasks")
    p_list.add_argument("--data-dir", default=None)
    p_list.set_defaults(func=_cmd_list)

    p_val = sub.add_parser("validate", help="Validate schemas, Clean-vs-Slop twin coverage, and Track B hygiene")
    p_val.add_argument("--data-dir", default=None)
    p_val.set_defaults(func=_cmd_validate)

    p_run = sub.add_parser("run", help="Run evaluation for one or more models")
    p_run.add_argument(
        "--models",
        nargs="+",
        required=True,
        help="Model specs, e.g. openrouter:anthropic/claude-opus-5.5 openrouter:openai/gpt-6.2-sol baseline:oracle",
    )
    p_run.add_argument("--mode", choices=["paired", "slop_only"], default="slop_only", help="paired = Clean vs. Slop Delta (recommended); slop_only = Slop prompts only")
    p_run.add_argument("--track", choices=["all", "a", "b"], default="all")
    p_run.add_argument("--domain", choices=["all", "non_coding"], default="all", help="Filter to pure non-coding everyday tasks")
    p_run.add_argument("--category", choices=list(VALID_CATEGORIES), default=None)
    p_run.add_argument("--judge-mode", choices=["heuristic", "llm_judge", "hybrid"], default="heuristic")
    p_run.add_argument("--judge-model", default=None, help="Judge model spec when using llm_judge or hybrid mode")
    p_run.add_argument("--workers", type=int, default=1, help="Number of parallel worker threads per model")
    p_run.add_argument("--resume", action="store_true", help="Skip models already present in --output JSON")
    p_run.add_argument("--data-dir", default=None)
    p_run.add_argument("--output", default="results/eval_results.json")
    p_run.add_argument("--html", default="results/leaderboard.html")
    p_run.set_defaults(func=_cmd_run)

    p_rep = sub.add_parser("report", help="Render HTML report from saved JSON results")
    p_rep.add_argument("--input", required=True)
    p_rep.add_argument("--html", required=True)
    p_rep.set_defaults(func=_cmd_report)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
