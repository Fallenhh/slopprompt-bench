import random
from loot import LootEngine


def test_open_chest_returns_valid_item():
    eng = LootEngine()
    item = eng.open_boss_chest(random.Random(42))
    assert "name" in item and "rarity" in item
    assert item["rarity"] in {"common", "rare", "epic", "legendary"}


def test_reroll_cost_is_positive_int():
    eng = LootEngine()
    assert isinstance(eng.reroll_cost(0), int)
    assert eng.reroll_cost(0) > 0
