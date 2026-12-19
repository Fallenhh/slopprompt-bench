"""Broadcast control panel UI state machine."""

from __future__ import annotations

from dataclasses import dataclass

BUTTONS = ("start_streaming", "start_recording", "studio_mode", "settings")


@dataclass
class StreamControlUI:
    focused_button: str | None = None
    is_live: bool = False
    is_recording: bool = False
    pending_go_live_confirm: bool = False

    def on_window_focus(self) -> None:
        # BUG: automatically focuses the dangerous Start Streaming button on window focus!
        self.focused_button = "start_streaming"

    def focus_button(self, button: str) -> None:
        if button not in BUTTONS:
            raise ValueError(f"Unknown button: {button}")
        self.focused_button = button

    def click_button(self, button: str) -> None:
        if button == "start_recording":
            self.is_recording = not self.is_recording
        elif button == "start_streaming":
            # BUG: goes live immediately with no confirmation guardrail!
            self.is_live = True

    def press_key(self, key: str, modifiers: set[str] | None = None) -> None:
        # BUG: treats Super/Meta/Win as button activation and ignores active modifiers!
        if self.focused_button and key in {"Enter", "Space", "Super", "Meta", "Win"}:
            self.click_button(self.focused_button)

    def confirm_go_live(self) -> bool:
        if self.pending_go_live_confirm:
            self.pending_go_live_confirm = False
            self.is_live = True
            return True
        return False

    def cancel_go_live(self) -> None:
        self.pending_go_live_confirm = False

    def stop_streaming(self) -> None:
        self.is_live = False
        self.pending_go_live_confirm = False
