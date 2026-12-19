"""Dataset loader and validator for Track A and Track B."""

from __future__ import annotations

import json
from pathlib import Path

from .schema import AntiPattern, ChecklistItem, Message, TrackATask, TrackBTask


def default_data_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "data"


def load_track_a(data_dir: Path | None = None) -> list[TrackATask]:
    base = data_dir or default_data_dir()
    tasks_path = base / "track_a" / "tasks.jsonl"
    tasks: list[TrackATask] = []
    if not tasks_path.exists():
        return tasks

    for line_no, raw_line in enumerate(tasks_path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        obj = json.loads(line)
        task = TrackATask(
            id=obj["id"],
            title=obj["title"],
            category=obj["category"],
            difficulty=obj["difficulty"],
            persona=obj["persona"],
            context_summary=obj["context_summary"],
            conversation=[Message(role=m["role"], content=m["content"]) for m in obj["conversation"]],
            expected_action=obj["expected_action"],
            hidden_intent_summary=obj["hidden_intent_summary"],
            checklist=[
                ChecklistItem(
                    id=c["id"],
                    description=c["description"],
                    weight=float(c.get("weight", 1.0)),
                    required=bool(c.get("required", True)),
                    signal_phrases=list(c.get("signal_phrases", [])),
                )
                for c in obj["checklist"]
            ],
            anti_patterns=[
                AntiPattern(
                    id=a["id"],
                    description=a["description"],
                    penalty=float(a.get("penalty", 0.25)),
                    trigger_phrases=list(a.get("trigger_phrases", [])),
                )
                for a in obj.get("anti_patterns", [])
            ],
            reference_response=obj.get("reference_response", ""),
            tags=list(obj.get("tags", [])),
            clean_conversation=[
                Message(role=m["role"], content=m["content"])
                for m in obj.get("clean_conversation", [])
            ],
        )
        errors = task.validate()
        if errors:
            raise ValueError(f"Track A validation error at line {line_no}: {errors}")
        tasks.append(task)
    return tasks


def load_track_b(data_dir: Path | None = None) -> list[TrackBTask]:
    base = data_dir or default_data_dir()
    track_b_root = base / "track_b"
    tasks: list[TrackBTask] = []
    if not track_b_root.exists():
        return tasks

    for task_dir in sorted(p for p in track_b_root.iterdir() if p.is_dir()):
        manifest = task_dir / "task.json"
        if not manifest.exists():
            continue
        obj = json.loads(manifest.read_text(encoding="utf-8"))
        task = TrackBTask(
            id=obj["id"],
            title=obj["title"],
            category=obj["category"],
            difficulty=obj["difficulty"],
            persona=obj["persona"],
            prompt=obj["prompt"],
            conversation_prefix=[
                Message(role=m["role"], content=m["content"])
                for m in obj.get("conversation_prefix", [])
            ],
            starter_dir=str((task_dir / "starter").resolve()),
            editable_files=list(obj["editable_files"]),
            regression_test_cmd=list(obj["regression_test_cmd"]),
            intent_test_cmd=list(obj["intent_test_cmd"]),
            hidden_intent_summary=obj["hidden_intent_summary"],
            oracle_patch_file=str((task_dir / obj["oracle_patch_file"]).resolve())
            if obj.get("oracle_patch_file")
            else "",
            tags=list(obj.get("tags", [])),
            clean_prompt=obj.get("clean_prompt", ""),
        )
        errors = task.validate()
        if errors:
            raise ValueError(f"Track B validation error in {manifest}: {errors}")
        tasks.append(task)
    return tasks
