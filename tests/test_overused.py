"""R2 rules for find_overused. All sentences here are made up for the tests."""
import pytest

from coach.metrics.overused import find_overused


def found(text, period_texts=(), kind=None):
    items = find_overused(text, period_texts)["items"]
    return {i["expression"]: i for i in items if kind is None or i["type"] == kind}


def slang(text):
    return set(found(text, kind="slang"))


def repeated(text, period_texts=()):
    return set(found(text, period_texts, kind="repetition"))


@pytest.mark.parametrize("text, expression", [
    ("그건 좀 아닌 것 같아.", "것 같다"),
    ("비가 올 거 같은 날이었다.", "것 같다"),
    ("진짜 피곤했다.", "진짜"),
    ("너무 좋았다.", "너무"),
    ("걍 집에 갔다.", "그냥"),
    ("근데 비가 왔다.", "근데"),
    ("영화가 대박 재밌었다.", "대박"),
    ("그 게임은 꿀잼이었다.", "꿀잼"),
    ("시험을 보고 현타가 왔다.", "현타"),
    ("친구 말에 킹받았다.", "킹받다"),
    ("완전 신났다.", "완전"),
    ("되게 맛있었다.", "되게"),
])
def test_slang_and_habits_are_found_even_once(text, expression):
    assert expression in slang(text)


@pytest.mark.parametrize("text, expression", [
    ("우리는 같은 반이었다.", "것 같다"),
    ("의사가 되게 해 주세요.", "되게"),
    ("완전히 잊고 있었다.", "완전"),
    ("완전한 하루였다.", "완전"),
    ("찐 감자를 먹었다.", "찐"),
])
def test_lookalikes_are_not_slang(text, expression):
    assert expression not in slang(text)


@pytest.mark.parametrize("text", ["오늘 날씨 개좋다.", "그 영상 개웃기다.", "떡볶이가 개맛있다."])
def test_gae_intensifier(text):
    assert "개- 강조" in slang(text)


@pytest.mark.parametrize("text", [
    "우리 집 개는 착하다.",
    "사과 세 개 먹었다.",
    "사탕 3개 샀다.",
    "개나리가 피었다.",
    "그 사람은 개성이 강하다.",
])
def test_gae_as_dog_counter_or_part_of_a_word(text):
    assert "개- 강조" not in slang(text)


@pytest.mark.parametrize("text", ["오늘 경치 미쳤다.", "와 이 가격 미쳤어.", "미친 날씨였다."])
def test_michida_slang(text):
    assert "미쳤다" in slang(text)


@pytest.mark.parametrize("text", [
    "그 일은 나에게 큰 영향을 미쳤다.",
    "영향을 크게 미친 사건이었다.",
    "결과는 기대에 미치지 못했다.",
])
def test_michida_meaning_reach_or_affect(text):
    assert "미쳤다" not in slang(text)


def test_overlapping_entries_count_once_longest_first():
    items = find_overused("요즘 그 선수 폼 미쳤다.")["items"]
    assert [i["expression"] for i in items if i["type"] == "slang"] == ["폼 미쳤다"]


def test_every_slang_occurrence_has_a_position_in_the_original_text():
    text = "진짜 좋았다. 진짜로."
    item = found(text)["진짜"]
    assert item["count"] == 2
    assert [text[s:e] for s, e in item["positions"]] == ["진짜", "진짜"]


def test_unspaced_chat_text_keeps_original_positions():
    text = "오늘진짜너무피곤햇다"
    items = found(text)
    assert [text[s:e] for s, e in items["진짜"]["positions"]] == ["진짜"]
    assert [text[s:e] for s, e in items["너무"]["positions"]] == ["너무"]


def test_two_occurrences_are_not_repetition_but_three_across_texts_are():
    text = "공원을 걸었다."
    assert "공원" not in repeated(text, ["공원에 갔다."])
    items = found(text, ["공원에 갔다.", "공원은 조용했다."], kind="repetition")
    assert items["공원"]["count"] == 3
    assert len(items["공원"]["positions"]) == 1  # positions are in the current text only


def test_separate_periods_are_not_merged():
    assert "공원" not in repeated("공원을 걸었다. 공원은 넓었다.")


def test_conjugations_share_a_base_form():
    text = "밥을 먹었다. 빵도 먹고 싶다. 이따가 또 먹을래."
    assert found(text, kind="repetition")["먹다"]["count"] == 3


def test_particles_pronouns_numbers_and_basic_verbs_are_not_counted():
    text = "나는 하나 있다. 나는 하나 있다. 나는 하나 있다. 그것은 없다. 그것은 없다. 그것은 없다."
    assert repeated(text) == set()


def test_only_the_noun_counts_in_noun_plus_hada():
    text = "약속했다. 약속했다. 약속했다."
    assert repeated(text) == {"약속"}


def test_slang_is_not_counted_again_as_repetition():
    text = "맞는 것 같아. 좋은 것 같아. 진짜 그런 것 같아. 진짜 진짜."
    assert not {"같다", "것", "진짜"} & repeated(text)


def test_laughter_marks_are_not_reported():
    assert find_overused("ㅋㅋ ㅋㅋ ㅋㅋ ㅠㅠ ㅠㅠ ㅠㅠ")["items"] == []


def test_result_includes_eojeol_count_and_reason():
    result = find_overused("오늘 진짜 너무 피곤했다.")
    assert result["eojeol_count"] == 4
    assert result["reason"]


def test_empty_text():
    assert find_overused("")["items"] == []
