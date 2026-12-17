"""make_r5.py builds the blind pairs; tally_r5.py counts the friends' answers."""
import json
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from make_r5 import make_pairs, main as make_main  # noqa: E402
from tally_r5 import tally  # noqa: E402

FIRST = ["첫주1 경험", "첫주2 의견", "첫주3 감정", "첫주4 묘사"]
LAST = ["막주1 경험", "막주2 의견", "막주3 감정", "막주4 묘사"]


def test_the_nth_first_text_is_paired_with_the_nth_last_text_for_three_pairs():
    pairs = make_pairs(FIRST, LAST, random.Random(1))
    assert len(pairs) == 3
    for n, pair in enumerate(pairs, 1):
        assert {pair["A"], pair["B"]} == {FIRST[n - 1], LAST[n - 1]}
        assert pair["last_is"] in ("A", "B")
        assert pair[pair["last_is"]] == LAST[n - 1]


def test_left_right_order_is_shuffled():
    sides = {make_pairs(FIRST, LAST, random.Random(seed))[0]["last_is"] for seed in range(20)}
    assert sides == {"A", "B"}


def test_fewer_than_three_texts_in_a_period_is_refused():
    with pytest.raises(SystemExit):
        make_pairs(FIRST[:2], LAST, random.Random(1))


def test_files_split_the_survey_from_the_key_and_carry_no_dates(tmp_path):
    for day, name in ((5, "A"), (8, "B"), (10, "C"), (13, "D"), (15, "E"), (16, "F")):
        (tmp_path / f"2026-12-{day:02d}.md").write_text(f"---\ndate: 2026-12-{day:02d}\n---\n글{name}", encoding="utf-8")
    out = tmp_path / "out"
    make_main(["--dir", str(tmp_path), "--out", str(out)], rng=random.Random(3))
    survey = (out / "survey.md").read_text(encoding="utf-8")
    key = json.loads((out / "key.json").read_text(encoding="utf-8"))
    assert "2026-12" not in survey and "date:" not in survey
    assert all(f"글{n}" in survey for n in "ABCDEF")
    assert "last_is" not in survey and set(key) == {"1", "2", "3"}


KEY = {"1": "A", "2": "B", "3": "A"}  # which side was the last-period text


def answers(*sides):
    return dict(zip(("1", "2", "3"), sides))


def test_a_friend_counts_for_the_last_period_with_two_of_three_pairs():
    responses = {"f1": answers("A", "B", "B"),  # last, last, first -> last
                 "f2": answers("B", "A", "B"),  # first, first, first
                 "f3": answers("A", "A", "A"),  # last, first, last -> last
                 "f4": answers("A", "B", "A"),
                 "f5": answers("B", "A", "A")}  # first, first, last -> first
    result = tally(responses, KEY)
    assert result["friends"] == 5 and result["chose_last"] == 3 and result["passed"] is True


def test_exactly_half_fails():
    responses = {f"f{n}": answers("A", "B", "A") for n in range(3)}  # last, last, last
    responses.update({f"g{n}": answers("B", "A", "B") for n in range(3)})  # first, first, first
    result = tally(responses, KEY)
    assert result["chose_last"] == 3 and result["friends"] == 6 and result["passed"] is False


def test_fewer_than_five_friends_is_refused():
    with pytest.raises(SystemExit):
        tally({f"f{n}": answers("A", "B", "A") for n in range(4)}, KEY)


def test_an_incomplete_or_invalid_answer_is_refused():
    base = {f"f{n}": answers("A", "B", "A") for n in range(5)}
    base["f0"] = {"1": "A", "2": "B"}
    with pytest.raises(SystemExit):
        tally(base, KEY)
    base["f0"] = answers("A", "B", "C")
    with pytest.raises(SystemExit):
        tally(base, KEY)
