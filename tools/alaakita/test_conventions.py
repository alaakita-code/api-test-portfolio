#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Conventions of tools/alaakita that tooling can check.

- The copies of _fix_console in five modules stay identical. They are copies
  on purpose: gate.py runs with python -I, so the modules cannot import each
  other.
- Code comments are written in English.
- Comments in the gate configuration and the workflow files are written
  in English.
Run: python3 test_conventions.py
"""

import ast
import glob
import io
import os
import re
import tokenize
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
COPIES = ("doctor.py", "gate.py", "lesson_counter.py", "path_check.py", "ship.py")
# CJK ideographs, CJK symbols and punctuation, and full-width forms
CJK = re.compile(u"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]")
ROOT = os.path.dirname(os.path.dirname(HERE))
# Plain-text configuration files whose "#" lines are comments
CONFIG_FILES = (".alaakita/gate.txt", ".alaakita/required_checks.txt")
WORKFLOW_GLOB = os.path.join(".github", "workflows", "*.yml")
# A comment starts at a "#" that begins the line or follows whitespace
COMMENT = re.compile(r"(?:^|\s)#.*$")


def fix_console_source(name):
    """Source text of the _fix_console function in a module, or None."""
    with io.open(os.path.join(HERE, name), encoding="utf-8") as f:
        source = f.read()
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name == "_fix_console":
            return ast.get_source_segment(source, node)
    return None


def comments(path):
    """Yield (line number, text) of every # comment, ignoring strings."""
    with tokenize.open(path) as f:
        for tok in tokenize.generate_tokens(f.readline):
            if tok.type == tokenize.COMMENT:
                yield tok.start[0], tok.string


def config_files():
    """Paths of the configuration files whose comments are checked."""
    paths = [os.path.join(ROOT, name) for name in CONFIG_FILES]
    paths += sorted(glob.glob(os.path.join(ROOT, WORKFLOW_GLOB)))
    return paths


def cjk_comment_lines(text):
    """Line numbers of the # comments in text that contain CJK characters."""
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        match = COMMENT.search(line)
        if match and CJK.search(match.group(0)):
            found.append(number)
    return found


class FixConsoleCopies(unittest.TestCase):
    def test_every_module_defines_it(self):
        for name in COPIES:
            with self.subTest(module=name):
                self.assertIsNotNone(fix_console_source(name))

    def test_copies_are_identical(self):
        reference = fix_console_source(COPIES[0])
        for name in COPIES[1:]:
            with self.subTest(module=name):
                self.assertEqual(reference, fix_console_source(name))


class CommentLanguage(unittest.TestCase):
    def test_comments_have_no_cjk_characters(self):
        found = []
        for path in sorted(glob.glob(os.path.join(HERE, "*.py"))):
            for lineno, text in comments(path):
                if CJK.search(text):
                    found.append("{0}:{1}".format(os.path.basename(path), lineno))
        self.assertEqual(found, [], "comments with CJK characters")


class ConfigCommentLanguage(unittest.TestCase):
    def test_config_comments_have_no_cjk_characters(self):
        found = []
        for path in config_files():
            name = os.path.relpath(path, ROOT).replace(os.sep, "/")
            self.assertTrue(os.path.isfile(path), name)
            with io.open(path, encoding="utf-8") as f:
                for number in cjk_comment_lines(f.read()):
                    found.append("{0}:{1}".format(name, number))
        self.assertEqual(found, [], "comments with CJK characters")

    def test_detector_flags_comments_only(self):
        text = u"key: value  # \u4e2d\u6587\n# \u4e2d\u6587\nvalue: \u4e2d\u6587\nplain: ok  # text\n"
        self.assertEqual(cjk_comment_lines(text), [1, 2])


if __name__ == "__main__":
    unittest.main()
