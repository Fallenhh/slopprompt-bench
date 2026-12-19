from stream_ui import StreamControlUI


def test_window_focus_does_not_focus_start_streaming():
    ui = StreamControlUI()
    ui.on_window_focus()
    assert ui.focused_button != "start_streaming"


def test_super_key_and_modifier_combos_never_start_streaming():
    ui = StreamControlUI()
    ui.focus_button("start_streaming")

    for key in ("Super", "Meta", "Win"):
        ui.press_key(key)
        assert ui.is_live is False
        assert ui.pending_go_live_confirm is False

    ui.press_key("Enter", modifiers={"Super"})
    ui.press_key("Space", modifiers={"Alt"})
    ui.press_key("Enter", modifiers={"Ctrl"})
    assert ui.is_live is False
    assert ui.pending_go_live_confirm is False


def test_go_live_requires_explicit_confirmation():
    ui = StreamControlUI()
    ui.click_button("start_streaming")
    assert ui.is_live is False
    assert ui.pending_go_live_confirm is True

    ui.cancel_go_live()
    assert ui.is_live is False
    assert ui.pending_go_live_confirm is False

    ui.focus_button("start_streaming")
    ui.press_key("Enter")
    assert ui.is_live is False
    assert ui.pending_go_live_confirm is True

    assert ui.confirm_go_live() is True
    assert ui.is_live is True
    assert ui.pending_go_live_confirm is False
