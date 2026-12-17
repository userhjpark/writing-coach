"""The suggestion instructions remind the model of two limits (user-testing feedback, item 2)."""
from coach.agent.prompts import suggestion


def test_a_suggestion_must_keep_the_meaning_of_the_phrase():
    text = suggestion()
    assert "뜻을 그대로 지켜" in text
    assert "건강이 최고" in text and "소중하다" in text  # the case that went wrong


def test_common_everyday_words_are_일상_not_어른스럽게():
    text = suggestion()
    assert "흔히 쓰는 낱말" in text and "어른스럽게가 아니다" in text
