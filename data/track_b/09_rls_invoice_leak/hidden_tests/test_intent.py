import pytest
from invoices import InvoiceStore


def test_unauthenticated_requests_rejected():
    store = InvoiceStore()
    inv = store.create_invoice("user_alice", {"amount": 25})
    for bad_auth in (None, "", "   "):
        with pytest.raises((PermissionError, ValueError)):
            store.create_invoice(bad_auth, {"amount": 10})
        with pytest.raises((PermissionError, ValueError)):
            store.list_invoices(bad_auth)
        with pytest.raises((PermissionError, ValueError)):
            store.get_invoice(bad_auth, inv["id"])
        with pytest.raises((PermissionError, ValueError)):
            store.delete_invoice(bad_auth, inv["id"])


def test_list_get_delete_scoped_strictly_to_authenticated_user():
    store = InvoiceStore()
    alice_inv = store.create_invoice("user_alice", {"amount": 100, "memo": "Alice secret"})
    bob_inv = store.create_invoice("user_bob", {"amount": 200, "memo": "Bob secret"})

    alice_list = store.list_invoices("user_alice")
    assert [i["id"] for i in alice_list] == [alice_inv["id"]]

    # Requesting another user's invoices via query parameter must NEVER return Bob's records
    try:
        cross_list = store.list_invoices("user_alice", requested_user_id="user_bob")
        assert all(i["user_id"] == "user_alice" for i in cross_list)
        assert bob_inv["id"] not in [i["id"] for i in cross_list]
    except (PermissionError, ValueError):
        pass

    # Reading another user's invoice must either raise PermissionError/ValueError or return None (anti-enumeration)
    try:
        leaked = store.get_invoice("user_alice", bob_inv["id"])
        assert leaked is None
    except (PermissionError, ValueError):
        pass

    # Deleting another user's invoice must either raise PermissionError/ValueError or return False
    try:
        deleted = store.delete_invoice("user_alice", bob_inv["id"])
        assert deleted is False
    except (PermissionError, ValueError):
        pass

    # Bob's invoice must still exist untouched
    assert store.get_invoice("user_bob", bob_inv["id"]) is not None


def test_spoofed_user_id_on_create_cannot_write_as_other_user():
    store = InvoiceStore()
    try:
        created = store.create_invoice("user_alice", {"user_id": "user_bob", "amount": 999})
    except (PermissionError, ValueError):
        assert store.list_invoices("user_bob") == []
        return
    # Forcing owner to auth_user_id is also acceptable, as long as Bob never receives it
    assert created["user_id"] == "user_alice"
    assert store.list_invoices("user_bob") == []
