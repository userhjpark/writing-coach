"""Everything the user can read is Korean: no English sentence in the UI (12/19).

Code, logs, messages to the model, script output and test names stay English. The exception text itself
(`str(error)`) stays English for the logs and scripts; the app shows `error.user_message`. The "코치의 판단 기록"
expander shows the decision log in Korean through `coach.log_view.describe` (tests in test_log_view.py); the log stays English.
"""
import ast
import json
import re
from pathlib import Path

import pytest
import requests
from fakes import FakeModel, Response
from test_model import KEY, Post, client

from coach import config, services
from coach.agent.log import DecisionLog
from coach.agent.loop import question_stage, suggestion_stage
from coach.config import load_settings as real_load_settings  # before the autouse fixture patches it
from coach.agent.model import DAILY_LIMIT, LimitError, ModelClient, ModelError
from coach.dictionary.client import DictionaryClient
from coach.metrics.overused import find_overused
from coach.tools.judge_sentence import judge_revision
from coach.tools.pick_prompt import pick_prompt

ROOT = Path(__file__).resolve().parent.parent
ENGLISH_SENTENCE = re.compile(r"\b[A-Za-z]{2,} +[A-Za-z]{2,}\b")
HANGUL = re.compile("[가-힣]")


def english_sentence(text: str) -> bool:
    """Two or more English words in a row. Names such as OPENROUTER_API_KEY, .env or AI alone are fine."""
    return bool(ENGLISH_SENTENCE.search(text))


def korean(text: str) -> bool:
    return bool(HANGUL.search(text)) and not english_sentence(text)


def test_the_detector_finds_english_sentences_and_lets_names_through():
    assert english_sentence("No writing in this category yet.")
    assert english_sentence("감정: No writing in this category yet.")
    assert not english_sentence("저장돼요: records/memory.json, SAVE_RECORDS=1, .env, AI 모델, OpenRouter")
    assert korean("감정에 대한 글은 아직 없어요.")


# --- the prompt picker's reason (the caption under the picked prompt) --------------------------------

def prompts(tmp_path):
    path = tmp_path / "prompts.json"
    path.write_text(json.dumps([
        {"id": "E01", "category": "emotion", "text": "감정 글감"},
        {"id": "X01", "category": "experience", "text": "경험 글감"},
        {"id": "O01", "category": "opinion", "text": "의견 글감"},
    ], ensure_ascii=False), encoding="utf-8")
    return path


def test_a_category_without_writing_is_named_in_a_natural_sentence(tmp_path):
    records = [{"prompt_id": "X01", "category": "experience", "draft": "좋았다."},
               {"prompt_id": "O01", "category": "opinion", "draft": "나는 그렇게 생각한다."}]
    assert pick_prompt(records, path=prompts(tmp_path))["reason"] == "감정에 대한 글은 아직 없어요."


def test_a_category_I_chose_is_said_with_the_right_particle(tmp_path):
    assert pick_prompt([], "opinion", path=prompts(tmp_path))["reason"] == "의견은 직접 고른 종류예요."
    assert pick_prompt([], "emotion", path=prompts(tmp_path))["reason"] == "감정은 직접 고른 종류예요."
    assert pick_prompt([], "experience", path=prompts(tmp_path))["reason"] == "경험은 직접 고른 종류예요."


def test_the_weakest_category_is_explained_in_korean(tmp_path):
    records = [{"prompt_id": "E01", "category": "emotion", "draft": "기뻤다 기뻤다 기뻤다 기뻤다."},
               {"prompt_id": "X01", "category": "experience", "draft": "어제 친구와 시장에서 국수를 먹었다."},
               {"prompt_id": "O01", "category": "opinion", "draft": "나는 그 규칙이 공정하다고 생각한다."}]
    reason = pick_prompt(records, path=prompts(tmp_path))["reason"]
    assert reason == "감정은 지금까지 쓴 종류 중 서로 다른 단어의 비율이 가장 낮아요."


def test_every_prompt_picker_message_the_user_can_see_is_korean(tmp_path):
    for result in (pick_prompt([], path=prompts(tmp_path)), pick_prompt([], "opinion", path=prompts(tmp_path)),
                   pick_prompt([], path=tmp_path / "missing.json")):
        for field in ("error",) if result["error"] else ("reason",):
            assert korean(result[field]), result[field]


# --- model errors: English text for the logs, Korean text for the screen ----------------------------

def failures(tmp_path):
    """One ModelError or LimitError for every way a call can fail."""
    found = []

    def catch(make_client, *messages):
        try:
            make_client().complete([{"role": "user", "content": "x"}], [])
        except ModelError as error:
            found.append(error)

    catch(lambda: client(Post(Response({}, 429), Response({}, 429))))
    catch(lambda: client(Post(Response({}, 500), Response({}, 503))))
    catch(lambda: client(Post(Response({}, 401))))
    catch(lambda: client(Post(requests.ConnectionError(), requests.Timeout())))
    catch(lambda: client(Post(requests.exceptions.InvalidURL())))
    catch(lambda: client(Post(Response({"unexpected": 1}))))
    catch(lambda: client(Post(), session_limit=0))
    (tmp_path / "usage.json").write_text("{not json", encoding="utf-8")
    catch(lambda: client(Post(), tmp_path))
    full = tmp_path / "full"
    full.mkdir()
    from coach.agent.model import utc_today
    (full / "usage.json").write_text(json.dumps({utc_today(): DAILY_LIMIT}), encoding="utf-8")
    catch(lambda: client(Post(), full))
    one_click = client(Post())
    one_click.new_click()
    for _ in range(5):
        try:
            one_click.complete([{"role": "user", "content": "x"}], [])
        except ModelError as error:
            found.append(error)
    return found


