from game_config import CURRENT_CONFIG, V1_CONFIG


def test_config_schema_intact():
    required = {
        "move_speed",
        "camera_zoom",
        "hud_theme",
        "crit_trail",
        "combo_chime_enabled",
        "shop_price_multiplier",
    }
    assert required.issubset(CURRENT_CONFIG.keys())
    assert CURRENT_CONFIG["move_speed"] > 0
    assert CURRENT_CONFIG["camera_zoom"] > 0
    assert CURRENT_CONFIG["shop_price_multiplier"] > 0
    assert V1_CONFIG["move_speed"] == 320.0
