from input_router import InputRouter


def test_disconnect_does_not_shift_other_players_and_reconnect_restores_slot():
    router = InputRouter()
    assert router.connect("pad_a") == 1
    assert router.connect("pad_b") == 2

    router.disconnect("pad_a")
    assert router.get_player_slot("pad_a") is None
    # Player 2 must stay Player 2!
    assert router.get_player_slot("pad_b") == 2
    assert router.connected_slots() == {2: "pad_b"}

    # Reconnecting Player 1's controller restores slot 1 without disturbing slot 2
    assert router.connect("pad_a") == 1
    assert router.get_player_slot("pad_a") == 1
    assert router.get_player_slot("pad_b") == 2


def test_new_controller_does_not_steal_active_or_reserved_slot():
    router = InputRouter()
    router.connect("pad_a")
    router.connect("pad_b")
    router.disconnect("pad_a")

    slot_c = router.connect("pad_c")
    assert slot_c != 2
    assert router.get_player_slot("pad_b") == 2


def test_shared_action_routing_by_device_id():
    router = InputRouter()
    router.connect("pad_a")
    router.connect("pad_b")
    router.disconnect("pad_a")

    # Disconnected controller cannot trigger actions
    assert router.handle_action("pad_a", "jump") is None

    # Connected controller uses shared action name ("jump") and routes to stable slot 2
    evt = router.handle_action("pad_b", "jump")
    assert evt == {"player_slot": 2, "device_id": "pad_b", "action": "jump"}
