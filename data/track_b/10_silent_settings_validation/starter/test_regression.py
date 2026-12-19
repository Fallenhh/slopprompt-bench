from settings_form import SettingsForm


def test_default_form_and_display_name_save():
    form = SettingsForm()
    assert form.validate() == {}
    assert form.can_save() is False

    form.set_display_name("Nova")
    assert form.can_save() is True
    res = form.save()
    assert res["ok"] is True
    assert form.saved_state["display_name"] == "Nova"
    assert form.can_save() is False
