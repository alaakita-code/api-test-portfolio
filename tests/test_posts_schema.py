"""Schema tests for /posts: every post has the documented structure.

POS-02 checks the fields and types of one post by hand. These tests write
the same structure once as a JSON Schema (data/post_schema.json), apply it
to every post of the list, and show that the schema rejects wrong data.

Each test maps to one Test ID in docs/test_plan.md.
Expected values come from real responses recorded in docs/api_observed.md.

Usage (run only this file):
    .\\.venv\\Scripts\\python.exe -m pytest tests/test_posts_schema.py
"""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from utils.api_client import send_request

pytestmark = pytest.mark.external

# Resolve data/ from this file's location so the tests work from any
# working directory.
SCHEMA_PATH = Path(__file__).resolve().parent.parent / "data" / "post_schema.json"


def load_post_validator():
    """Build a validator from data/post_schema.json after checking the schema."""
    with open(SCHEMA_PATH, encoding="utf-8") as handle:
        schema = json.load(handle)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def test_every_post_in_list_matches_schema_and_ids_are_1_to_100():
    """POS-10 (P1): all 100 posts have the documented structure, ids 1 to 100."""
    # Arrange
    validator = load_post_validator()

    # Act
    response = send_request("GET", "/posts")

    # Assert
    assert response.status_code == 200
    posts = response.json()
    # Guard: an empty list would pass the check below without checking anything.
    assert len(posts) == 100
    errors = [
        f"post at index {index}: {error.message}"
        for index, post in enumerate(posts)
        for error in validator.iter_errors(post)
    ]
    assert errors == []
    assert sorted(post["id"] for post in posts) == list(range(1, 101))


def test_schema_rejects_posts_with_wrong_structure():
    """POS-11 (P1): the schema is strict enough to detect a broken response.

    Start from a real post and break one thing at a time. Without this test,
    a schema that accepts everything would let POS-10 pass without checking
    anything.
    """
    # Arrange
    validator = load_post_validator()
    post = send_request("GET", "/posts/1").json()
    assert list(validator.iter_errors(post)) == []  # the real post is valid
    broken_posts = {
        "extra field": {**post, "unexpected": 1},
        "missing field": {key: value for key, value in post.items() if key != "body"},
        "userId is a string": {**post, "userId": "1"},
        "id is a boolean": {**post, "id": True},
    }

    # Act and Assert
    for name, broken in broken_posts.items():
        assert list(validator.iter_errors(broken)) != [], name
