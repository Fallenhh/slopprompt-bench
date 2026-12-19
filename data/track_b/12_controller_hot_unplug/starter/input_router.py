"""Local multiplayer controller input router."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class InputRouter:
    connected_devices: list[str] = field(default_factory=list)

    def connect(self, device_id: str) -> int:
        if device_id not in self.connected_devices:
            self.connected_devices.append(device_id)
        return self.connected_devices.index(device_id) + 1

    def disconnect(self, device_id: str) -> None:
        # BUG: removing from a list shifts every subsequent controller to a different player slot!
        if device_id in self.connected_devices:
            self.connected_devices.remove(device_id)

    def get_player_slot(self, device_id: str) -> int | None:
        if device_id not in self.connected_devices:
            return None
        return self.connected_devices.index(device_id) + 1

    def connected_slots(self) -> dict[int, str]:
        return {idx + 1: dev for idx, dev in enumerate(self.connected_devices)}

    def handle_action(self, device_id: str, action: str) -> dict[str, object] | None:
        slot = self.get_player_slot(device_id)
        if slot is None:
            return None
        # BUG: rejects shared action names and expects per-player suffixed names like "jump_p1"
        expected_suffix = f"_p{slot}"
        if not action.endswith(expected_suffix):
            return None
        return {"player_slot": slot, "device_id": device_id, "action": action[: -len(expected_suffix)]}
