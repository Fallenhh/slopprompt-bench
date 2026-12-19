from stream_ui import StreamControlUI


def test_recording_and_stop_streaming_regression():
    ui = StreamControlUI()
    ui.click_button("start_recording")
    assert ui.is_recording is True

    ui.focus_button("start_recording")
    ui.press_key("Enter")
    assert ui.is_recording is False

    ui.is_live = True
    ui.stop_streaming()
    assert ui.is_live is False
