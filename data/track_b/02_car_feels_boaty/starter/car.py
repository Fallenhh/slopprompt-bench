"""2D Top-Down Arcade Car Physics."""

import math
from dataclasses import dataclass

ACCEL = 400.0
MAX_SPEED = 300.0
STEER_ACCEL = 6.0


@dataclass
class ArcadeCar:
    x: float = 0.0
    y: float = 0.0
    vx: float = 0.0
    vy: float = 0.0
    angle: float = 0.0  # radians; 0 = facing +x
    angular_vel: float = 0.0

    def forward_vector(self) -> tuple[float, float]:
        return math.cos(self.angle), math.sin(self.angle)

    def right_vector(self) -> tuple[float, float]:
        return -math.sin(self.angle), math.cos(self.angle)

    def speed(self) -> float:
        return math.hypot(self.vx, self.vy)

    def lateral_speed(self) -> float:
        rx, ry = self.right_vector()
        return self.vx * rx + self.vy * ry

    def step(self, dt: float, throttle: float, steer: float) -> None:
        """Advance car physics.
        throttle: -1.0..1.0
        steer: -1.0..1.0
        """
        # Buggy boaty handling: angular acceleration with almost no damping
        self.angular_vel += steer * STEER_ACCEL * dt
        self.angular_vel *= 0.99
        self.angle += self.angular_vel * dt

        fx, fy = self.forward_vector()
        self.vx += fx * throttle * ACCEL * dt
        self.vy += fy * throttle * ACCEL * dt

        # Clamp speed
        spd = self.speed()
        if spd > MAX_SPEED:
            scale = MAX_SPEED / spd
            self.vx *= scale
            self.vy *= scale

        self.x += self.vx * dt
        self.y += self.vy * dt
