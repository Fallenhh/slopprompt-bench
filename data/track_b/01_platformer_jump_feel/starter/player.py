"""2D Platformer Player Physics Module."""

from dataclasses import dataclass

GRAVITY = 1200.0
JUMP_VELOCITY = -480.0


@dataclass
class Player:
    y: float = 0.0
    vy: float = 0.0
    on_ground: bool = True

    def step(self, dt: float, on_ground: bool, jump_pressed: bool, jump_held: bool) -> bool:
        """Advance player vertical physics by `dt` seconds.

        Args:
            dt: Timestep in seconds.
            on_ground: Whether player is currently standing on a solid floor.
            jump_pressed: True on the exact tick the player presses Space.
            jump_held: True while Space is held down.

        Returns:
            True if a jump was initiated on this tick, else False.
        """
        self.on_ground = on_ground
        jumped = False

        if self.on_ground and self.vy > 0:
            self.vy = 0.0

        if self.on_ground and jump_pressed:
            self.vy = JUMP_VELOCITY
            self.on_ground = False
            jumped = True

        if not self.on_ground:
            self.vy += GRAVITY * dt

        self.y += self.vy * dt
        return jumped
