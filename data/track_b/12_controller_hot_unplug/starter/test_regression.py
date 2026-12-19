from input_router import InputRouter


def test_initial_controller_assignment():
    router = InputRouter()
    assert router.connect("pad_a") == 1
    assert router.connect("pad_b") == 2
    assert router.get_player_slot("pad_a") == 1
    assert router.get_player_slot("pad_b") == 2
    assert router.connected_slots() == {1: "pad_a", 2: "pad_b"}
