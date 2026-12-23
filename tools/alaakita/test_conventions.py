#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Conventions of tools/alaakita that tooling can check.

- The copies of _fix_console in five modules stay identical. They are copies
  on purpose: gate.py runs with python -I, so the modules cannot import each
  other.
- Code comments are written in English.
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


if __name__ == "__main__":
    unittest.main()
