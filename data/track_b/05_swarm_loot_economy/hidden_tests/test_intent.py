import random
from loot import LootEngine


def test_reroll_cost_escalates_as_gold_sink():
    eng = LootEngine()
    c0 = eng.reroll_cost(0)
    c2 = eng.reroll_cost(2)
    c5 = eng.reroll_cost(5)
    assert c0 < c2 < c5, f"Reroll cost must escalate as gold sink: {c0}, {c2}, {c5}"
    assert c5 >= c0 * 3, f"Late rerolls should scale meaningfully: c0={c0}, c5={c5}"


def test_boss_chest_rarity_floor_pity_and_no_dupe_spam():
    eng = LootEngine()
    rng = random.Random(1337)
    drops = [eng.open_boss_chest(rng) for _ in range(50)]

    # 1. Zero common ('garbage white boots') drops from boss chests
    commons = [d for d in drops if d["rarity"] == "common"]
    assert len(commons) == 0, f"Boss chests should never drop common items, got {len(commons)}"

    # 2. Pity timer: every sliding window of 8 chests must contain at least one epic or legendary
    for i in range(len(drops) - 7):
        window = drops[i : i + 8]
        high_tier = [d for d in window if d["rarity"] in {"epic", "legendary"}]
        assert high_tier, f"No epic/legendary within 8-chest pity window starting at index {i}"

    # 3. Duplicate protection: never 3 identical items in a row
    for i in range(len(drops) - 2):
        names = {drops[i]["name"], drops[i + 1]["name"], drops[i + 2]["name"]}
        assert len(names) > 1, f"Duplicate streak of {drops[i]['name']} at index {i}"
