"""Action buttons say "보냈어요 ✓" and stay disabled once done, until the text they acted on changes (E1)."""
from fakes import call
from test_app import DRAFT, fake_services, send, start, suggested, two_phrase_services

DONE = "보냈어요 ✓"


def test_the_send_button_is_done_after_sending_and_comes_back_when_the_draft_changes(tmp_path):
    at = send(start(fake_services(tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="근거"))))
    assert not at.exception
    assert at.button(key="send").label == DONE and at.button(key="send").disabled
    at.text_area(key="draft_input").input(DRAFT + " 그래서 쉬었다.").run()
    assert at.button(key="send").label == "코치에게 보내기" and not at.button(key="send").disabled


def test_the_send_button_is_ready_before_anything_is_sent():
    at = start()
    assert at.button(key="send").label == "코치에게 보내기" and not at.button(key="send").disabled


def test_an_empty_draft_does_not_mark_the_button_done():
    at = start()
    at.button(key="send").click().run()
    assert at.button(key="send").label == "코치에게 보내기"
    assert any("먼저 글을 써" in w.value for w in at.warning)


def test_the_chat_spelling_question_is_not_swallowed_by_the_button(tmp_path):
    services = fake_services(tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="근거"))
    at = send(start(services), "오늘 시험 미쳣다. 진짜 너무 힘들었다.")
    assert not at.exception
    assert any("먼저 아래 질문에 답한" in i.value for i in at.info)  # the message stays on the page
    assert at.button(key="send").label == "코치에게 보내기"  # not sent yet: I answer, then send


def test_the_suggest_button_is_done_after_suggesting_and_comes_back_when_my_answer_changes(tmp_path):
    at, _ = suggested(tmp_path)
    assert at.button(key="suggest").label == DONE and at.button(key="suggest").disabled
    at.text_area(key="answer_input").input("다른 대답이에요.").run()
    assert at.button(key="suggest").label == "표현 추천 받기" and not at.button(key="suggest").disabled


def test_the_judge_button_is_done_after_judging_and_comes_back_when_the_rewrite_changes(tmp_path):
    reply = call("report_judgements", results=[{"number": 1, "natural": True, "reason": "좋아요.",
                                                "strength": "a", "to_work_on": "b"}])
    at, _ = suggested(tmp_path, reply)
    assert at.button(key="judge").label == "판정 받기"
    at.text_area(key="revised_input").input(DRAFT.replace("진짜 아무것도 하기 싫었다.", "손가락 하나 까딱하기 싫었다."))
    at.button(key="judge").click().run()
    assert not at.exception
    assert at.button(key="judge").label == DONE and at.button(key="judge").disabled
    at.text_area(key="revised_input").input("전혀 다른 글이다.").run()
    assert at.button(key="judge").label == "판정 받기" and not at.button(key="judge").disabled


def test_the_results_stay_on_the_page_after_the_button_turns_done(tmp_path):
    at, _ = suggested(tmp_path)
    assert "발이 넓다" in "\n".join(str(m.value) for m in at.markdown)
