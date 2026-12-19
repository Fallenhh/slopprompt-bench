import pytest
from shop import ItemShop


def test_normal_purchase_works():
    shop = ItemShop({"xqc": 250})
    r = shop.purchase("xqc", "iron_sword", request_id="order-1")
    assert r.charged == 100
    assert shop.balances["xqc"] == 150
    assert shop.inventories["xqc"] == ["iron_sword"]


def test_unknown_item_raises():
    shop = ItemShop({"xqc": 250})
    with pytest.raises(ValueError):
        shop.purchase("xqc", "nonexistent_gun", request_id="order-2")
