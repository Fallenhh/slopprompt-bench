"""Gallery feed query helper."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Post:
    id: str
    title: str
    tags: list[str] = field(default_factory=list)
    likes: int = 0
    created_at: int = 0


def query_feed(
    posts: list[Post],
    *,
    page: int = 1,
    page_size: int = 20,
    query: str = "",
    sort_by: str = "newest",
) -> dict[str, object]:
    """Query gallery posts.

    BUG: ignores pagination, query filtering, sorting, and url_params, dumping every post at once.
    """
    return {
        "items": list(posts),
        "total": len(posts),
        "page": 1,
        "page_size": len(posts),
        "has_more": False,
        "url_params": {},
    }
