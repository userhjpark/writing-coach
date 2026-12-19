"""12/20: a grader trying the public page once hit the 10-calls-per-session limit during a full run (send, question,
suggestions, judge, re-judge one sentence), and the re-judge only said "이 문장은 판정을 받지 못했어요." with no reason.

Public page: 30 calls per session, 150 a day for everyone. Local: 30 per session (since 12/20), 300 a day.
Every refusal says why in Korean, and a sentence that got no verdict says why too."""
import pytest
from fakes import FakeModel, Response, call
from test_app import send, start, fake_services

from coach.agent.model import DAILY_LIMIT, PUBLIC_DAILY_LIMIT, PUBLIC_SESSION_LIMIT, SESSION_LIMIT, LimitError, ModelClient
from coach.services import build_services
from coach.config import Settings

KEY = "sk-test"


class Post:
    def __init__(self):
        self.calls = 0

    def __call__(self, *a, **k):
        self.calls += 1
        return Response({"choices": [{"message": {"content": "x"}}]})


def test_the_limits():
    assert (PUBLIC_SESSION_LIMIT, PUBLIC_DAILY_LIMIT) == (30, 150)
    assert (SESSION_LIMIT, DAILY_LIMIT) == (30, 300)  # local: 30 per session since 12/20 (was 10); the daily cap stays 300


def test_the_public_page_builds_its_client_with_30_per_session(tmp_path):
    settings = Settings(openrouter_api_key=KEY, opendict_key="k", agent_model="anthropic/claude-haiku-5.5",
                        save_records=False, source="secrets")
    model = build_services(settings).model
    assert model.session_limit == 30 and model.daily_limit == 150 and model.public


def refused(session_limit, public, calls):
    client = ModelClient(KEY, "z-ai/glm-5.3:free", post=Post(), sleep=lambda s: None, session_limit=session_limit,
                         public=public)
    for _ in range(calls):
        client.complete([], [])
    with pytest.raises(LimitError) as error:
        client.complete([], [])
    return error.value


def test_the_session_limit_says_why_and_how_to_get_calls_back_on_the_public_page():
    error = refused(30, True, 30)
    assert error.user_message == "이번 방문에서 코치를 부를 수 있는 횟수를 다 썼어요. 새로고침하면 다시 쓸 수 있어요."


def test_the_session_limit_says_why_locally_too():
    message = refused(30, False, 30).user_message
    assert "횟수(30번)를 다 썼어요" in message and "다시 쓸 수 있어요" in message
    assert "한도에 닿았어요" not in message


def test_the_one_click_limit_and_the_daily_cap_are_korean_reasons():
    from coach.agent.model import CLICK_LIMIT
    client = ModelClient(KEY, "z-ai/glm-5.3:free", post=Post(), sleep=lambda s: None, session_limit=99)
    client.new_click()
    for _ in range(CLICK_LIMIT):
        client.complete([], [])
    with pytest.raises(LimitError) as error:
        client.complete([], [])
    assert "버튼 한 번에" in error.value.user_message and "다시 눌러" in error.value.user_message


# --- the re-judge --------------------------------------------------------------------------------------------------

DRAFT = "진짜 너무 피곤했다."


def judged_page(tmp_path, *extra):
    report = call("report_judgements", results=[
        {"number": 1, "natural": False, "reason": "어색해요.", "strength": "", "to_work_on": "", "question": "",
         "part": "", "alternatives": [], "example": ""}])
    services = fake_services(
        tmp_path, call("ask_question", question="그때 어떤 마음이었나요?", reason="근거"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게", "replaces": "진짜 너무 피곤했다"}]),
        report, *extra)
    at = send(start(services), DRAFT)
    at.button(key="suggest").click().run()
    at.text_area(key="revised_input").input("몹시 지쳐서 힘이 없었다.").run()
    at.button(key="judge").click().run()
    assert not at.exception
    return at, services


def test_when_the_re_judge_is_refused_the_reason_stays_on_the_page_in_korean(tmp_path):
    at, services = judged_page(tmp_path)

    def refuse(messages, tools):
        raise LimitError("This session reached its limit of 30 model calls.",
                         ko="이번 방문에서 코치를 부를 수 있는 횟수를 다 썼어요. 새로고침하면 다시 쓸 수 있어요.")
    services.model.complete = refuse
    at.text_area(key="redo_0").input("몹시 지쳐서 쓰러질 것 같았다.").run()
    at.button(key="rejudge_0").click().run()
    assert not at.exception
    errors = [e.value for e in at.error]  # an error line, not only a toast that disappears
    assert "이번 방문에서 코치를 부를 수 있는 횟수를 다 썼어요. 새로고침하면 다시 쓸 수 있어요." in errors


def test_a_sentence_the_model_did_not_answer_says_why(tmp_path):
    from coach.tools.judge_sentence import _not_judged
    item = _not_judged({"sentence": "몹시 피곤했다."})
    assert item["reason"] != "이 문장은 판정을 받지 못했어요."
    assert "판정" in item["reason"] and ("보내" in item["reason"] or "받지 못" in item["reason"]) and "다시" in item["reason"]
