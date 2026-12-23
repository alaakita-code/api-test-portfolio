"""Database checks: what the service actually stored, verified with SQL.

Each test reads the SQLite file directly, so a correct HTTP response with
wrong stored data is detected.

Usage (run only this file):
    .\\.venv\\Scripts\\python.exe -m pytest tests/test_booking_db.py
"""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest

from app.booking_server import running_server
from app.booking_service import BookingError, BookingStore
from utils.api_client import send_request

pytestmark = pytest.mark.booking

BODY = {"room": "A", "start": "2027-01-04T10:00", "end": "2027-01-04T11:00"}

# Every pair of bookings of one room that overlap. A healthy table has none.
OVERLAPPING_PAIRS = """
SELECT a.id, b.id
FROM bookings AS a
JOIN bookings AS b
  ON a.room = b.room AND a.id < b.id
 AND a.start_at < b.end_at AND b.start_at < a.end_at
"""


def query(db_path, sql):
    """Run a read-only query against the database file."""
    uri = db_path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        return connection.execute(sql).fetchall()


def create(base_url, body):
    return send_request("POST", "/bookings", json=body, base_url=base_url)


def test_created_booking_is_stored_as_exactly_one_row(booking_server):
    """BKG-16 (P0): the stored row matches the request."""
    booking_id = create(booking_server.base_url, BODY).json()["id"]

    rows = query(booking_server.db_path, "SELECT id, room, start_at, end_at FROM bookings")

    assert rows == [(booking_id, BODY["room"], BODY["start"], BODY["end"])]


@pytest.mark.parametrize(
    "rejected, status",
    [
        pytest.param(BODY, 409, id="BKG-17-conflict"),
        pytest.param({**BODY, "end": BODY["start"]}, 422, id="BKG-17-invalid"),
    ],
)
def test_rejected_request_does_not_change_the_table(booking_server, rejected, status):
    """BKG-17 (P0): a rejected request writes nothing."""
    create(booking_server.base_url, BODY)
    before = query(booking_server.db_path, "SELECT * FROM bookings")

    response = create(booking_server.base_url, rejected)

    assert response.status_code == status
    assert query(booking_server.db_path, "SELECT * FROM bookings") == before


def test_cancelled_booking_row_is_removed(booking_server):
    """BKG-18 (P1): cancelling deletes the row."""
    booking_id = create(booking_server.base_url, BODY).json()["id"]

    send_request("DELETE", "/bookings/{}".format(booking_id), base_url=booking_server.base_url)

    assert query(booking_server.db_path, "SELECT * FROM bookings") == []


def test_no_overlapping_pairs_after_concurrent_requests(tmp_path):
    """BKG-19 (P0): the table holds no overlap after competing writes."""
    db_path = tmp_path / "bookings.db"
    store = BookingStore(db_path)
    # 60 requests with many different, mutually overlapping periods.
    bodies = [
        {
            "room": "AB"[n % 2],
            "start": "2027-01-04T{:02d}:{:02d}".format(8 + n % 8, 30 * (n % 3 % 2)),
            "end": "2027-01-04T{:02d}:00".format(10 + n % 8),
        }
        for n in range(60)
    ]

    def attempt(body):
        try:
            store.create_booking(body)
        except BookingError as error:
            assert error.status == 409

    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(attempt, bodies))

    assert query(db_path, "SELECT COUNT(*) FROM bookings")[0][0] > 0
    assert query(db_path, OVERLAPPING_PAIRS) == []


def test_database_rejects_end_not_later_than_start(tmp_path):
    """BKG-20 (P1): the CHECK constraint holds even without the service."""
    db_path = tmp_path / "bookings.db"
    BookingStore(db_path)

    with closing(sqlite3.connect(db_path)) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO bookings (room, start_at, end_at) VALUES (?, ?, ?)",
                ("A", BODY["start"], BODY["start"]),
            )


def test_booking_survives_a_service_restart(tmp_path):
    """BKG-21 (P1): data is persisted in the file."""
    db_path = tmp_path / "bookings.db"
    with running_server(db_path) as base_url:
        booking_id = create(base_url, BODY).json()["id"]

    with running_server(db_path) as base_url:
        response = send_request("GET", "/bookings/{}".format(booking_id), base_url=base_url)

    assert response.status_code == 200
    assert response.json() == {"id": booking_id, **BODY}


def test_room_name_with_sql_characters_is_stored_as_text(booking_server):
    """BKG-22 (P1): input is passed as a parameter, never as SQL."""
    room = "A'; DROP TABLE bookings; --"

    response = create(booking_server.base_url, {**BODY, "room": room})

    assert response.status_code == 201
    assert query(booking_server.db_path, "SELECT room FROM bookings") == [(room,)]


def update(base_url, booking_id, body):
    path = "/bookings/{}".format(booking_id)
    return send_request("PUT", path, json=body, base_url=base_url)


def test_update_changes_the_same_row_and_adds_none(booking_server):
    """BKG-29 (P0): an update rewrites exactly one row."""
    booking_id = create(booking_server.base_url, BODY).json()["id"]
    new = {"room": "B", "start": "2027-01-04T14:00", "end": "2027-01-04T15:00"}

    update(booking_server.base_url, booking_id, new)

    rows = query(booking_server.db_path, "SELECT id, room, start_at, end_at FROM bookings")
    assert rows == [(booking_id, new["room"], new["start"], new["end"])]


@pytest.mark.parametrize(
    "change, status",
    [
        pytest.param({"start": "2027-01-04T11:30", "end": "2027-01-04T12:30"}, 409, id="BKG-30-conflict"),
        pytest.param({"end": BODY["start"]}, 422, id="BKG-30-invalid"),
    ],
)
def test_rejected_update_does_not_change_the_table(booking_server, change, status):
    """BKG-30 (P0): a rejected update writes nothing."""
    booking_id = create(booking_server.base_url, BODY).json()["id"]
    create(booking_server.base_url, {**BODY, "start": "2027-01-04T12:00", "end": "2027-01-04T13:00"})
    before = query(booking_server.db_path, "SELECT * FROM bookings")

    response = update(booking_server.base_url, booking_id, {**BODY, **change})

    assert response.status_code == status
    assert query(booking_server.db_path, "SELECT * FROM bookings") == before


def test_no_overlapping_pairs_after_concurrent_updates(tmp_path):
    """BKG-33 (P0): the table holds no overlap after competing changes."""
    db_path = tmp_path / "bookings.db"
    store = BookingStore(db_path)
    ids = [store.create_booking({**BODY, "room": "R{}".format(n)})["id"] for n in range(60)]

    def attempt(item):
        n, booking_id = item
        body = {
            "room": "AB"[n % 2],
            "start": "2027-01-04T{:02d}:{:02d}".format(8 + n % 8, 30 * (n % 3 % 2)),
            "end": "2027-01-04T{:02d}:00".format(10 + n % 8),
        }
        try:
            store.update_booking(booking_id, body)
        except BookingError as error:
            assert error.status == 409

    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(attempt, enumerate(ids)))

    assert query(db_path, "SELECT COUNT(*) FROM bookings WHERE room IN ('A', 'B')")[0][0] > 0
    assert query(db_path, OVERLAPPING_PAIRS) == []
