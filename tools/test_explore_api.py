"""Unit tests for the pure functions of tools/explore_api.py.

The tests make no network request and write no file. They cover the
functions that decide what an observation record contains:
summarize_body, to_public_record, find_changes, count_statuses and cell.

Run from the project root:
    python -m unittest discover -s tools -p "test_*.py"
"""

import copy
import unittest

import explore_api
from explore_api import cell, count_statuses, find_changes, summarize_body, to_public_record


class FakeResponse:
    """Stands in for requests.Response; only json() is used."""

    def __init__(self, data=None, is_json=True):
        self._data = data
        self._is_json = is_json

    def json(self):
        if not self._is_json:
            raise ValueError("body is not JSON")
        return self._data


def make_full_record(**overrides):
    """Return a full record as run_probes() builds it, with optional overrides."""
    record = {
        "number": 1,
        "group": "read",
        "method": "GET",
        "path": "/posts/1",
        "sent": None,
        "question": "Does the resource exist?",
        "status": 200,
        "seconds": 0.123,
        "summary": "object; keys: id, title",
        "headers": {"Content-Type": "application/json; charset=utf-8"},
        "body": '{"id": 1}',
        "error": "",
    }
    record.update(overrides)
    return record


def make_probe(number=1, method="GET", path="/posts", status=200, summary="list of 100; item keys: id", seconds=0.1):
    """Return the fields of a record that find_changes() reads, plus the response time."""
    return {
        "number": number,
        "method": method,
        "path": path,
        "status": status,
        "summary": summary,
        "seconds": seconds,
    }


class SummarizeBodyTests(unittest.TestCase):
    def test_non_json_body(self):
        self.assertEqual(summarize_body(FakeResponse(is_json=False)), "not JSON")

    def test_empty_list(self):
        self.assertEqual(summarize_body(FakeResponse([])), "empty list")

    def test_list_of_objects_reports_count_and_first_item_keys(self):
        data = [{"id": 1, "title": "a"}, {"id": 2, "title": "b"}, {"id": 3, "title": "c"}]
        self.assertEqual(summarize_body(FakeResponse(data)), "list of 3; item keys: id, title")

    def test_list_of_plain_values_reports_the_value_type(self):
        self.assertEqual(summarize_body(FakeResponse([1, 2])), "list of 2; item keys: int")

    def test_empty_object(self):
        self.assertEqual(summarize_body(FakeResponse({})), "empty object")

    def test_object_lists_keys_in_order(self):
        self.assertEqual(summarize_body(FakeResponse({"id": 1, "name": "x"})), "object; keys: id, name")

    def test_plain_value_reports_the_type_name(self):
        for data, expected in ((5, "int"), ("text", "str"), (None, "NoneType"), (True, "bool")):
            with self.subTest(data=data):
                self.assertEqual(summarize_body(FakeResponse(data)), expected)


class ToPublicRecordTests(unittest.TestCase):
    def test_headers_are_allow_listed_and_matched_case_insensitively(self):
        headers = {name.upper(): "value of " + name for name in explore_api.RECORDED_HEADERS}
        headers.update({"Date": "d", "Age": "1", "CF-RAY": "r", "Report-To": "t"})
        public = to_public_record(make_full_record(headers=headers))
        expected = {name: "value of " + name for name in explore_api.RECORDED_HEADERS}
        self.assertEqual(public["headers"], expected)
        # A recorded header that the server did not send is simply absent.
        public = to_public_record(make_full_record(headers={"content-type": "x"}))
        self.assertEqual(public["headers"], {"Content-Type": "x"})

    def test_keeps_the_expected_fields_and_drops_the_error_text(self):
        record = make_full_record(
            status="ERROR", seconds=None, summary="ConnectionError", headers={}, body="",
            error="proxy.example:8080 refused the connection",
        )
        public = to_public_record(record)
        self.assertEqual(
            set(public),
            {"number", "group", "method", "path", "sent", "question", "status",
             "seconds", "summary", "headers", "body"},
        )
        self.assertNotIn("proxy.example", str(public))
        self.assertEqual(public["headers"], {})
        self.assertEqual(public["summary"], "ConnectionError")

    def test_body_at_the_length_limit_is_kept_whole(self):
        body = "a" * explore_api.MAX_BODY_CHARS
        self.assertEqual(to_public_record(make_full_record(body=body))["body"], body)

    def test_longer_body_is_cut_and_marked(self):
        body = "a" * (explore_api.MAX_BODY_CHARS + 1)
        expected = "a" * explore_api.MAX_BODY_CHARS + "\n... (truncated)"
        self.assertEqual(to_public_record(make_full_record(body=body))["body"], expected)

    def test_full_record_is_not_modified(self):
        record = make_full_record(body="b" * (explore_api.MAX_BODY_CHARS + 5), error="kept in the full record")
        before = copy.deepcopy(record)
        to_public_record(record)
        self.assertEqual(record, before)


class FindChangesTests(unittest.TestCase):
    def test_identical_runs_have_no_changes(self):
        self.assertEqual(find_changes([make_probe()], [make_probe()]), [])

    def test_status_change_is_reported(self):
        changes = find_changes([make_probe(status=200)], [make_probe(status=404)])
        self.assertEqual(changes, ["#1 GET /posts: status 200 -> 404"])
        changes = find_changes([make_probe(status=200)], [make_probe(status="ERROR")])
        self.assertEqual(changes, ["#1 GET /posts: status 200 -> ERROR"])

    def test_body_summary_change_is_reported(self):
        changes = find_changes([make_probe(summary="empty list")], [make_probe(summary="not JSON")])
        self.assertEqual(changes, ["#1 GET /posts: body 'empty list' -> 'not JSON'"])

    def test_status_and_summary_changes_are_both_reported_status_first(self):
        previous = [make_probe(status=200, summary="object; keys: id")]
        current = [make_probe(status=500, summary="not JSON")]
        self.assertEqual(find_changes(previous, current), [
            "#1 GET /posts: status 200 -> 500",
            "#1 GET /posts: body 'object; keys: id' -> 'not JSON'",
        ])

    def test_probe_without_an_earlier_result_is_reported_as_new(self):
        self.assertEqual(find_changes([], [make_probe()]), ["#1 GET /posts: new probe, no earlier result"])
        # The number is part of the key: the same path under another number is a new probe.
        changes = find_changes([make_probe(number=1)], [make_probe(number=2)])
        self.assertEqual(changes, ["#2 GET /posts: new probe, no earlier result"])

    def test_response_time_is_not_compared(self):
        self.assertEqual(find_changes([make_probe(seconds=0.1)], [make_probe(seconds=9.9)]), [])


class CountStatusesTests(unittest.TestCase):
    def test_no_records_give_empty_text(self):
        self.assertEqual(count_statuses([]), "")

    def test_counts_are_grouped_and_sorted(self):
        records = [{"status": status} for status in (200, 201, 200, 404, 200)]
        self.assertEqual(count_statuses(records), "200 x3, 201 x1, 404 x1")

    def test_error_status_is_listed_after_the_numbers(self):
        records = [{"status": status} for status in (200, "ERROR", 404, "ERROR")]
        self.assertEqual(count_statuses(records), "200 x1, 404 x1, ERROR x2")


class CellTests(unittest.TestCase):
    def test_pipe_is_replaced(self):
        self.assertEqual(cell("a|b"), "a/b")

    def test_newline_becomes_a_space(self):
        self.assertEqual(cell("a\nb"), "a b")

    def test_non_string_values_are_converted(self):
        self.assertEqual(cell(200), "200")
        self.assertEqual(cell(None), "None")


if __name__ == "__main__":
    unittest.main()
