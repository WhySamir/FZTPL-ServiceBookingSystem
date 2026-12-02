from __future__ import annotations

from dataclasses import dataclass

from fastapi import Query

from app.schemas.common import Page


@dataclass
class Pagination:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


def pagination(
    page: int = Query(1, ge=1, description="1-based page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
) -> Pagination:
    return Pagination(page=page, page_size=page_size)


def to_page(items: list, total: int, pg: Pagination) -> Page:
    pages = (total + pg.page_size - 1) // pg.page_size if total else 0
    return Page(items=items, total=total, page=pg.page, page_size=pg.page_size, pages=pages)
