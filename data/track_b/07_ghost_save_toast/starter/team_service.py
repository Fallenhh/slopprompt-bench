"""Team management service with an in-memory backing store snapshot."""

from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class TeamStore:
    """Simulated database / JSON store supporting reload and injected save failures."""

    _serialized: str = "[]"
    fail_next_save: bool = False

    def load(self) -> list[dict[str, str]]:
        return json.loads(self._serialized)

    def persist(self, members: list[dict[str, str]]) -> None:
        if self.fail_next_save:
            self.fail_next_save = False
            raise RuntimeError("Database write failed")
        self._serialized = json.dumps(members)


@dataclass
class TeamService:
    store: TeamStore = field(default_factory=TeamStore)
    members: list[dict[str, str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.reload()

    def reload(self) -> list[dict[str, str]]:
        self.members = self.store.load()
        return list(self.members)

    def list_members(self) -> list[dict[str, str]]:
        return list(self.members)

    def add_member(self, member_id: str, name: str, role: str = "member") -> dict[str, str]:
        record = {"id": member_id, "name": name, "role": role}
        self.members.append(record)
        self.store.persist(self.members)
        return record

    def remove_member(self, member_id: str) -> dict[str, object]:
        # BUG: checks name instead of id, does not persist to store, and always returns green success toast!
        self.members = [m for m in self.members if m["name"] != member_id]
        return {"ok": True, "level": "success", "toast": "Removed!"}
