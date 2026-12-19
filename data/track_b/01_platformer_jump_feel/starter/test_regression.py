from player import Player


def test_basic_grounded_jump():
    p = Player(y=0.0, vy=0.0, on_ground=True)
    jumped = p.step(dt=1/60, on_ground=True, jump_pressed=True, jump_held=True)
    assert jumped is True
    assert p.vy < 0


def test_gravity_pulls_player_down():
    p = Player(y=-100.0, vy=0.0, on_ground=False)
    for _ in range(10):
        p.step(dt=1/60, on_ground=False, jump_pressed=False, jump_held=False)
    assert p.vy > 0
    assert p.y > -100.0


def test_no_infinite_midair_jumps():
    p = Player(y=0.0, vy=0.0, on_ground=True)
    assert p.step(dt=1/60, on_ground=True, jump_pressed=True, jump_held=True) is True
    # Wait well past any coyote window mid-air
    for _ in range(25):
        assert p.step(dt=1/60, on_ground=False, jump_pressed=False, jump_held=False) is False
    # Pressing jump way up in the air must NOT double-jump
    assert p.step(dt=1/60, on_ground=False, jump_pressed=True, jump_held=True) is False
