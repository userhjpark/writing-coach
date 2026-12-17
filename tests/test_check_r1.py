"""check_r1.py compares suggested expressions with the saved dictionary responses."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_r1 import check_r1, collect  # noqa: E402


def view(code, definition, examples, word=None):
    return {"channel": {"item": {"target_code": int(code), "wordInfo": {"word": word} if word else {},
            "senseInfo": {"definition": definition,
                          "example_info": [{"example": e} if isinstance(e, str) else e for e in examples]}}}}


@pytest.fixture
def cache(tmp_path):
    folder = tmp_path / "cache"
    folder.mkdir()
    (folder / "view_1.json").write_text(json.dumps(view("1", "맥이 풀어진 상태.", ["{녹초가} 되어 잠이 들다.", {"example": "신문 예문", "source": "신문"}], "녹초"), ensure_ascii=False), encoding="utf-8")
    (folder / "view_2.json").write_text(json.dumps(view("2", "몹시 지쳐서 기운이 없게 되다.", ["{파김치가 되어} 돌아왔다."]), ensure_ascii=False), encoding="utf-8")
    (folder / "view_3.json").write_text(json.dumps(view("3", "속담 뜻.", []), ensure_ascii=False), encoding="utf-8")
    search = {"channel": {"item": [{"word": "파김치(가) 되다", "sense": [{"target_code": "2", "definition": "x"}]}]}}
    (folder / "search_idiom_aa.json").write_text(json.dumps(search, ensure_ascii=False), encoding="utf-8")
    return folder


def suggestion(target_code="1", headword="녹초", definition="맥이 풀어진 상태.", examples=("{녹초가} 되어 잠이 들다.",), headword_raw=None):
    return {"target_code": target_code, "headword": headword, "headword_raw": headword_raw or headword,
            "definition": definition, "examples": list(examples), "level": "일상", "replaces": "x"}


def entries(*suggestions):
    return [{"id": "e1", "suggestions": list(suggestions)}]


def test_a_matching_suggestion_counts(cache):
    result = check_r1(entries(suggestion()), cache, needed=1)
    assert result["distinct"] == 1 and result["matched"] == 1 and result["mismatched"] == []
    assert result["passed"] is True


def test_idiom_headwords_come_from_the_search_response(cache):
    s = suggestion("2", "파김치가 되다", "몹시 지쳐서 기운이 없게 되다.", ("{파김치가 되어} 돌아왔다.",), headword_raw="파김치(가) 되다")
    assert check_r1(entries(s), cache, needed=1)["passed"] is True


@pytest.mark.parametrize("change", [
    {"definition": "맥이 풀어진 상태"},  # missing period
    {"examples": ("{녹초가} 되어 잠이 든다.",)},
    {"headword": "녹차", "headword_raw": "녹차"},
    {"examples": ("신문 예문",)},  # an example with a source is not allowed
    {"target_code": "99"},  # not in the saved responses
])
def test_any_difference_is_a_mismatch(cache, change):
    result = check_r1(entries(suggestion(**change)), cache, needed=1)
    assert result["matched"] == 0 and result["passed"] is False and len(result["mismatched"]) == 1


def test_only_leading_and_trailing_spaces_are_ignored(cache):
    s = suggestion(definition="  맥이 풀어진 상태. ", examples=(" {녹초가} 되어 잠이 들다.",))
    assert check_r1(entries(s), cache, needed=1)["passed"] is True


def test_the_same_expression_counts_once(cache):
    result = check_r1(entries(suggestion(), suggestion()), cache, needed=1)
    assert result["distinct"] == 1


def test_expressions_without_an_example_are_left_out_of_the_thirty(cache):
    s = suggestion("3", "속담", "속담 뜻.", ())
    result = check_r1(entries(suggestion(), s), cache, needed=1)
    assert result["distinct"] == 1 and result["without_example"] == 1


def test_fewer_than_thirty_fails_even_if_all_match(cache):
    result = check_r1(entries(suggestion()), cache)
    assert result["matched"] == 1 and result["passed"] is False and result["needed"] == 30


def test_one_mismatch_fails_even_with_enough_matches(cache):
    result = check_r1(entries(suggestion(), suggestion("99")), cache, needed=1)
    assert result["matched"] == 1 and result["passed"] is False


def test_collect_reads_suggestions_from_saved_records(tmp_path):
    folder = tmp_path / "entries"
    folder.mkdir()
    (folder / "a.json").write_text(json.dumps({"id": "a", "suggestions": [suggestion()]}), encoding="utf-8")
    (folder / "b.json").write_text(json.dumps({"id": "b"}), encoding="utf-8")
    assert len(collect(tmp_path)) == 2