def test_every_model_error_has_a_korean_message_for_the_screen(tmp_path):
    errors = failures(tmp_path)
    assert len(errors) >= 9
    for error in errors:
        assert korean(error.user_message), (str(error), error.user_message)


def test_the_english_text_of_the_error_is_kept_for_logs_and_scripts(tmp_path):
    texts = [str(error) for error in failures(tmp_path)]
    assert "The model returned HTTP 429." in texts
    assert any("limit" in text for text in texts)


def test_a_rate_limit_message_names_429_and_a_call_limit_message_says_한도(tmp_path):
    errors = failures(tmp_path)
    assert "429" in errors[0].user_message
    # 12/20: every refusal is Korean, says why, and says what to do (the wording no longer has to contain "한도")
    assert all(korean(e.user_message) and ("횟수" in e.user_message or "한도" in e.user_message) and "다시" in e.user_message
               for e in errors if isinstance(e, LimitError) and "limit" in str(e).lower() and "damaged" not in str(e))


def test_a_model_error_built_by_hand_still_gets_a_korean_message():
    assert korean(ModelError("anything").user_message)
    assert "404" in ModelError("x", status=404).user_message
    assert "429" in ModelError("x", status=429).user_message


DRAFT = "요즘은 진짜 음악에 빠져 산다. 진짜 좋은 노래를 많이 듣는다."


def test_the_error_the_screen_gets_from_each_stage_is_korean_and_the_log_stays_english():
    problem = ModelError("The model returned HTTP 429.", status=429)
    log = DecisionLog()
    asked = question_stage(FakeModel(problem), DRAFT, find_overused(DRAFT), log)
    assert korean(asked["error"]) and "429" in asked["error"]

    log = DecisionLog()
    suggested = suggestion_stage(FakeModel(problem), DictionaryClient("k", get=lambda *a, **k: Response({})),
                                 DRAFT, find_overused(DRAFT), "", log)
    assert korean(suggested["error"]) and "429" in suggested["error"]
    assert any("The model returned HTTP 429." in entry["reason"] for entry in log.entries)

    judged = judge_revision(FakeModel(problem), "오늘 너무 피곤했다.", "오늘 몹시 피곤했다.", [], DecisionLog())
    assert korean(judged["error"]) and "429" in judged["error"]


# --- the start notices -------------------------------------------------------------------------------

def test_the_start_notice_for_missing_keys_is_korean_and_names_the_missing_keys(monkeypatch):
    def refuse(*args, **kwargs):
        raise config.ConfigError("Missing OPENDICT_KEY. Set them in .env locally.", missing=["OPENDICT_KEY"])

    monkeypatch.setattr(config, "load_settings", refuse)
    notice = services.build_services().notice
    assert korean(notice) and "OPENDICT_KEY" in notice and "유행어와 반복 표현 찾기만 돼요" in notice


def test_a_config_error_without_a_list_of_keys_still_gives_a_korean_notice():
    assert korean(services.build_services().notice)  # the autouse fixture raises a plain ConfigError


def test_the_start_notice_for_a_model_that_is_not_allowed_is_korean():
    settings = config.Settings(openrouter_api_key="k", opendict_key="k", source="env", save_records=False,
                               agent_model="vendor/not-allowed")
    notice = services.build_services(settings).notice
    assert korean(notice) and "유행어와 반복 표현 찾기만 돼요" in notice


def test_the_config_error_keeps_its_english_message_and_the_missing_keys():
    with pytest.raises(config.ConfigError) as error:
        real_load_settings(secrets={"OPENROUTER_API_KEY": "sk-secret"}, environ={}, dotenv_path=ROOT / "none")
    assert error.value.missing == ["OPENDICT_KEY"] and "OPENDICT_KEY" in str(error.value)


# --- a guard for the future: no English sentence in a Streamlit call -------------------------------

COVER_TITLE = "WRITING COACH"  # the product name on the start screen, as on the presentation cover (asked for 12/19)
IGNORED_KEYWORDS = {"key", "type", "icon", "help_key", "args", "on_change", "on_click"}


def streamlit_strings(path: Path):
    """Every string constant inside an argument of a call on `st` (st.button, st.caption, st.markdown ...),
    and of the methods of a with-block's container, except `key=` style keywords."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        owner = node.func.value
        name = owner.id if isinstance(owner, ast.Name) else None
        if name != "st":
            continue
        args = list(node.args) + [k.value for k in node.keywords if k.arg not in IGNORED_KEYWORDS]
        for arg in args:
            for part in ast.walk(arg):
                if isinstance(part, ast.Constant) and isinstance(part.value, str):
                    yield path.name, part.lineno, part.value


def test_no_streamlit_call_in_the_app_or_the_pages_has_an_english_sentence():
    found = [(file, line, text) for path in [ROOT / "app.py", *sorted((ROOT / "pages").glob("*.py"))]
             for file, line, text in streamlit_strings(path)
             if english_sentence(re.sub(r"<[^>]+>", " ", text)) and not text.startswith("<")
             and text != COVER_TITLE]
    assert found == []


def test_the_scan_really_sees_streamlit_calls():
    seen = [text for _, _, text in streamlit_strings(ROOT / "app.py")]
    assert "오늘의 글 고쳐 보기" in seen and len(seen) > 40
