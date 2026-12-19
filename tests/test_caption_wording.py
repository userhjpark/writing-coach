"""12/20: the caption under the suggest button says the AI uses the answer as a reference, and no longer says the
coach does not reply to it."""
from test_app import send, start, fake_services
from fakes import call

CAPTION = "AI가 내 글과 대답을 참고해서 사전에서 바꿔 쓸 표현을 찾아요."


def test_the_caption_under_the_suggest_button(tmp_path):
    at = send(start(fake_services(tmp_path, call("ask_question", question="어떤 마음이었나요?", reason="근거"))), "진짜 너무 피곤했다.")
    captions = [c.value for c in at.caption]
    assert CAPTION in captions
    assert not any("답장" in c for c in captions)
