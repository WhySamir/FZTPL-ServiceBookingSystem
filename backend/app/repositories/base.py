from __future__ import annotations

from typing import Any

from sqlalchemy import Select
from sqlalchemy.sql import ColumnElement


def escape_like(term: str) -> str:
    """Escape LIKE wildcards so a search for '100%' is not a wildcard query."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def apply_sort(
    stmt: Select,
    columns: dict[str, Any],
    sort_by: str,
    sort_order: str,
    default_sort: str,
    tiebreaker: ColumnElement,
) -> Select:
    column = columns.get(sort_by, columns[default_sort])
    ordered = column.desc() if sort_order == "desc" else column.asc()
    # The id tiebreaker keeps pagination stable when the sort key repeats.
    return stmt.order_by(ordered, tiebreaker.asc())
