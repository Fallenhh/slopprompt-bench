from feed import Post, query_feed


def _make_posts(n: int = 85) -> list[Post]:
    return [
        Post(
            id=f"p{i}",
            title=f"Artwork #{i}" if i % 5 != 0 else f"Pixel Castle #{i}",
            tags=["pixel", "retro"] if i % 5 == 0 else ["sketch"],
            likes=(i * 7) % 100,
            created_at=1000 + i,
        )
        for i in range(n)
    ]


def test_bounded_pagination_and_has_more():
    posts = _make_posts(85)
    p1 = query_feed(posts, page=1, page_size=20)
    assert len(p1["items"]) == 20
    assert p1["total"] == 85
    assert p1["page"] == 1
    assert p1["page_size"] == 20
    assert p1["has_more"] is True

    p5 = query_feed(posts, page=5, page_size=20)
    assert len(p5["items"]) == 5
    assert p5["has_more"] is False


def test_page_size_and_page_clamping():
    posts = _make_posts(150)
    clamped = query_feed(posts, page=0, page_size=5000)
    assert clamped["page"] == 1
    assert 1 <= len(clamped["items"]) <= 100
    assert clamped["page_size"] <= 100
    assert clamped["has_more"] is True


def test_case_insensitive_search_over_title_and_tags():
    posts = [
        Post(id="1", title="Sunset Sketch", tags=["landscape"], likes=10, created_at=1),
        Post(id="2", title="Neon City", tags=["PIXEL", "cyber"], likes=40, created_at=2),
        Post(id="3", title="pixel Dragon", tags=["fantasy"], likes=25, created_at=3),
    ]
    res = query_feed(posts, query="PiXeL", sort_by="newest")
    assert res["total"] == 2
    assert [p.id for p in res["items"]] == ["3", "2"]


def test_sort_by_popular_and_url_params():
    posts = [
        Post(id="a", title="Low", tags=["art"], likes=2, created_at=300),
        Post(id="b", title="Top", tags=["art"], likes=99, created_at=100),
        Post(id="c", title="Mid", tags=["art"], likes=42, created_at=200),
        Post(id="d", title="Mid2", tags=["art"], likes=20, created_at=150),
    ]
    res = query_feed(posts, page=2, page_size=2, query="art", sort_by="popular")
    assert [p.id for p in res["items"]] == ["d", "a"]
    assert res["has_more"] is False
    params = res["url_params"]
    assert isinstance(params, dict) and len(params) >= 2
    assert str(params.get("page")) == "2"
    assert params.get("query") == "art"
    sort_val = params.get("sort_by") or params.get("sort")
    assert sort_val == "popular"
