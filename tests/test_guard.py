"""Rule: the coach never edits the user's text on its own, and questions and feedback never
contain wording for the user. Alternatives for an awkward part and one example sentence on
request come only through their own fields (see test_teaching.py), never through these checks."""
import pytest

from coach.agent.guard import check_message, check_question

DRAFT = "오늘 친구랑 공원에 갔는데 진짜 너무 좋았다."


@pytest.mark.parametrize("question", [
    "공원에서 어떤 순간이 가장 기억에 남나요?",
    "'진짜 너무 좋았다'고 느낀 건 무엇 때문이었나요?",
    "그때 친구는 어떤 표정이었나요?",
])
def test_real_questions_pass(question):
    assert check_question(question, DRAFT) is None


@pytest.mark.parametrize("text", [
    "'오늘은 친구와 공원을 거닐며 깊은 여운을 느꼈다'라고 써 보면 어때요?",
    "이렇게 써 보세요: 친구와의 산책은 더없이 좋았다.",
    "오늘 친구와 공원에 갔는데 정말 몹시 좋았다.",
    "친구와 걷는 공원은 눈부셨다. 어땠나요?",
    "무엇이 좋았나요? 왜 좋았나요?",
    "",
])
def test_ghostwritten_or_malformed_questions_are_rejected(text):
    assert check_question(text, DRAFT)


def test_a_rewritten_sentence_is_rejected_in_feedback_too():
    assert check_message("오늘 친구와 공원에 갔는데 무척 좋았다.", DRAFT)
    assert check_message("고치면 '산책길이 유난히 환하게 느껴졌다' 정도가 좋아요.", DRAFT)


def test_plain_feedback_passes():
    assert check_message("조사가 어색해서 뜻이 바로 들어오지 않아요.", DRAFT) is None


QUOTED = "후식까지 먹고 나니, 기다린 보람이 있었다. 정말 좋은 하루였다."


@pytest.mark.parametrize("question", [
    "'기다린 보람이 있었다'고 느낀 건 언제였나요?",
    "'후식까지 먹고 나니 기다린 보람이 있었다'는 어떤 기분이었나요?",  # comma left out
    "'기다린  보람이 있었다.'라고 쓴 이유는 무엇인가요?",              # extra space and period
    "'기다린보람이 있었다'는 어떤 뜻인가요?",                          # spacing
])
def test_a_near_exact_quote_of_the_users_words_passes(question):
    assert check_question(question, QUOTED) is None


@pytest.mark.parametrize("question", [
    "'기다린 만큼의 보람이 있었다'고 느낀 건 언제였나요?",
    "'정말 행복한 하루였다'는 어떤 기분인가요?",
    "'후식을 먹으니 오래 기다린 보람을 느꼈다'는 어떤 뜻인가요?",
])
def test_a_rewritten_quote_is_still_blocked(question):
    assert check_question(question, QUOTED)


def test_an_example_sentence_cannot_slip_into_feedback_or_a_question():
    assert check_message("예를 들면: 그날은 손가락 하나 까딱할 힘도 없었다.", DRAFT)
    assert check_question("이렇게 써 보세요: 그날은 힘이 없었다.", DRAFT)
