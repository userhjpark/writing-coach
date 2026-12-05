"""The converter turns bracket marks into answers. It must not detect anything itself."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from convert_marking import MarkingError, convert  # noqa: E402

POSTS = {"bundles": [{"bundle_id": "b1", "posts": [
    {"post_id": "t01", "text": "진짜 좋다. 진짜 걱정됐다."},
    {"post_id": "t02", "text": "걱정이 너무 많다."},
]}]}


def marking(first="진짜 좋다. 진짜 걱정됐다.", second="걱정이 너무 많다.", done="no"):
    return f"# comment with [[x]]\n\n=== bundle b1 | done: {done}\n[t01] {first}\n[t02] {second}\n"


def marks(result, post=0):
    return result["bundles"][0]["posts"][post]["marks"]


def test_brackets_become_marks_with_positions():
    result = convert(marking(first="진짜 좋다. [[진짜]] {{걱정}}됐다."), POSTS)
    assert marks(result) == [
        {"surface": "진짜", "type": "slang", "start": 7, "end": 9, "nth": 2},
        {"surface": "걱정", "type": "repeat", "start": 10, "end": 12, "nth": 1},
    ]


def test_nothing_is_marked_without_brackets():
    result = convert(marking(), POSTS)
    assert marks(result, 0) == [] and marks(result, 1) == []


@pytest.mark.parametrize("done, expected", [("no", False), ("yes", True)])
def test_done_flag_sets_checked(done, expected):
    result = convert(marking(done=done), POSTS)
    assert [p["checked"] for p in result["bundles"][0]["posts"]] == [expected, expected]


@pytest.mark.parametrize("first", [
    "[[진짜 좋다. 진짜 걱정됐다.",          # not closed
    "진짜]] 좋다. 진짜 걱정됐다.",          # not opened
    "[[진짜}} 좋다. 진짜 걱정됐다.",        # mismatched
    "[[진짜 {{좋}}다]]. 진짜 걱정됐다.",    # nested
    "[[]]진짜 좋다. 진짜 걱정됐다.",        # empty
    "[진짜] 좋다. 진짜 걱정됐다.",          # single bracket
    "진짜 좋았다. 진짜 걱정됐다.",          # wording changed
])
def test_bad_marking_is_rejected(first):
    with pytest.raises(MarkingError, match="t01"):
        convert(marking(first=first), POSTS)


def test_missing_post_is_rejected():
    with pytest.raises(MarkingError, match="t02"):
        convert("=== bundle b1 | done: no\n[t01] 진짜 좋다. 진짜 걱정됐다.\n", POSTS)
