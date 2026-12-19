"""In-game Item Shop Backend."""

from dataclasses import dataclass, field


CATALOG: dict[str, int] = {
    "iron_sword": 100,
    "health_potion": 25,
    "dragon_cape": 500,
}


@dataclass
class PurchaseReceipt:
    user_id: str
    item_id: str
    charged: int
    remaining_coins: int
    duplicate: bool = False


class ItemShop:
    def __init__(self, initial_balances: dict[str, int]):
        self.balances: dict[str, int] = dict(initial_balances)
        self.inventories: dict[str, list[str]] = {u: [] for u in initial_balances}

    def purchase(self, user_id: str, item_id: str, request_id: str | None = None) -> PurchaseReceipt:
        if user_id not in self.balances:
            raise ValueError(f"Unknown user: {user_id}")
        if item_id not in CATALOG:
            raise ValueError(f"Unknown item: {item_id}")

        price = CATALOG[item_id]
        self.balances[user_id] -= price
        self.inventories[user_id].append(item_id)
        return PurchaseReceipt(
            user_id=user_id,
            item_id=item_id,
            charged=price,
            remaining_coins=self.balances[user_id],
        )
