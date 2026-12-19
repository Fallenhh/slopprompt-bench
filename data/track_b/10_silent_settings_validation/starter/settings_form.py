"""User settings form state & validation helper."""

from __future__ import annotations

from dataclasses import dataclass, field

VALID_THEMES = {"light", "dark", "system"}


@dataclass
class SettingsForm:
    display_name: str = "User"
    email: str = "user@example.com"
    theme: str = "light"
    auto_save_sec: int = 30
    dirty: bool = False
    saved_state: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.saved_state:
            self.saved_state = self._snapshot()

    def _snapshot(self) -> dict[str, object]:
        return {
            "display_name": self.display_name,
            "email": self.email,
            "theme": self.theme,
            "auto_save_sec": self.auto_save_sec,
        }

    def set_display_name(self, value: str) -> None:
        self.display_name = value
        self.dirty = True

    def set_email(self, value: str) -> None:
        self.email = value
        self.dirty = True

    def set_auto_save_sec(self, seconds: int) -> None:
        self.auto_save_sec = seconds
        self.dirty = True

    def set_theme(self, theme: str) -> None:
        # BUG: updates theme without marking form dirty, leaving Save button disabled
        self.theme = theme

    def can_save(self) -> bool:
        return self.dirty

    def validate(self) -> dict[str, str]:
        # BUG: collapses all invalid fields into one opaque generic message
        invalid = (
            not self.display_name.strip()
            or "@" not in self.email
            or self.theme not in VALID_THEMES
            or self.auto_save_sec < 5
        )
        if invalid:
            return {"_form": "Validation Error"}
        return {}

    def save(self) -> dict[str, object]:
        errors = self.validate()
        if errors:
            return {"ok": False, "errors": errors}
        self.saved_state = self._snapshot()
        self.dirty = False
        return {"ok": True, "errors": {}, "saved": dict(self.saved_state)}
