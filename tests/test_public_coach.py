"""The public Streamlit Cloud page runs the full coach (12/19), with safeguards:

- its own daily cap of 150 model calls (60 until 12/20), 30 per visit per UTC day, shared by every visitor (a counter file, numbers only);
- a friendly Korean message when the cap is reached (the slang/repeat finder keeps working);
- nothing a visitor writes is saved: no records, no decision log file, no memory file, no dictionary cache.
The local app is unchanged (300 calls a day, saving only with SAVE_RECORDS=1)."""
import json
import threading
from pathlib import Path

import pytest
from fakes import FakeDictionaryHTTP, FakeModel, Response, call
from test_app import DRAFT, send, start
from test_korean_ui import korean
from test_model import KEY, OK, Post

from coach import services
from coach.agent.log import DecisionLog
from coach.agent.model import DAILY_LIMIT, PUBLIC_DAILY_LIMIT, PUBLIC_SESSION_LIMIT, SESSION_LIMIT, LimitError, ModelClient, utc_today
from coach.config import Settings
from coach.dictionary.client import DictionaryClient
from coach.privacy import privacy_line
from coach.services import Services, build_services
from coach.tools.save_record import RecordStore

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = Settings("or-key", "dict-key", source="secrets", save_records=False)
LOCAL = Settings("or-key", "dict-key", source="env", save_records=True)


@pytest.fixture
def public_usage(tmp_path, monkeypatch):
    path = tmp_path / "public_usage.json"
    monkeypatch.setattr(services, "PUBLIC_USAGE", path)
    return path


def public_client(path, post=None, **kwargs):
    kwargs.setdefault("sleep", lambda s: None)
    kwargs.setdefault("session_limit", 1000)
    return ModelClient(KEY, "z-ai/glm-5.3:free", usage_path=path, post=post or Post(), daily_limit=PUBLIC_DAILY_LIMIT,
                       public=True, **kwargs)


# --- the public page builds the full coach ----------------------------------------------------------

def test_the_public_daily_cap_is_sixty_and_the_local_one_is_unchanged():
    assert PUBLIC_DAILY_LIMIT == 150 and DAILY_LIMIT == 300


def test_the_public_page_has_the_model_and_the_dictionary(public_usage):
    built = build_services(PUBLIC)
    assert isinstance(built.model, ModelClient) and built.model.daily_limit == 150 and built.model.public is True
    assert isinstance(built.dictionary, DictionaryClient) and built.hosted is True and built.notice == ""


def test_the_public_page_saves_nothing_a_visitor_writes(public_usage):
    built = build_services(PUBLIC)
    assert built.store.enabled is False and built.log.path is None
    assert built.memory.enabled is False and built.rewrites_dir is None
    assert built.dictionary._cache_dir is None  # not even the searched words are written to disk
    assert built.store.save_draft("방문자의 글")["saved"] is False


def test_the_public_counter_is_a_file_in_the_system_temp_folder_not_in_the_repo():
    assert services.PUBLIC_USAGE.name == "writing_coach_public_usage.json"
    assert ROOT not in services.PUBLIC_USAGE.parents


def test_the_local_app_is_unchanged(tmp_path):
    built = build_services(LOCAL)
    assert built.model.daily_limit == 300 and built.model.public is False
    assert built.model._usage_path == services.RECORDS / "usage.json"
    assert built.store.enabled is True and built.rewrites_dir is not None and built.hosted is False
    assert built.dictionary._cache_dir == services.CACHE
    no_save = build_services(Settings("k", "k", source="env", save_records=False))
    assert no_save.store.enabled is False and "SAVE_RECORDS=1" in no_save.notice


def test_a_wrong_model_name_on_the_public_page_gives_the_detection_only_notice(public_usage):
    built = build_services(Settings("k", "k", source="secrets", save_records=False, agent_model="x/not-allowed"))
    assert built.model is None and built.hosted is True and korean(built.notice)


# --- the cap: 150 calls a UTC day shared by every visitor -----------------------------------------

def test_150_calls_then_a_friendly_korean_message(tmp_path):
    path = tmp_path / "u.json"
    post = Post()
    c = public_client(path, post)
    for _ in range(150):
        c.complete([], [])
    with pytest.raises(LimitError) as error:
        c.complete([], [])
    assert post.calls == 150 and c.remaining_today() == 0
    message = error.value.user_message
    assert korean(message) and "150번" in message and "한도" not in message.split("150번")[0]
    assert "한국 시간 오전 9시" in message and "유행어와 반복 표현 찾기" in message
    assert "OpenRouter" not in message and "1000" not in message  # that is the local note, not the public one


def test_the_cap_is_shared_by_every_visitor(tmp_path):
    path = tmp_path / "u.json"
    post = Post()
    for visitor in range(15):
        c = public_client(path, post)
        for _ in range(10):
            c.complete([], [])
    with pytest.raises(LimitError):
        public_client(path, post).complete([], [])
    assert post.calls == 150


