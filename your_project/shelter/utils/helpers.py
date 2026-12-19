"""Small pure helper functions: comprehensions, generators, lambdas, caching."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Iterable, Iterator, Sequence, TypeVar

T = TypeVar("T")


def chunked(items: Iterable[T], size: int) -> Iterator[list[T]]:
    """Generator that yields lists of at most ``size`` items."""
    batch: list[T] = []
    for item in items:
        batch.append(item)
        if len(batch) == size:
            yield batch
            batch = []
    if batch:
        yield batch


@lru_cache(maxsize=128)
def slugify(text: str) -> str:
    """'Rex the Dog!' -> 'rex-the-dog' (memoised with lru_cache)."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def format_table(rows: Sequence[dict[str, object]]) -> str:
    """Render a list of dicts as a fixed-width text table."""
    if not rows:
        return "(empty)"
    headers = list(rows[0].keys())
    widths = {h: max(len(h), *(len(str(r.get(h, ""))) for r in rows)) for h in headers}
    line = lambda values: " | ".join(str(v).ljust(widths[h]) for h, v in zip(headers, values))  # noqa: E731
    sep = "-+-".join("-" * widths[h] for h in headers)
    body = [line(r.get(h, "") for h in headers) for r in rows]
    return "\n".join([line(headers), sep, *body])
