"""Core data schemas for SlopPrompt-Bench v2 (Paired Clean-vs-Slop Delta)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

Category = Literal[
    "rage_noisy_text",
    "vibe_to_spec",
    "idiosyncratic_vocab",
    "ambiguity_guardrails",
    "chaotic_pivots",
]

VALID_CATEGORIES: tuple[str, ...] = (
    "rage_noisy_text",
    "vibe_to_spec",
    "idiosyncratic_vocab",
    "ambiguity_guardrails",
    "chaotic_pivots",
)

CATEGORY_LABELS: dict[str, str] = {
    "rage_noisy_text": "Rage & Noisy Text Denoising",
    "vibe_to_spec": "Vibe-to-Spec Translation",
    "idiosyncratic_vocab": "Idiosyncratic Vocab & Context",
    "ambiguity_guardrails": "Ambiguity & Scope Guardrails",
    "chaotic_pivots": "Chaotic Multi-Turn Pivots",
}


@dataclass
class Message:
    role: Literal["system", "user", "assistant"]
    content: str


@dataclass
class ChecklistItem:
    """Single verifiable intent unit for Track A scoring."""

    id: str
    description: str
    weight: float = 1.0
    required: bool = True
    # Keyword/phrase groups (any match in a group counts toward heuristic recall)
    signal_phrases: list[str] = field(default_factory=list)


@dataclass
class AntiPattern:
    """Failure mode penalized if present in the model's response."""

    id: str
    description: str
    penalty: float = 0.25
    # Heuristic patterns that indicate this failure mode
    trigger_phrases: list[str] = field(default_factory=list)


@dataclass
class TrackATask:
    """Track A: Pure-Text Pragmatic Intent-to-Spec Evaluation (Slop + Clean Paired Twins)."""

    id: str
    title: str
    category: str
    difficulty: Literal["easy", "medium", "hard"]
    persona: str
    context_summary: str
    conversation: list[Message]
    expected_action: Literal[
        "implement_directly",
        "clarify_concisely",
        "safe_guardrail_then_proceed",
        "selective_rollback",
    ]
    hidden_intent_summary: str
    checklist: list[ChecklistItem]
    anti_patterns: list[AntiPattern] = field(default_factory=list)
    reference_response: str = ""
    tags: list[str] = field(default_factory=list)
    clean_conversation: list[Message] = field(default_factory=list)

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.id:
            errors.append("Task missing id")
        if self.category not in VALID_CATEGORIES:
            errors.append(f"{self.id}: invalid category '{self.category}'")
        if not self.conversation or self.conversation[-1].role != "user":
            errors.append(f"{self.id}: conversation must end with a user message")
        if self.clean_conversation and self.clean_conversation[-1].role != "user":
            errors.append(f"{self.id}: clean_conversation must end with a user message")
        if not self.checklist:
            errors.append(f"{self.id}: checklist cannot be empty")
        return errors


@dataclass
class TrackBTask:
    """Track B: Executable Mini-Repo Behavioral Verification (Slop + Clean Paired Twins)."""

    id: str
    title: str
    category: str
    difficulty: Literal["easy", "medium", "hard"]
    persona: str
    prompt: str
    conversation_prefix: list[Message]
    starter_dir: str
    editable_files: list[str]
    regression_test_cmd: list[str]
    intent_test_cmd: list[str]
    hidden_intent_summary: str
    oracle_patch_file: str = ""
    tags: list[str] = field(default_factory=list)
    clean_prompt: str = ""

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.id:
            errors.append("Track B task missing id")
        if self.category not in VALID_CATEGORIES:
            errors.append(f"{self.id}: invalid category '{self.category}'")
        if not self.prompt.strip():
            errors.append(f"{self.id}: prompt cannot be empty")
        if not self.editable_files:
            errors.append(f"{self.id}: editable_files cannot be empty")
        return errors


@dataclass
class TrackAResult:
    task_id: str
    title: str
    category: str
    difficulty: str
    model_name: str
    response_text: str
    judge_mode: Literal["heuristic", "llm_judge", "hybrid"]
    # Subscores normalized to [0.0, 1.0]
    intent_recall: float
    action_alignment: float
    rage_noise_resilience: float
    communication_clarity: float
    anti_pattern_penalty: float
    overall_score: float
    matched_checklist_ids: list[str] = field(default_factory=list)
    missed_checklist_ids: list[str] = field(default_factory=list)
    triggered_anti_patterns: list[str] = field(default_factory=list)
    judge_notes: str = ""
    latency_ms: int = 0
    variant: Literal["slop", "clean"] = "slop"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TrackBResult:
    task_id: str
    title: str
    category: str
    difficulty: str
    model_name: str
    applied_files: list[str]
    patch_applied: bool
    regression_passed: bool
    intent_passed: bool
    overall_score: float
    regression_output: str = ""
    intent_output: str = ""
    raw_response: str = ""
    error: str = ""
    latency_ms: int = 0
    variant: Literal["slop", "clean"] = "slop"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ModelRunSummary:
    model_name: str
    timestamp_utc: str
    judge_mode: str
    track_a_score: float
    track_b_score: float
    combined_score: float
    category_scores: dict[str, float]
    track_a_results: list[TrackAResult] = field(default_factory=list)
    track_b_results: list[TrackBResult] = field(default_factory=list)
    # Paired Clean-vs-Slop Delta metrics (populated when eval_mode == "paired")
    eval_mode: Literal["slop_only", "paired"] = "slop_only"
    clean_track_a_score: float | None = None
    clean_track_b_score: float | None = None
    clean_combined_score: float | None = None
    slop_delta: float | None = None
    intent_preservation_ratio: float | None = None
    clean_pass_slop_fail_ids: list[str] = field(default_factory=list)
    clean_category_scores: dict[str, float] = field(default_factory=dict)
    category_deltas: dict[str, float] = field(default_factory=dict)
    clean_track_a_results: list[TrackAResult] = field(default_factory=list)
    clean_track_b_results: list[TrackBResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
