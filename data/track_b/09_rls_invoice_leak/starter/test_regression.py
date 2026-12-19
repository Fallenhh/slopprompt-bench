from invoices import InvoiceStore


def test_owner_can_crud_own_invoices():
    store = InvoiceStore()
    inv = store.create_invoice("user_alice", {"user_id": "user_alice", "amount": 49, "memo": "Pro Plan"})
    assert inv["user_id"] == "user_alice"
    assert inv["amount"] == 49

    listed = store.list_invoices("user_alice")
    assert len(listed) == 1
    assert listed[0]["id"] == inv["id"]

    fetched = store.get_invoice("user_alice", inv["id"])
    assert fetched is not None
    assert fetched["memo"] == "Pro Plan"

    assert store.delete_invoice("user_alice", inv["id"]) is True
    assert store.list_invoices("user_alice") == []
