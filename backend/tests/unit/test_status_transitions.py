from __future__ import annotations

import pytest

from app.models.enums import (
    ALLOWED_TRANSITIONS,
    BookingStatus,
    admin_allowed_targets,
    customer_can_cancel,
)

ALL_STATUSES = list(BookingStatus)

LEGAL = {
    (BookingStatus.PENDING, BookingStatus.CONFIRMED),
    (BookingStatus.PENDING, BookingStatus.CANCELLED),
    (BookingStatus.CONFIRMED, BookingStatus.IN_PROGRESS),
    (BookingStatus.CONFIRMED, BookingStatus.CANCELLED),
    (BookingStatus.IN_PROGRESS, BookingStatus.COMPLETED),
}


@pytest.mark.parametrize("source", ALL_STATUSES)
@pytest.mark.parametrize("target", ALL_STATUSES)
def test_transition_matrix_is_exact(source: BookingStatus, target: BookingStatus) -> None:
    assert (target in ALLOWED_TRANSITIONS[source]) is ((source, target) in LEGAL)


def test_no_transition_targets_pending() -> None:
    assert all(BookingStatus.PENDING not in targets for targets in ALLOWED_TRANSITIONS.values())


def test_terminal_statuses_are_final() -> None:
    assert ALLOWED_TRANSITIONS[BookingStatus.COMPLETED] == frozenset()
    assert ALLOWED_TRANSITIONS[BookingStatus.CANCELLED] == frozenset()


@pytest.mark.parametrize(
    ("status", "cancellable"),
    [
        (BookingStatus.PENDING, True),
        (BookingStatus.CONFIRMED, True),
        (BookingStatus.IN_PROGRESS, False),
        (BookingStatus.COMPLETED, False),
        (BookingStatus.CANCELLED, False),
    ],
)
def test_customer_can_cancel_only_before_work_starts(status: BookingStatus, cancellable: bool) -> None:
    assert customer_can_cancel(status) is cancellable


def test_admin_targets_are_sorted_and_match_the_matrix() -> None:
    for status in ALL_STATUSES:
        targets = admin_allowed_targets(status)
        assert targets == sorted(ALLOWED_TRANSITIONS[status], key=lambda s: s.value)
