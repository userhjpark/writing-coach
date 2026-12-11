"""The Streamlit page: the whole flow with a fake model, and what gets written to disk."""
import os
from pathlib import Path

from fakes import FakeDictionaryHTTP, FakeModel, call
from streamlit.testing.v1 import AppTest

from coach.agent.log import DecisionLog
from coach.config import Settings
from coach.dictionary.client import DictionaryClient
from coach.services import Services, build_services
from coach.tools.save_record import RecordStore

ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app.py")
DRAFT = "오늘 진짜 너무 피곤했다. 진짜 아무것도 하기 싫었다."


def snapshot(root: Path) -> dict:
    skip = {".git", ".venv", ".pytest_cache", "my_writing", "__pycache__"}
    files = {}
    for folder, subfolders, names in os.walk(root):
        subfolders[:] = [d for d in subfolders if d not in skip]  # never walk into them
        for name in names:
            path = Path(folder) / name
            files[path] = path.stat().st_mtime_ns
    return files


def start(services=None):
    at = AppTest.from_file(APP, default_timeout=60)
    if services:
        at.session_state["services"] = services
    return at.run()


def send(at, draft=DRAFT):
    at.text_area(key="draft_input").input(draft)
    return at.button(key="send").click().run()


def fake_services(tmp_path, *replies):
    return Services(
        model=FakeModel(*replies),
        dictionary=DictionaryClient("k", cache_dir=None, get=FakeDictionaryHTTP()),
        store=RecordStore(tmp_path, enabled=True),
        log=DecisionLog(),
    )


def texts(at):
    kinds = (at.markdown, at.text, at.info, at.success, at.warning, at.error, at.caption,
             at.subheader)
    return "\n".join(str(e.value) for kind in kinds for e in kind)


def test_app_starts_without_errors():
    at = start()
    assert not at.exception
    assert at.title


def test_without_a_model_only_detection_runs_and_nothing_is_written():
    before = snapshot(ROOT)
    at = send(start())
    assert not at.exception
    assert at.session_state["draft"] == DRAFT
    assert "어절 수: 8" in texts(at) and "진짜" in texts(at)
    assert snapshot(ROOT) == before


def test_deployed_app_has_no_model_and_saves_nothing():
    services = build_services(Settings("k", "k", source="secrets", save_records=False))
    assert services.model is None and not services.store.enabled and services.log.path is None


def test_whole_flow_from_draft_to_judgement(tmp_path):
    services = fake_services(
        tmp_path,
        call("ask_question", question="무엇이 가장 힘들었나요?", reason="이유가 없다"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다",
             suggestions=[{"target_code": "603249", "level": "멋드러지게",
                           "replaces": "진짜 아무것도 하기 싫었다"}]),
        call("report_judgement", natural=True, reason="자연스러워요."),
    )
    at = send(start(services))
    assert "무엇이 가장 힘들었나요?" in texts(at)
    (record,) = services.store.entries()
    assert record["draft"] == DRAFT  # saved before any suggestion

    at.text_area(key="answer_input").input("과제가 많았어요.")
    at.button(key="suggest").click().run()
    assert "발이 넓다" in texts(at)
    assert "사귀어 아는 사람이 많아" in texts(at)
    assert "빼도 뜻이 통하는지" in texts(at)
    captions = [c.value for c in at.caption]
    assert "내 글: 진짜 아무것도 하기 싫었다 → 이렇게 바꿔본다면?" in captions  # small and muted
    assert any(m.value.startswith("### 발이 넓다") for m in at.markdown)  # the main item

    at.text_area(key="revised_input").input("내 친구는 발이 넓다.")
    at.button(key="judge").click().run()
    assert not at.exception
    assert "자연스러워요." in texts(at)
    record = services.store.load(record["id"])
    assert record["draft"] == DRAFT and record["revised"] == "내 친구는 발이 넓다."
    assert record["judgement"]["natural"] is True


def test_sending_the_same_draft_again_saves_it_once(tmp_path):
    question = call("ask_question", question="무엇이 힘들었나요?", reason="이유가 없다")
    services = fake_services(tmp_path, question, question)
    send(send(start(services)))
    assert len(services.store.entries()) == 1


def test_own_prompt_is_saved_with_the_draft(tmp_path):
    services = fake_services(
        tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="이유가 없다"))
    at = start(services)
    at.text_input(key="own_prompt").input("내가 정한 글감")
    send(at)
    assert services.store.entries()[0]["prompt_text"] == "내가 정한 글감"


def test_missing_prompt_file_shows_a_message(tmp_path, monkeypatch):
    from coach.tools import pick_prompt

    monkeypatch.setattr(pick_prompt.pick_prompt, "__defaults__", (None, tmp_path / "none.json"))
    at = start(fake_services(tmp_path))
    at.button(key="pick").click().run()
    assert not at.exception
    assert "직접 입력" in texts(at)


def test_a_blocked_question_is_visible_and_a_fallback_is_asked(tmp_path):
    blocked = call("ask_question", question="'오늘은 몹시 지치는 하루였다'는 어떤 뜻인가요?",
                   reason="뜻을 묻는다")
    at = send(start(fake_services(tmp_path, blocked, blocked, blocked)))
    assert not at.exception
    assert "가장 전하고 싶은" in texts(at)
    assert "막힌 질문: '오늘은 몹시 지치는 하루였다'" in texts(at)


def test_geot_gatda_shows_a_question_and_no_other_sentence(tmp_path):
    services = fake_services(
        tmp_path, call("ask_question", question="무엇을 보고 그렇게 생각했나요?", reason="근거"))
    at = send(start(services), "자리가 없을 것 같았다.")
    at.button(key="suggest").click().run()
    assert not at.exception
    assert "짐작이에요, 내 마음이에요? 내 마음이면 단정해서 써 봐도 돼요." in texts(at)
    assert "빼도" not in texts(at)
    assert "찾지 못했어요" not in texts(at)
    assert "이렇게 바꿔본다면" not in texts(at)  # nothing to change it to
