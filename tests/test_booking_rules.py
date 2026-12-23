"""Differential test of the overlap rule.

The service compares interval ends in SQL. The reference model below keeps the
set of occupied minutes per room. The two are written independently, so a
disagreement points to a defect in one of them.

Usage (run only this file):
    .\\.venv\\Scripts\\python.exe -m pytest tests/test_booking_rules.py
"""

import random

import pytest

from app.booking_service import BookingError, BookingStore

pytestmark = pytest.mark.booking

SEED = 20261210  # fixed, so a failure can be reproduced


def to_time(minute):
    return "2027-01-04T{:02d}:{:02d}".format(*divmod(minute, 60))


def test_random_periods_are_judged_the_same_as_by_the_reference_model(tmp_path):
    """BKG-15 (P1): 500 generated requests match the minute-set model."""
    generator = random.Random(SEED)
    store = BookingStore(tmp_path / "bookings.db")
    occupied = {"A": set(), "B": set(), "C": set(), "D": set()}
    accepted_count = 0

    for number in range(500):
        room = generator.choice(sorted(occupied))
        # Quarter-hour steps make adjacent periods common.
        start = generator.randrange(0, 23 * 60, 15)
        end = start + generator.choice([15, 30, 45, 60])
        minutes = set(range(start, end))
        expected = not (minutes & occupied[room])

        try:
            store.create_booking({"room": room, "start": to_time(start), "end": to_time(end)})
            accepted = True
        except BookingError as error:
            assert error.status == 409
            accepted = False

        assert accepted == expected, "request {}: {} {}-{}".format(number, room, start, end)
        if accepted:
            occupied[room] |= minutes
            accepted_count += 1

    # Guard against a data set that only exercises one outcome.
    assert 0 < accepted_count < 500


def test_random_updates_are_judged_the_same_as_by_the_reference_model(tmp_path):
    """BKG-32 (P1): 500 generated changes match the minute-set model."""
    generator = random.Random(SEED)
    store = BookingStore(tmp_path / "bookings.db")
    rooms = ["A", "B"]
    held = {}  # booking id -> (room, set of occupied minutes)

    def taken(room, ignore=None):
        return set().union(*(m for i, (r, m) in held.items() if r == room and i != ignore))

    def random_period():
        start = generator.randrange(0, 23 * 60, 15)
        end = start + generator.choice([15, 30, 45, 60])
        return generator.choice(rooms), start, end

    # Fill part of the day so that changes have something to collide with.
    while len(held) < 20:
        room, start, end = random_period()
        if not set(range(start, end)) & taken(room):
            body = {"room": room, "start": to_time(start), "end": to_time(end)}
            held[store.create_booking(body)["id"]] = (room, set(range(start, end)))

    accepted_count = 0
    for number in range(500):
        booking_id = generator.choice(sorted(held))
        room, start, end = random_period()
        expected = not set(range(start, end)) & taken(room, ignore=booking_id)
        body = {"room": room, "start": to_time(start), "end": to_time(end)}

        try:
            store.update_booking(booking_id, body)
            accepted = True
        except BookingError as error:
            assert error.status == 409
            accepted = False

        assert accepted == expected, "change {}: id {} to {} {}-{}".format(
            number, booking_id, room, start, end
        )
        if accepted:
            held[booking_id] = (room, set(range(start, end)))
            accepted_count += 1

    assert 0 < accepted_count < 500
