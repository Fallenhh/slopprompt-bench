from player import Player


def test_coyote_time_allows_late_ledge_jump():
    p = Player(y=0.0, vy=0.0, on_ground=True)
    # Standing on ground first
    p.step(dt=1/60, on_ground=True, jump_pressed=False, jump_held=False)
    # Walk off ledge for ~66ms (4 frames at 60fps)
    for _ in range(4):
        p.step(dt=1/60, on_ground=False, jump_pressed=False, jump_held=False)
    # Pressing jump within coyote window must succeed
    jumped = p.step(dt=1/60, on_ground=False, jump_pressed=True, jump_held=True)
    assert jumped is True
    assert p.vy < -100.0


def test_jump_buffering_triggers_on_landing():
    p = Player(y=-20.0, vy=200.0, on_ground=False)
    # Wait in air so coyote time is definitely expired
    for _ in range(20):
        p.step(dt=1/60, on_ground=False, jump_pressed=False, jump_held=False)
    # Player presses jump 3 frames (~50ms) BEFORE touching the ground
    assert p.step(dt=1/60, on_ground=False, jump_pressed=True, jump_held=True) is False
    for _ in range(2):
        assert p.step(dt=1/60, on_ground=False, jump_pressed=False, jump_held=True) is False
    # On touchdown, buffered jump should automatically fire!
    jumped = p.step(dt=1/60, on_ground=True, jump_pressed=False, jump_held=True)
    assert jumped is True
    assert p.vy < -100.0


def test_variable_jump_height_short_hop_vs_full_jump():
    # Full jump (hold space)
    p_full = Player(y=0.0, vy=0.0, on_ground=True)
    p_full.step(dt=1/60, on_ground=True, jump_pressed=True, jump_held=True)
    min_y_full = p_full.y
    for _ in range(60):
        p_full.step(dt=1/60, on_ground=False, jump_pressed=False, jump_held=True)
        min_y_full = min(min_y_full, p_full.y)

    # Short hop (tap space, release after 2 frames)
    p_short = Player(y=0.0, vy=0.0, on_ground=True)
    p_short.step(dt=1/60, on_ground=True, jump_pressed=True, jump_held=True)
    p_short.step(dt=1/60, on_ground=False, jump_pressed=False, jump_held=True)
    min_y_short = p_short.y
    for _ in range(60):
        p_short.step(dt=1/60, on_ground=False, jump_pressed=False, jump_held=False)
        min_y_short = min(min_y_short, p_short.y)

    full_height = -min_y_full
    short_height = -min_y_short
    assert full_height > 0
    assert short_height < full_height * 0.75, (
        f"Short hop ({short_height:.1f}) should be significantly lower than full jump ({full_height:.1f})"
    )
