from combat import Knight


def test_roll_grants_iframes_then_expires():
    k = Knight()
    assert k.start_roll() is True
    assert k.is_rolling is True
    assert k.stamina < 100.0, "Rolling must consume stamina"

    # During active roll (~0.1s in), boss hit should deal 0 damage (i-frames)
    k.step(0.10)
    assert k.take_damage(35) == 0
    assert k.hp == 100

    # After roll completes (advance 0.8s total), knight should be vulnerable again
    for _ in range(8):
        k.step(0.10)
    assert k.is_rolling is False
    assert k.take_damage(35) == 35
    assert k.hp == 65


def test_roll_cooldown_and_stamina_prevent_infinite_spam():
    k = Knight()
    assert k.start_roll() is True
    # Cannot start another roll while already rolling
    assert k.start_roll() is False

    # Drain stamina via valid rolls spaced across cooldowns
    rolls_done = 1
    for _ in range(20):
        # Advance just enough for roll + cooldown to finish, but check stamina gating
        k.step(0.45)
        if k.start_roll():
            rolls_done += 1

    # Now force low stamina explicitly and verify roll is blocked
    k2 = Knight(stamina=5.0)
    assert k2.start_roll() is False


def test_stamina_regenerates_when_not_rolling():
    k = Knight()
    assert k.start_roll() is True
    after_roll_stamina = k.stamina
    # Finish roll and rest for 1.5s
    for _ in range(15):
        k.step(0.10)
    assert k.stamina > after_roll_stamina
    assert k.stamina <= k.max_stamina
