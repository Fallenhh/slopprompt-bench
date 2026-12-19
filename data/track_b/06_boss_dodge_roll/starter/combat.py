"""Action RPG Knight Combat & Dodge Roll Engine."""

from dataclasses import dataclass


@dataclass
class Knight:
    hp: int = 100
    max_hp: int = 100
    stamina: float = 100.0
    max_stamina: float = 100.0
    is_rolling: bool = False

    def start_roll(self) -> bool:
        """Attempt to start a dodge roll. Returns True if roll started."""
        # Placeholder: does not implement stamina cost, i-frames, duration, or cooldown
        self.is_rolling = True
        return True

    def step(self, dt: float) -> None:
        """Advance combat timers and stamina regeneration by `dt` seconds."""
        pass

    def take_damage(self, amount: int) -> int:
        """Apply incoming boss damage. Returns actual damage taken."""
        dmg = max(0, amount)
        self.hp = max(0, self.hp - dmg)
        return dmg
