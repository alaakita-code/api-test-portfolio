"""Booking API tests: rules, input validation and concurrency.

Each test maps to one Test ID in docs/test_plan.md, section 8.
The service under test is app/booking_server.py, started per test.

Usage (run only this file):
    .\\.venv\\Scripts\\python.exe -m pytest tests/test_booking_api.py
"""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests

from utils.api_client import send_request

pytestmark = pytest.mark.booking


def booking(start="10:00", end="11:00", room="A"):
    """Build a request body for one day; only the time of day varies."""
    return {"room": room, "start": "2027-01-04T" + start, "end": "2027-01-04T" + end}


def create(server, body):
    return send_request("POST", "/bookings", json=body, base_url=server.base_url)


def fetch(server, booking_id):
    return send_request("GET", "/bookings/{}".format(booking_id), base_url=server.base_url)


def cancel(server, booking_id):
    return send_request("DELETE", "/bookings/{}".format(booking_id), base_url=server.base_url)


def test_create_then_get_booking_returns_the_same_data(booking_server):
    """BKG-01 (P0): a created booking can be read back."""
    # Arrange
    assert send_request("GET", "/health", base_url=booking_server.base_url).status_code == 200

    # Act
    created = create(booking_server, booking())
    read = fetch(booking_server, created.json()["id"])

    # Assert
    assert created.status_code == 201
    assert read.status_code == 200
    assert read.json() == {"id": created.json()["id"], **booking()}


def test_partly_overlapping_booking_returns_409_and_keeps_the_first(booking_server):
    """BKG-02 (P0): a partial overlap is rejected."""
    first = create(booking_server, booking("10:00", "11:00")).json()

    second = create(booking_server, booking("10:30", "11:30"))

    assert second.status_code == 409
    assert fetch(booking_server, first["id"]).json() == first


def test_booking_inside_an_existing_one_returns_409(booking_server):
    """BKG-03 (P1): a period inside an existing booking is rejected."""
    create(booking_server, booking("09:00", "12:00"))

    assert create(booking_server, booking("10:00", "11:00")).status_code == 409


def test_adjacent_booking_returns_201(booking_server):
    """BKG-04 (P0): a booking may start when the previous one ends."""
    create(booking_server, booking("09:00", "10:00"))

    assert create(booking_server, booking("10:00", "11:00")).status_code == 201


def test_same_period_in_another_room_returns_201(booking_server):
    """BKG-05 (P1): rooms are independent of each other."""
    create(booking_server, booking(room="A"))

    assert create(booking_server, booking(room="B")).status_code == 201


def test_end_equal_to_start_returns_422(booking_server):
    """BKG-06 (P1): an empty period is rejected."""
    assert create(booking_server, booking("10:00", "10:00")).status_code == 422


def test_end_before_start_returns_422(booking_server):
    """BKG-07 (P1): a reversed period is rejected."""
    assert create(booking_server, booking("11:00", "10:00")).status_code == 422


@pytest.mark.parametrize(
    "field",
    [
        pytest.param("room", id="BKG-08-room"),
        pytest.param("start", id="BKG-08-start"),
        pytest.param("end", id="BKG-08-end"),
    ],
)
def test_missing_required_field_returns_422(booking_server, field):
    """BKG-08 (P1): every field is required."""
    body = booking()
    del body[field]

    assert create(booking_server, body).status_code == 422


@pytest.mark.parametrize(
    "value",
    ["2027-01-04 10:00", "2027-1-4T10:00", "2027-02-30T10:00", "2027-01-04T24:00", 1000],
)
def test_malformed_start_time_returns_422(booking_server, value):
    """BKG-09 (P1): the time format is strict."""
    body = booking()
    body["start"] = value

    assert create(booking_server, body).status_code == 422


def test_body_that_is_not_json_returns_400(booking_server):
    """BKG-10 (P1): a broken body is rejected before validation."""
    # send_request only sends JSON, so this test uses requests directly.
    with requests.Session() as session:
        session.trust_env = False
        response = session.post(booking_server.base_url + "/bookings", data="{broken", timeout=10)

    assert response.status_code == 400


def test_get_unknown_booking_returns_404(booking_server):
    """BKG-11 (P1): an unknown id is reported as not found."""
    assert fetch(booking_server, 999).status_code == 404


