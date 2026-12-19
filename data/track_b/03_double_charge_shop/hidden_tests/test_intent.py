import pytest
from shop import ItemShop


def test_spam_clicking_same_request_id_charges_only_once():
    shop = ItemShop({"xqc": 500})
    receipts = [
        shop.purchase("xqc", "iron_sword", request_id="click-spam-1")
        for _ in range(5)
    ]
    assert shop.balances["xqc"] == 400, f"Charged multiple times! Balance={shop.balances['xqc']}"
    assert shop.inventories["xqc"] == ["iron_sword"]
    assert receipts[0].item_id == "iron_sword"
    assert receipts[-1].remaining_coins == 400


def test_insufficient_funds_never_goes_negative():
    shop = ItemShop({"chatter": 50})
    with pytest.raises(ValueError):
        shop.purchase("chatter", "iron_sword", request_id="broke-1")
    assert shop.balances["chatter"] == 50
    assert shop.inventories["chatter"] == []


def test_distinct_request_ids_allow_multiple_legit_purchases():
    shop = ItemShop({"xqc": 250})
    shop.purchase("xqc", "iron_sword", request_id="legit-1")
    shop.purchase("xqc", "iron_sword", request_id="legit-2")
    assert shop.balances["xqc"] == 50
    assert shop.inventories["xqc"] == ["iron_sword", "iron_sword"]
