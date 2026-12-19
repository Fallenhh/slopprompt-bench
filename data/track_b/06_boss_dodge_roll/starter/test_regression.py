from combat import Knight


def test_standing_knight_takes_damage():
    k = Knight()
    dmg = k.take_damage(25)
    assert dmg == 25
    assert k.hp == 75


def test_knight_starts_healthy():
    k = Knight()
    assert k.hp == 100
    assert k.stamina == 100.0
