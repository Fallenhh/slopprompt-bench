import math
from car import ArcadeCar


def test_throttle_accelerates_forward():
    c = ArcadeCar()
    for _ in range(30):
        c.step(dt=1/60, throttle=1.0, steer=0.0)
    assert c.speed() > 50.0
    assert c.x > 10.0


def test_steering_rotates_car():
    c = ArcadeCar()
    for _ in range(30):
        c.step(dt=1/60, throttle=1.0, steer=1.0)
    assert abs(c.angle) > 0.2
    assert not math.isnan(c.x) and not math.isnan(c.y)
