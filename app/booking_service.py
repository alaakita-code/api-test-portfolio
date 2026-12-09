"""Booking rules and SQLite storage.

Rule: two bookings of the same room must not overlap.
A booking covers the half-open interval [start, end), so a booking that
starts exactly when another one ends is allowed.

Times are strings in the form YYYY-MM-DDTHH:MM. All parts are zero-padded,
so comparing two strings gives the same order as comparing the two times.
"""

import re
import sqlite3
from contextlib import closing
from datetime import datetime

TIME_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}")
TIME_FORMAT = "%Y-%m-%dT%H:%M"

SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  room     TEXT NOT NULL,
  start_at TEXT NOT NULL,
  end_at   TEXT NOT NULL,
  CHECK (end_at > start_at)
)
"""


class BookingError(Exception):
    """A rejected request. `status` is the HTTP status code to return."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def _require_time(payload, field):
    value = payload.get(field)
    if not isinstance(value, str) or not TIME_PATTERN.fullmatch(value):
        raise BookingError(422, "{} must use the format YYYY-MM-DDTHH:MM".format(field))
    try:
        datetime.strptime(value, TIME_FORMAT)
    except ValueError:
        raise BookingError(422, "{} is not a valid date and time".format(field)) from None
    return value


def validate(payload):
    """Return (room, start, end) or raise BookingError(422)."""
    if not isinstance(payload, dict):
        raise BookingError(422, "the request body must be a JSON object")
    room = payload.get("room")
    if not isinstance(room, str) or not room.strip():
        raise BookingError(422, "room is required")
    start = _require_time(payload, "start")
    end = _require_time(payload, "end")
    if end <= start:
        raise BookingError(422, "end must be later than start")
    # Surrounding spaces are removed so that "A" and "A " are the same room.
    return room.strip(), start, end


def find_conflict(connection, room, start, end):
    """Return True if the room already has a booking that overlaps [start, end)."""
    row = connection.execute(
        "SELECT 1 FROM bookings WHERE room = ? AND start_at < ? AND end_at > ? LIMIT 1",
        (room, end, start),
    ).fetchone()
    return row is not None


class BookingStore:
    """Bookings kept in one SQLite file. Each operation uses its own connection."""

    def __init__(self, db_path):
        self.db_path = str(db_path)
        with closing(self._connect()) as connection:
            connection.execute(SCHEMA)

    def _connect(self):
        # isolation_level=None: transactions are started and ended explicitly.
        return sqlite3.connect(self.db_path, timeout=10, isolation_level=None)

    def create_booking(self, payload):
        room, start, end = validate(payload)
        with closing(self._connect()) as connection:
            # IMMEDIATE takes the write lock before the overlap check, so no
            # other request can insert between the check and the insert.
            connection.execute("BEGIN IMMEDIATE")
            try:
                if find_conflict(connection, room, start, end):
                    raise BookingError(409, "the room is already booked for this period")
                cursor = connection.execute(
                    "INSERT INTO bookings (room, start_at, end_at) VALUES (?, ?, ?)",
                    (room, start, end),
                )
                connection.execute("COMMIT")
            except BaseException:
                connection.execute("ROLLBACK")
                raise
        return {"id": cursor.lastrowid, "room": room, "start": start, "end": end}

    def get_booking(self, booking_id):
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT id, room, start_at, end_at FROM bookings WHERE id = ?",
                (booking_id,),
            ).fetchone()
        if row is None:
            raise BookingError(404, "booking not found")
        return {"id": row[0], "room": row[1], "start": row[2], "end": row[3]}

    def delete_booking(self, booking_id):
        with closing(self._connect()) as connection:
            cursor = connection.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
        if cursor.rowcount == 0:
            raise BookingError(404, "booking not found")
