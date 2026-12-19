from feed import Post, query_feed


def test_query_feed_handles_empty_and_small_lists():
    empty = query_feed([])
    assert empty["items"] == []
    assert empty["total"] == 0
    assert empty["has_more"] is False

    posts = [Post(id="p1", title="First", tags=["art"], likes=5, created_at=100)]
    res = query_feed(posts)
    assert len(res["items"]) == 1
    assert res["total"] == 1
