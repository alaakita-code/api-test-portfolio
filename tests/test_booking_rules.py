"""Differential test of the overlap rule.

The service compares interval ends in SQL. The reference model below keeps the
set of occupied minutes per room. The two are written independently, so a
disagreement points to a defect in one of them.

Usage (run only this file):
    .\\.venv\\Scripts\\python.exe -m pytest tests/test_booking_rules.py
"""

import random

from app.booking_service import BookingError, BookingStore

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
