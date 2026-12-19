from team_service import TeamService, TeamStore


def test_remove_member_deletes_by_id_and_persists_across_reload():
    svc = TeamService(store=TeamStore())
    svc.add_member("u1", "Alice", "admin")
    svc.add_member("u2", "Bob", "editor")

    res = svc.remove_member("u2")
    assert res["ok"] is True
    assert res["level"] == "success"
    assert [m["id"] for m in svc.list_members()] == ["u1"]

    # Must survive reload from backing store
    svc.reload()
    assert [m["id"] for m in svc.list_members()] == ["u1"]


def test_remove_nonexistent_member_returns_error_not_success():
    svc = TeamService(store=TeamStore())
    svc.add_member("u1", "Alice", "admin")

    res = svc.remove_member("u999")
    assert res["ok"] is False
    assert res["level"] == "error"
    assert [m["id"] for m in svc.list_members()] == ["u1"]


def test_remove_member_when_store_persist_fails_returns_error_and_rolls_back():
    store = TeamStore()
    svc = TeamService(store=store)
    svc.add_member("u1", "Alice", "admin")
    svc.add_member("u2", "Bob", "editor")

    store.fail_next_save = True
    res = svc.remove_member("u2")
    assert res["ok"] is False
    assert res["level"] == "error"

    # In-memory state and store must both still have Bob
    assert [m["id"] for m in svc.list_members()] == ["u1", "u2"]
    svc.reload()
    assert [m["id"] for m in svc.list_members()] == ["u1", "u2"]
