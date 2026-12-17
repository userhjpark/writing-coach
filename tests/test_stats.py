"""R4 numbers: slang and repeats per 100 eojeol, and the share of different words. Code only."""
import pytest

from coach.metrics.stats import (StatsError, compare_periods, flagged_count, strip_laughter,
                                 truncate_to_eojeol, vocabulary)
from coach.text_stats import count_eojeol

PLAIN = ["오늘 학교에서 발표를 했다.", "내일은 도서관에서 과제를 끝낸다.", "주말에는 산책하며 사진을 찍었다."]
HABITS = ["오늘 진짜 피곤했다. 진짜 너무 피곤했다.", "진짜 너무 좋았다. 진짜 너무 웃겼다.", "너무 진짜 맛있었다. 진짜 너무 신났다."]
VARIED = ["새벽 공기가 차갑고 맑았다.", "발표 자료를 꼼꼼히 다듬었다.", "친구와 따뜻한 국물을 나누었다."]


def test_laughter_marks_are_removed_and_not_counted():
    assert strip_laughter("재밌다 ㅋㅋㅋ 정말 ㅠㅠ 슬프다") == "재밌다  정말  슬프다"
    assert count_eojeol(strip_laughter("재밌다 ㅋㅋㅋ")) == 1


def test_vocabulary_is_base_forms_of_nouns_verbs_adjectives_and_adverbs():
    words = vocabulary("학교에서 발표를 했다. 길이 아주 멀다.")
    assert "학교" in words and "발표" in words and "멀다" in words and "아주" in words
    assert "에서" not in words and "를" not in words


def test_truncating_keeps_whole_eojeol():
    text = "오늘은 학교에서 발표를 했다. 내일은 도서관에 간다."
    cut = truncate_to_eojeol(text, 4)
    assert count_eojeol(cut) == 4 and text.startswith(cut)
    assert truncate_to_eojeol(text, 100) == text


def test_flagged_count_counts_every_slang_and_repeated_word():
    assert flagged_count("오늘 진짜 피곤했다. 진짜 너무 힘들다.") == 3  # 진짜 x2, 너무
    assert flagged_count("오늘 학교에서 발표를 했다.") == 0


def test_a_period_needs_at_least_three_texts():
    with pytest.raises(StatsError):
        compare_periods(PLAIN[:2], VARIED)
    with pytest.raises(StatsError):
        compare_periods(PLAIN, VARIED[:2])


def test_both_numbers_must_improve_and_equal_is_a_fail():
    better = compare_periods(HABITS, VARIED)
    assert better["last"]["per_100"] < better["first"]["per_100"]
    assert better["last"]["ratio"] > better["first"]["ratio"]
    assert better["passed"] is True
    same = compare_periods(PLAIN, PLAIN)
    assert same["passed"] is False and same["per_100_improved"] is False and same["ratio_improved"] is False
    worse = compare_periods(VARIED, HABITS)
    assert worse["passed"] is False


def test_the_two_periods_are_compared_at_the_same_length():
    long_texts = [t + " " + t for t in HABITS]
    result = compare_periods(long_texts, VARIED)
    assert result["first"]["eojeol"] == result["last"]["eojeol"]
    assert result["first"]["vocab_tokens"] == result["last"]["vocab_tokens"]


def test_laughter_does_not_change_the_numbers():
    with_marks = [t + " ㅋㅋㅋ" for t in HABITS]
    assert compare_periods(with_marks, VARIED)["first"] == compare_periods(HABITS, VARIED)["first"]


def test_only_numbers_come_out():
    result = compare_periods(HABITS, VARIED)
    assert all(not isinstance(v, str) for part in (result["first"], result["last"]) for v in part.values())


def test_details_count_each_expression_in_the_trimmed_text():
    result = compare_periods(HABITS, VARIED)
    first = result["details"]["first"]
    assert first["진짜"] >= 2 and first["너무"] >= 2  # the text is trimmed to the shorter period
    assert sum(first.values()) == result["first"]["flagged"]
    assert sum(result["details"]["last"].values()) == result["last"]["flagged"]
