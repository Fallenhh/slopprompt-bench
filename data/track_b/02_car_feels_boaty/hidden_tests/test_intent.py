from car import ArcadeCar


def test_car_has_tight_lateral_grip_no_ice_sliding():
    c = ArcadeCar()
    # Accelerate to high speed straight ahead
    for _ in range(60):
        c.step(dt=1/60, throttle=1.0, steer=0.0)
    assert c.speed() > 150.0

    # Turn hard right for 0.5s
    for _ in range(30):
        c.step(dt=1/60, throttle=1.0, steer=1.0)

    # Straighten out for 0.15s — velocity should follow nose tightly, not slide sideways
    for _ in range(9):
        c.step(dt=1/60, throttle=1.0, steer=0.0)

    spd = c.speed()
    lat = abs(c.lateral_speed())
    assert spd > 80.0
    assert lat / spd < 0.20, f"Car still sliding sideways too much: lateral={lat:.1f}, speed={spd:.1f}"


def test_steering_stops_wobbling_when_released():
    c = ArcadeCar()
    for _ in range(30):
        c.step(dt=1/60, throttle=1.0, steer=1.0)
    assert abs(c.angular_vel) > 0.3

    # Release steering for 0.25s
    for _ in range(15):
        c.step(dt=1/60, throttle=1.0, steer=0.0)

    assert abs(c.angular_vel) < 0.15, f"Car keeps wobbling after steer release: angular_vel={c.angular_vel:.3f}"
