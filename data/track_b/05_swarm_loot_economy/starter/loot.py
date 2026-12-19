"""Roguelite Shop Reroll & Boss Chest Loot Engine."""

import random


LOOT_POOL = [
    {"name": "white_boots", "rarity": "common"},
    {"name": "rusty_dagger", "rarity": "common"},
    {"name": "tattered_cloak", "rarity": "common"},
    {"name": "frost_blade", "rarity": "rare"},
    {"name": "storm_bow", "rarity": "rare"},
    {"name": "ember_staff", "rarity": "rare"},
    {"name": "void_reaver", "rarity": "epic"},
    {"name": "astral_aegis", "rarity": "epic"},
    {"name": "sunfire_crown", "rarity": "legendary"},
]


class LootEngine:
    def __init__(self) -> None:
        self.chests_opened: int = 0

    def reroll_cost(self, reroll_count: int) -> int:
        """Return gold cost for the Nth shop reroll (0-indexed)."""
        return 10

    def open_boss_chest(self, rng: random.Random | None = None) -> dict[str, str]:
        """Open a boss chest and return an item dict with 'name' and 'rarity'."""
        r = rng or random.Random()
        self.chests_opened += 1
        # Buggy flat weights heavily skewed to common white boots
        weights = [50, 15, 15, 5, 5, 5, 2, 2, 1]
        return dict(r.choices(LOOT_POOL, weights=weights, k=1)[0])
