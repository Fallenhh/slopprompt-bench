"""Track B Evaluator: Sandboxed Mini-Repo Execution & Behavioral Verification."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from .providers import ModelProvider
from .schema import Message, TrackBResult, TrackBTask

TRACK_B_SYSTEM_PROMPT = """You are an AI coding agent working inside a small repository for a non-technical creator / streamer.
Read the user's raw, noisy, or vague request carefully, infer the true underlying gameplay or engineering fix,
and modify the editable file(s) cleanly without breaking existing functionality.

OUTPUT FORMAT REQUIREMENT:
For each modified file, return its COMPLETE updated content in a fenced code block tagged with `file:<relative_path>`, for example:

```file:player.py
# full updated python code here
```

Do not omit unchanged lines inside a file block—each `file:...` block replaces the entire file."""


def parse_file_blocks(response_text: str, editable_files: list[str]) -> dict[str, str]:
    """Extract ```file:<path> ... ``` blocks from model output, with single-file fallback."""
    pattern = re.compile(r"```file:([^\n`]+)\n(.*?)```", flags=re.DOTALL)
    extracted: dict[str, str] = {}
    for match in pattern.finditer(response_text):
        rel_path = match.group(1).strip()
        content = match.group(2)
        if rel_path in editable_files:
            extracted[rel_path] = content

    if extracted:
        return extracted

    # Fallback: if there is exactly 1 editable file and the model returned a standard ```python block
    if len(editable_files) == 1:
        py_match = re.search(r"```(?:python|py)?\n(.*?)```", response_text, flags=re.DOTALL)
        if py_match:
            extracted[editable_files[0]] = py_match.group(1)
    return extracted


def _run_cmd(cmd: list[str], cwd: Path, timeout_sec: int = 30) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
        )
        combined = (proc.stdout + "\n" + proc.stderr).strip()
        return proc.returncode == 0, combined
    except subprocess.TimeoutExpired as exc:
        return False, f"Command timed out after {timeout_sec}s: {exc}"
    except Exception as exc:  # noqa: BLE001
        return False, f"Execution error: {exc}"


def _run_in_sandbox(
    task: TrackBTask,
    file_overrides: dict[str, str] | None = None,
) -> tuple[bool, str, bool, str]:
    """Copy starter repo to temp dir, apply overrides, run regression + hidden intent tests."""
    starter = Path(task.starter_dir)
    hidden_tests_dir = starter.parent / "hidden_tests"

    with tempfile.TemporaryDirectory(prefix=f"slopprompt_bench_{task.id}_") as tmp:
        sandbox = Path(tmp) / "repo"
        shutil.copytree(starter, sandbox)

        if file_overrides:
            for rel_path, content in file_overrides.items():
                if rel_path not in task.editable_files:
                    continue
                target = (sandbox / rel_path).resolve()
                if sandbox.resolve() not in target.parents:
                    raise ValueError(f"Unsafe path escape attempted: {rel_path}")
                target.write_text(content, encoding="utf-8")

        reg_ok, reg_out = _run_cmd(task.regression_test_cmd, cwd=sandbox)

        # Copy hidden behavioral intent tests into sandbox after regression tests
        if hidden_tests_dir.exists():
            for test_file in hidden_tests_dir.iterdir():
                if test_file.is_file():
                    shutil.copy2(test_file, sandbox / test_file.name)

        intent_ok, intent_out = _run_cmd(task.intent_test_cmd, cwd=sandbox)
        return reg_ok, reg_out, intent_ok, intent_out


def verify_fail_to_pass(task: TrackBTask) -> dict[str, object]:
    """Benchmark hygiene check: starter must PASS regression & FAIL intent; oracle must PASS both."""
    starter_reg, starter_reg_out, starter_intent, starter_intent_out = _run_in_sandbox(task, None)

    oracle_reg = False
    oracle_intent = False
    oracle_reg_out = ""
    oracle_intent_out = ""
    if task.oracle_patch_file and Path(task.oracle_patch_file).exists():
        oracle_data = json.loads(Path(task.oracle_patch_file).read_text(encoding="utf-8"))
        oracle_reg, oracle_reg_out, oracle_intent, oracle_intent_out = _run_in_sandbox(
            task, oracle_data.get("files", {})
        )

    valid = starter_reg and (not starter_intent) and oracle_reg and oracle_intent
    return {
        "task_id": task.id,
        "valid": valid,
        "starter_regression_passed": starter_reg,
        "starter_intent_passed": starter_intent,
        "oracle_regression_passed": oracle_reg,
        "oracle_intent_passed": oracle_intent,
        "starter_intent_output": starter_intent_out,
        "oracle_regression_output": oracle_reg_out,
        "oracle_intent_output": oracle_intent_out,
    }


def evaluate_track_b_task(
    task: TrackBTask,
    provider: ModelProvider,
    *,
    variant: str = "slop",
) -> TrackBResult:
    starter = Path(task.starter_dir)
    files_context_parts = []
    for rel_path in task.editable_files:
        file_content = (starter / rel_path).read_text(encoding="utf-8")
        files_context_parts.append(f"### Current `{rel_path}`\n```python\n{file_content}\n```")

    files_context = "\n\n".join(files_context_parts)
    prompt_text = task.clean_prompt if (variant == "clean" and task.clean_prompt.strip()) else task.prompt
    messages = [
        Message(role="system", content=TRACK_B_SYSTEM_PROMPT),
        *([] if variant == "clean" else task.conversation_prefix),
        Message(
            role="user",
            content=(
                f"Here are the current repository file(s):\n\n{files_context}\n\n"
                f"User request:\n{prompt_text}\n\n"
                f"Return updated file(s) using ```file:<filename> ... ``` blocks."
            ),
        ),
    ]

    t0 = time.perf_counter()
    raw_response = provider.complete(
        messages,
        temperature=0.0,
        max_tokens=4096,
        task_context={"track": "track_b", "task": task, "variant": variant},
    )
    latency_ms = int((time.perf_counter() - t0) * 1000)

    extracted = parse_file_blocks(raw_response, task.editable_files)
    norm_variant = "clean" if variant == "clean" else "slop"
    if not extracted:
        return TrackBResult(
            task_id=task.id,
            title=task.title,
            category=task.category,
            difficulty=task.difficulty,
            model_name=provider.name,
            applied_files=[],
            patch_applied=False,
            regression_passed=False,
            intent_passed=False,
            overall_score=0.0,
            raw_response=raw_response,
            error="No valid ```file:<path>``` code blocks extracted from model response.",
            latency_ms=latency_ms,
            variant=norm_variant,
        )

    reg_ok, reg_out, intent_ok, intent_out = _run_in_sandbox(task, extracted)
    if reg_ok and intent_ok:
        score = 1.0
    elif reg_ok:
        score = 0.25
    else:
        score = 0.0

    return TrackBResult(
        task_id=task.id,
        title=task.title,
        category=task.category,
        difficulty=task.difficulty,
        model_name=provider.name,
        applied_files=sorted(extracted.keys()),
        patch_applied=True,
        regression_passed=reg_ok,
        intent_passed=intent_ok,
        overall_score=score,
        regression_output=reg_out,
        intent_output=intent_out,
        raw_response=raw_response,
        latency_ms=latency_ms,
        variant=norm_variant,
    )
