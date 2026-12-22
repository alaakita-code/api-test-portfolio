#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
doctor.py masking tests: the project path must be shown as a placeholder.

Run: python test_doctor.py
All fixed paths in this file are fictional.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import doctor  # noqa: E402

FAKE_ROOT = os.path.abspath(os.path.join(os.sep, "fake", "demo-repo"))
FAKE_HOME = os.path.dirname(FAKE_ROOT)
ORIG_EXPANDUSER = os.path.expanduser


def patched_home(home):
    return mock.patch("os.path.expanduser", lambda p: home if p == "~" else ORIG_EXPANDUSER(p))


class MaskRepoPath(unittest.TestCase):
    def tearDown(self):
        doctor.ROOT = None

    def test_dr01_root_replaced_in_both_slash_styles_and_any_case(self):
        doctor.set_root(FAKE_ROOT)
        with patched_home("/unrelated-home-dir"):
            for variant in (FAKE_ROOT, FAKE_ROOT.replace("\\", "/"), FAKE_ROOT.replace("/", "\\"), FAKE_ROOT.upper()):
                self.assertEqual(doctor.mask(variant), "<repo>")

    def test_dr02_text_unchanged_when_no_root_registered(self):
        doctor.ROOT = None
        with patched_home("/unrelated-home-dir"):
            self.assertEqual(doctor.mask("path " + FAKE_ROOT), "path " + FAKE_ROOT)

    def test_dr03_root_under_home_shows_placeholder_not_home_marker(self):
        doctor.set_root(FAKE_ROOT)
        with patched_home(FAKE_HOME):
            self.assertEqual(doctor.mask("x " + FAKE_ROOT + " y"), "x <repo> y")

    def test_dr04_tokens_still_masked_with_root_registered(self):
        doctor.set_root(FAKE_ROOT)
        with patched_home("/unrelated-home-dir"):
            out = doctor.mask("token=abc123 in " + FAKE_ROOT)
        self.assertNotIn("abc123", out)
        self.assertNotIn("demo-repo", out)
        self.assertIn("<repo>", out)


class RepoCase(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="doctor_")
        subprocess.run(["git", "init", "-q", self.d], check=True)
        r = subprocess.run(["git", "-C", self.d, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, check=True)
        self.top = r.stdout.strip()
        doctor.CWD = self.d

    def tearDown(self):
        doctor.CWD = None
        doctor.ROOT = None
        shutil.rmtree(self.d, ignore_errors=True)

    def path_row(self, rows):
        found = [r for r in rows if r[1] == "專案路徑"]
        self.assertEqual(len(found), 1)
        return found[0]


class CheckRepoPathRow(RepoCase):
    def test_dr05_outside_home_ok_and_placeholder(self):
        with patched_home(os.path.abspath(os.path.join(os.sep, "elsewhere-home"))):
            row = self.path_row(doctor.check_repo())
        self.assertEqual(row[0], doctor.OK)
        self.assertEqual(row[2], "<repo>")

    def test_dr06_under_home_warns_and_placeholder(self):
        with patched_home(os.path.dirname(self.top)):
            row = self.path_row(doctor.check_repo())
        self.assertEqual(row[0], doctor.WARN)
        self.assertEqual(row[2], "<repo>")

    def test_dr07_collect_output_has_no_project_path(self):
        rows = doctor.collect(self.d)
        dumped = json.dumps(rows, ensure_ascii=False)
        self.assertNotIn(self.top, dumped)
        self.assertNotIn(self.top.replace("\\", "/"), dumped)
        self.assertIn("<repo>", dumped)


class NotInRepo(unittest.TestCase):
    def test_dr08_no_root_registered_outside_repo(self):
        d = tempfile.mkdtemp(prefix="doctor_norepo_")
        try:
            doctor.CWD = d
            doctor.ROOT = None
            rows = doctor.check_repo()
            self.assertEqual(rows[0][0], doctor.WARN)
            self.assertIsNone(doctor.ROOT)
        finally:
            doctor.CWD = None
            shutil.rmtree(d, ignore_errors=True)


class TokenBoundary(unittest.TestCase):
    def tearDown(self):
        doctor.ROOT = None

    def test_dr09_plain_words_containing_sk_are_unchanged(self):
        doctor.ROOT = None
        with patched_home("/unrelated-home-dir"):
            for text in ("fix/doctor-mask-repo-path", "task-12345678", "risk-assessment-notes"):
                self.assertEqual(doctor.mask(text), text)

    def test_dr10_keys_with_sk_prefix_are_still_masked(self):
        doctor.ROOT = None
        with patched_home("/unrelated-home-dir"):
            for text in ("sk-abcdefgh12345", "key=sk-abcdefgh12345", "use sk-abcdefgh12345 here", "(sk-abcdefgh12345)"):
                out = doctor.mask(text)
                self.assertNotIn("abcdefgh", out)
                self.assertIn("****", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