def test_cancelled_booking_returns_404_on_get(booking_server):
    """BKG-12 (P0): cancelling removes the booking."""
    booking_id = create(booking_server, booking()).json()["id"]

    assert cancel(booking_server, booking_id).status_code == 204
    assert fetch(booking_server, booking_id).status_code == 404


def test_period_can_be_booked_again_after_cancellation(booking_server):
    """BKG-13 (P1): a cancelled period becomes free."""
    booking_id = create(booking_server, booking()).json()["id"]
    cancel(booking_server, booking_id)

    assert create(booking_server, booking()).status_code == 201


def test_ten_simultaneous_identical_requests_create_exactly_one_booking(booking_server):
    """BKG-14 (P0): concurrent requests cannot double-book a room."""
    barrier = threading.Barrier(10, timeout=10)

    def request_after_all_are_ready(_):
        barrier.wait()
        return create(booking_server, booking()).status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses = sorted(pool.map(request_after_all_are_ready, range(10)))

    assert statuses == [201] + [409] * 9


def update(server, booking_id, body):
    path = "/bookings/{}".format(booking_id)
    return send_request("PUT", path, json=body, base_url=server.base_url)


def test_update_overlapping_only_its_own_period_returns_200(booking_server):
    """BKG-23 (P0): a booking does not conflict with itself."""
    booking_id = create(booking_server, booking("10:00", "11:00")).json()["id"]

    updated = update(booking_server, booking_id, booking("10:30", "11:00"))

    assert updated.status_code == 200
    assert updated.json() == {"id": booking_id, **booking("10:30", "11:00")}
    assert fetch(booking_server, booking_id).json() == updated.json()


def test_update_to_a_free_adjacent_period_returns_200(booking_server):
    """BKG-24 (P1): a booking may move next to another one."""
    booking_id = create(booking_server, booking("10:00", "11:00")).json()["id"]
    create(booking_server, booking("11:00", "12:00"))

    assert update(booking_server, booking_id, booking("09:00", "11:00")).status_code == 200


def test_update_into_another_booking_returns_409_and_keeps_the_original(booking_server):
    """BKG-25 (P0): a rejected change leaves the booking as it was."""
    first = create(booking_server, booking("10:00", "11:00")).json()
    create(booking_server, booking("11:00", "12:00"))

    rejected = update(booking_server, first["id"], booking("10:30", "11:30"))

    assert rejected.status_code == 409
    assert fetch(booking_server, first["id"]).json() == first


def test_update_to_another_room_frees_the_old_period(booking_server):
    """BKG-26 (P1): the room can be changed and the old period becomes free."""
    booking_id = create(booking_server, booking(room="A")).json()["id"]

    assert update(booking_server, booking_id, booking(room="B")).status_code == 200
    assert create(booking_server, booking(room="A")).status_code == 201


def test_update_unknown_booking_returns_404(booking_server):
    """BKG-27 (P1): an unknown id is not created by an update."""
    assert update(booking_server, 999, booking()).status_code == 404
    assert fetch(booking_server, 999).status_code == 404


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(booking("11:00", "10:00"), id="BKG-28-reversed"),
        pytest.param({"room": "A", "start": "2027-01-04T10:00"}, id="BKG-28-missing"),
    ],
)
def test_invalid_update_returns_422_and_keeps_the_original(booking_server, body):
    """BKG-28 (P1): updates are validated like new bookings."""
    first = create(booking_server, booking()).json()

    assert update(booking_server, first["id"], body).status_code == 422
    assert fetch(booking_server, first["id"]).json() == first


def test_ten_simultaneous_moves_into_one_period_allow_exactly_one(booking_server):
    """BKG-31 (P0): concurrent updates cannot double-book a room."""
    ids = [
        create(booking_server, booking(room="R{}".format(n))).json()["id"] for n in range(10)
    ]
    barrier = threading.Barrier(10, timeout=10)

    def move_after_all_are_ready(booking_id):
        barrier.wait()
        return update(booking_server, booking_id, booking(room="TARGET")).status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses = sorted(pool.map(move_after_all_are_ready, ids))

    assert statuses == [200] + [409] * 9
