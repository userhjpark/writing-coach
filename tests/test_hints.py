"""Two code-only hints, no model call (user-testing feedback, item 3)."""
from coach.metrics.hints import asides, long_sentences

LONG = " ".join(["친구가"] * 26) + "."
EXACT = " ".join(["친구가"] * 25) + "."


def test_a_sentence_of_more_than_25_eojeol_gets_the_hint():
    (hint,) = long_sentences(LONG + " 짧은 문장이다.")
    assert hint["eojeol"] == 26
    assert hint["message"] == "이 문장은 26어절이에요. 나눠 보면 어때요?"
    assert hint["sentence"].startswith("친구가")


def test_exactly_25_is_fine():
    assert long_sentences(EXACT) == []


def test_each_long_sentence_is_reported_with_its_own_count():
    hints = long_sentences(LONG + " " + " ".join(["학교에"] * 30) + "?")
    assert [h["eojeol"] for h in hints] == [26, 30]


def test_a_parenthetical_aside_gets_the_hint():
    (hint,) = asides("시험을 망쳤다 (핑계인가) 그래도 괜찮다.")
    assert hint["text"] == "(핑계인가)"
    assert hint["message"] == "괄호 속 혼잣말을 문장으로 풀거나 빼 보면 어때요?"


def test_numbers_and_abbreviations_in_parentheses_are_not_asides():
    assert asides("세 번째(3) 발표 (KTX) 후기 (2026.12)") == []


def test_every_aside_is_reported_in_order():
    found = asides("나는 (아마도) 갔다. 그는 (몰라) 왔다.")
    assert [a["text"] for a in found] == ["(아마도)", "(몰라)"]


def test_nothing_to_report_in_a_plain_text():
    assert long_sentences("오늘 학교에 갔다.") == [] and asides("오늘 학교에 갔다.") == []
