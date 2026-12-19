from game_config import CURRENT_CONFIG, V1_CONFIG


def test_reverted_v1_fields():
    assert CURRENT_CONFIG["move_speed"] == V1_CONFIG["move_speed"]
    assert CURRENT_CONFIG["camera_zoom"] == V1_CONFIG["camera_zoom"]
    assert CURRENT_CONFIG["hud_theme"] == V1_CONFIG["hud_theme"]


def test_preserved_v2_fields():
    assert CURRENT_CONFIG["crit_trail"] == "gold"
    assert CURRENT_CONFIG["combo_chime_enabled"] is True
    assert CURRENT_CONFIG["shop_price_multiplier"] == 2.0
