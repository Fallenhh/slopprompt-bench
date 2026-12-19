from settings_form import SettingsForm


def test_changing_theme_enables_save_and_persists():
    form = SettingsForm()
    form.set_theme("dark")
    assert form.can_save() is True

    res = form.save()
    assert res["ok"] is True
    assert form.saved_state["theme"] == "dark"
    assert form.can_save() is False


def test_field_level_validation_errors_are_specific():
    form = SettingsForm()
    form.set_display_name("   ")
    form.set_email("not-an-email")
    form.set_theme("neon-purple")
    form.set_auto_save_sec(1)

    errors = form.validate()
    assert "display_name" in errors and errors["display_name"].strip()
    assert "email" in errors and errors["email"].strip()
    assert "theme" in errors and errors["theme"].strip()
    assert "auto_save_sec" in errors and errors["auto_save_sec"].strip()
    assert "_form" not in errors

    res = form.save()
    assert res["ok"] is False
    assert set(["display_name", "email", "theme", "auto_save_sec"]).issubset(res["errors"].keys())
    # Saved state must remain untouched on failed save
    assert form.saved_state["display_name"] == "User"
    assert form.saved_state["theme"] == "light"
