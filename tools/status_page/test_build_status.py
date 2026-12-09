"""Unit tests of the status page builder."""

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

import build_status

NOW = datetime(2026, 1, 1, 18, 30, tzinfo=timezone.utc)
GOOD = {"total": 3, "passed": 3, "failed": 0, "skipped": 0}


def junit(tests, failures=0, errors=0, skipped=0, body=""):
    return (
        '<testsuites><testsuite tests="{}" failures="{}" errors="{}" skipped="{}">'
        "{}</testsuite></testsuites>"
    ).format(tests, failures, errors, skipped, body)


class StatusPageTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write(self, name, text):
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def build(self, job_result="success", versions=("3.11", "3.13")):
        build_status.main([
            "--results", str(self.folder), "--versions", *versions,
            "--job-result", job_result, "--run-url", "https://example.test/run",
            "--repo-url", "https://example.test/repo", "--out", str(self.folder / "site"),
        ])
        return (self.folder / "site" / "index.html").read_text(encoding="utf-8")

    def test_counts_are_read_from_junit(self):
        path = self.write("a.xml", junit(10, failures=1, errors=2, skipped=3))
        self.assertEqual(build_status.read_counts(path),
                         {"total": 10, "passed": 4, "failed": 3, "skipped": 3})

    def test_missing_broken_or_empty_file_gives_no_result(self):
        self.assertIsNone(build_status.read_counts(self.folder / "none.xml"))
        self.assertIsNone(build_status.read_counts(self.write("b.xml", "<testsuites")))
        self.assertIsNone(build_status.read_counts(self.write("c.xml", junit(0))))

    def test_green_only_when_everything_passed(self):
        self.assertTrue(build_status.overall({"3.11": GOOD}, "success")[0])
        self.assertFalse(build_status.overall({"3.11": GOOD}, "failure")[0])
        self.assertFalse(build_status.overall({"3.11": GOOD, "3.13": None}, "success")[0])
        self.assertFalse(build_status.overall({"3.11": dict(GOOD, failed=1)}, "success")[0])
        self.assertFalse(build_status.overall({"3.11": dict(GOOD, skipped=1)}, "success")[0])

    def test_page_for_a_passing_run(self):
        self.write("junit-3.11.xml", junit(54))
        self.write("junit-3.13.xml", junit(54))
        page = self.build()
        self.assertIn("全部通過", page)
        self.assertEqual(page.count("通過 54 / 54"), 4)  # table and cards, two versions

    def test_page_is_not_green_when_one_version_has_no_result(self):
        self.write("junit-3.11.xml", junit(54))
        page = self.build()
        self.assertNotIn("全部通過", page)
        self.assertIn("沒有結果", page)

    def test_failure_details_are_never_copied_to_the_page(self):
        body = ('<testcase name="secret_name"><failure message="C:\\Users\\someone\\x">'
                "token=abc</failure></testcase>")
        self.write("junit-3.11.xml", junit(1, failures=1, body=body))
        page = self.build("failure", versions=("3.11",))
        for leaked in ("secret_name", "someone", "token=abc"):
            self.assertNotIn(leaked, page)
        self.assertIn("未通過 1", page)

    def test_time_is_shown_in_taipei_time(self):
        page = build_status.render({"3.11": GOOD}, "success", "u", "r", NOW)
        self.assertIn("2026-01-02 02:30", page)


if __name__ == "__main__":
    unittest.main()
