from team_service import TeamService, TeamStore


def test_add_list_and_reload_members():
    store = TeamStore()
    svc = TeamService(store=store)
    svc.add_member("u1", "Alice", "admin")
    svc.add_member("u2", "Bob", "editor")

    assert len(svc.list_members()) == 2
    svc.reload()
    names = [m["name"] for m in svc.list_members()]
    assert names == ["Alice", "Bob"]
