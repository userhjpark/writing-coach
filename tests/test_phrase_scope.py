"""A phrase covers only the detected expression and its own predicate (user testing, C1).

Bug: for 새다 in "시험 기간에 밤새도 멀쩡하다지만" the phrase was "기간에 밤새도", so 넣어 보기
made "시험 [철야하다] 멀쩡하다지만": the unrelated word 기간에 was swallowed."""
from coach.agent.levels import target_phrases
from coach.metrics.overused import find_overused

DRAFT = ("몇몇 사람들은 시험 기간에 밤새도 멀쩡하다지만 나는 밤을 샐 수가 없는 몸인가 보다. "
         "안 그래도 지금 몸이 안 좋아서 마음 같아서는 밤새서 하고싶지만 공부할 게 많다. "
         "시험때문에 밤을 샌적은 딱 한번 있다. 이제는 절대 밤을 안 샌다. "
         "커피 잘 마시고 밤 새도 멀쩡한 사람들이 너무 부럽다.")


def phrases(draft):
    return {t["word"]: t["phrase"] for t in target_phrases(draft, find_overused(draft))}


def test_a_time_word_before_the_predicate_is_not_part_of_the_phrase():
    found = phrases(DRAFT)
    assert found["새다"] == "밤새도"
    assert "기간에" not in found["새다"]


def test_the_object_of_the_predicate_is_kept():
    draft = "나는 밤을 샐 수가 없다. 어제도 밤을 샜다. 오늘도 밤을 샌다. 내일은 안 샌다."
    assert phrases(draft)["새다"] == "밤을 샐"


def test_a_modifier_right_before_slang_is_kept_but_a_subject_is_not():
    found = phrases("오늘 점심은 진짜 레전드였다. 어제 저녁은 레전드였다.")
    assert found["레전드"] == "진짜 레전드였다"
    subject = phrases("이번 시험은 레전드였다. 어제 저녁은 레전드였다.")
    assert subject["레전드"] == "레전드였다"


def test_no_phrase_starts_with_a_word_that_is_not_an_object_or_a_modifier():
    for phrase in phrases(DRAFT).values():
        assert not phrase.startswith("기간에")