def test_many_visitors_at_once_never_get_more_than_150_calls(tmp_path):
    path = tmp_path / "u.json"
    post = Post()
    results = []

    def visitor():
        c = public_client(path, post)
        for _ in range(10):
            try:
                c.complete([], [])
                results.append("ok")
            except LimitError:
                results.append("limit")

    threads = [threading.Thread(target=visitor) for _ in range(20)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert results.count("ok") == 150 and results.count("limit") == 50 and post.calls == 150


def test_the_cap_starts_again_on_a_new_utc_day(tmp_path, monkeypatch):
    from coach.agent import model as model_module
    path = tmp_path / "u.json"
    path.write_text(json.dumps({"2026-12-18": 150}), encoding="utf-8")
    monkeypatch.setattr(model_module, "utc_today", lambda: "2026-12-19")
    assert public_client(path).remaining_today() == 150


def test_the_counter_file_holds_numbers_only(tmp_path):
    path = tmp_path / "u.json"
    c = public_client(path)
    c.complete([{"role": "user", "content": "방문자의 비밀 글"}], [])
    saved = path.read_text(encoding="utf-8")
    assert json.loads(saved) == {utc_today(): 1} and "비밀" not in saved


def test_the_local_client_message_is_still_the_local_one(tmp_path):
    path = tmp_path / "u.json"
    path.write_text(json.dumps({utc_today(): DAILY_LIMIT}), encoding="utf-8")
    c = ModelClient(KEY, "z-ai/glm-5.3:free", usage_path=path, post=Post(), sleep=lambda s: None)
    with pytest.raises(LimitError) as error:
        c.complete([], [])
    assert "300번" in error.value.user_message and "공개 페이지" not in error.value.user_message


# --- the page ---------------------------------------------------------------------------------------

def public_services(tmp_path, post=None, *replies):
    model = public_client(tmp_path / "usage.json", post, session_limit=PUBLIC_SESSION_LIMIT)
    return Services(model=model, dictionary=DictionaryClient("k", get=FakeDictionaryHTTP()),
                    store=RecordStore(tmp_path / "records", enabled=False), log=DecisionLog(), hosted=True)


def test_the_public_page_runs_the_coach_and_writes_no_file(tmp_path):
    reply = {"choices": [{"message": call("ask_question", question="무엇이 가장 힘들었나요?", reason="이유가 없다")}]}
    post = Post(Response(reply))
    built = public_services(tmp_path, post)
    before = {p for p in tmp_path.rglob("*")}
    at = send(start(built))
    assert not at.exception and "무엇이 가장 힘들었나요?" in "\n".join(str(m.value) for kind in (at.markdown, at.info) for m in kind)
    assert post.calls == 1
    new = {p for p in tmp_path.rglob("*")} - before
    assert {p.name for p in new} == {"usage.json"}  # only the counter; no records, no log, no memory


def test_when_the_cap_is_reached_the_page_says_so_kindly_and_the_finder_still_works(tmp_path):
    (tmp_path / "usage.json").write_text(json.dumps({utc_today(): 150}), encoding="utf-8")
    post = Post()
    at = send(start(public_services(tmp_path, post)))
    assert not at.exception and post.calls == 0
    errors = [e.value for e in at.error]
    assert errors and all(korean(e) and "150번" in e and "한국 시간 오전 9시" in e for e in errors)
    assert "진짜" in "\n".join(str(m.value) for m in at.markdown)  # the slang/repeat finder still shows its result


def test_the_remaining_calls_line_names_the_public_cap_not_the_free_model_limit(tmp_path):
    reply = {"choices": [{"message": call("ask_question", question="무엇이 가장 힘들었나요?", reason="이유가 없다")}]}
    at = send(start(public_services(tmp_path, Post(Response(reply)))))
    line = next(c.value for c in at.caption if "남은 모델 호출" in c.value)
    assert "149번" in line and "모든 방문자" in line and "150번" in line and "OpenRouter" not in line


# --- the privacy sentence for the public page with the coach on --------------------------------------

def test_the_public_privacy_sentence_with_the_coach_on():
    line = privacy_line(model=True, saving=False, hosted=True)
    assert line == ("보내기를 누르면 이 글이 표현 코치를 위해 AI 모델로 전달돼요. "
                    "이름이나 주소 같은 개인정보는 빼고 써 주세요. 글은 서버에 저장되지 않고, 창을 닫으면 사라져요.")


# --- the secrets to set on Streamlit Cloud ---------------------------------------------------------

def test_the_secrets_example_lists_the_two_keys_and_the_optional_model():
    example = (ROOT / ".streamlit" / "secrets.toml.example").read_text(encoding="utf-8")
    assert "OPENROUTER_API_KEY" in example and "OPENDICT_KEY" in example and "AGENT_MODEL" in example
    import re
    assert not re.search(r"^\s*SAVE_RECORDS\s*=", example, re.M)  # saving is never turned on in the public page
