"""The privacy notice sits in a small caption directly under "코치에게 보내기" (12/19).

It says what really happens in the mode the app runs in, and there are no pop-ups or consent prompts. The last
tests check that the app talks to nothing but the coach model (OpenRouter) and the dictionary API (우리말샘)."""
import ast
import re
import tomllib
from pathlib import Path

import pytest
from test_app import fake_services, start
from test_korean_ui import korean

from coach import config, services
from coach.privacy import privacy_line

ROOT = Path(__file__).resolve().parent.parent
SOURCES = [ROOT / "app.py", *sorted((ROOT / "pages").glob("*.py")), *sorted((ROOT / "coach").rglob("*.py"))]


# --- the sentences ---------------------------------------------------------------------------------

def test_with_the_model_and_saving_on_it_says_what_is_sent_and_where_it_is_saved():
    assert privacy_line(model=True, saving=True, hosted=False) == (
        "보내기를 누르면 이 글이 표현 코치를 위해 AI 모델로 전달돼요. "
        "이름이나 주소 같은 개인정보는 빼고 써 주세요. 글은 이 컴퓨터에만 저장돼요.")


def test_with_the_model_and_saving_off_it_says_nothing_is_saved():
    line = privacy_line(model=True, saving=False, hosted=False)
    assert line.startswith("보내기를 누르면 이 글이 표현 코치를 위해 AI 모델로 전달돼요.")
    assert line.endswith("글은 저장되지 않아요.") and "이 컴퓨터에만" not in line


def test_on_the_public_page_without_the_coach_the_text_is_not_sent_to_a_model_and_not_saved():
    line = privacy_line(model=False, saving=False, hosted=True)
    assert "AI 모델로 보내지 않" in line and "저장" in line and "창을 닫으면 사라져요" in line
    assert "서버" in line  # it is honest that the text reaches the server that runs the page
    assert "이 컴퓨터에만 저장" not in line and "AI 모델로 전달돼요" not in line


def test_without_a_model_the_text_is_neither_sent_to_a_model_nor_saved():
    line = privacy_line(model=False, saving=False, hosted=False)
    assert "표현을 찾는 데만 쓰이고" in line and "AI 모델로 보내지도 파일로 저장하지도 않아요" in line
    assert "이 컴퓨터" not in line  # a public page with no secrets looks the same, so it must not claim that


@pytest.mark.parametrize("model, saving, hosted", [(True, True, False), (True, False, False), (True, False, True),
                                                   (False, False, True), (False, False, False)])
def test_every_sentence_is_korean_with_no_pop_up_words(model, saving, hosted):
    line = privacy_line(model, saving, hosted)
    assert korean(line) and "동의" not in line and "?" not in line


# --- where it is on the page -----------------------------------------------------------------------

def flat(node, out):
    for child in getattr(node, "children", {}).values():
        if getattr(child, "type", None) == "button":
            out.append(("button", child.label))
        elif getattr(child, "type", None) in ("caption", "warning", "info", "text_area", "markdown"):
            out.append((child.type, str(getattr(child, "value", ""))))
        flat(child, out)
    return out


def test_the_notice_is_the_caption_right_under_the_send_button_and_not_at_the_top(tmp_path):
    at = start(fake_services(tmp_path))
    items = flat(at.main, [])
    line = privacy_line(model=True, saving=True, hosted=False)
    button = next(i for i, (kind, text) in enumerate(items) if kind == "button" and text == "코치에게 보내기")
    assert items[button + 1] == ("caption", line)
    assert [i for i, (kind, text) in enumerate(items) if text == line] == [button + 1]
    assert not any(kind == "caption" and "AI 모델" in text for kind, text in items[:button])  # nothing above it


def test_the_old_captions_at_the_top_are_gone(tmp_path):
    at = start(fake_services(tmp_path))
    captions = [c.value for c in at.caption]
    assert not any("records/ 폴더에 저장되고" in c or "브라우저 세션 안에서만" in c for c in captions)


def test_after_sending_the_button_changes_but_the_notice_stays_under_it(tmp_path):
    from fakes import call
    from test_app import send
    at = send(start(fake_services(tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="이유가 없다"))))
    items = flat(at.main, [])
    button = next(i for i, (kind, text) in enumerate(items) if kind == "button" and text.startswith("보냈어요"))
    assert items[button + 1][0] == "caption" and "AI 모델로 전달돼요" in items[button + 1][1]


def test_the_page_picks_the_sentence_for_the_mode(tmp_path):
    cases = [(fake_services(tmp_path), "이 컴퓨터에만 저장돼요")]
    hosted = fake_services(tmp_path)
    hosted.model, hosted.dictionary, hosted.hosted = None, None, True
    hosted.store.enabled = False
    cases.append((hosted, "AI 모델로 보내지 않"))
    for services_, expected in cases:
        at = start(services_)
        assert any(expected in c.value for c in at.caption), expected


# --- what really happens on the public page (the code, not a promise) ------------------------------

def test_the_public_page_saves_nothing_and_is_marked_hosted(tmp_path, monkeypatch):
    monkeypatch.setattr(services, "PUBLIC_USAGE", tmp_path / "public_usage.json")
    settings = config.Settings(openrouter_api_key="k", opendict_key="k", source="secrets", save_records=False)
    built = services.build_services(settings)  # since 12/19 the public page runs the coach (test_public_coach.py)
    assert built.store.enabled is False and built.rewrites_dir is None and built.hosted is True


def test_a_local_run_is_not_marked_as_hosted():
    assert services.build_services().hosted is False  # no keys in tests: detection only, still local


# --- no pop-ups and no consent prompts --------------------------------------------------------------

POPUPS = {"dialog", "experimental_dialog", "popover", "modal"}


def test_there_is_no_dialog_popover_or_modal_anywhere():
    found = []
    for path in SOURCES:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Attribute) and node.attr in POPUPS and isinstance(node.value, ast.Name) \
                    and node.value.id == "st":
                found.append((path.name, node.lineno, node.attr))
    assert found == []


def test_nothing_on_screen_asks_for_consent():
    strings = [c.value for path in [ROOT / "app.py", *sorted((ROOT / "pages").glob("*.py"))]
               for c in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
               if isinstance(c, ast.Constant) and isinstance(c.value, str)]
    assert not [s for s in strings if "동의" in s or "consent" in s.lower() or "I agree" in s]


# --- nothing leaves the app except the coach model and the dictionary --------------------------------

NETWORK_MODULES = {"requests", "urllib", "urllib3", "http", "socket", "httpx", "aiohttp", "websocket",
                   "websockets", "smtplib", "ftplib", "telnetlib", "xmlrpc"}
ALLOWED_TO_CALL_OUT = {"coach/agent/model.py", "coach/dictionary/client.py"}
ALLOWED_HOSTS = {"openrouter.ai", "opendict.korean.go.kr", "www.w3.org"}  # the last is an SVG namespace


def imported(path):
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names


def test_only_the_model_client_and_the_dictionary_client_import_a_network_library():
    callers = {str(p.relative_to(ROOT)) for p in SOURCES if imported(p) & NETWORK_MODULES}
    assert callers == ALLOWED_TO_CALL_OUT


def test_the_only_hosts_in_the_code_are_the_model_the_dictionary_and_an_svg_namespace():
    hosts = set()
    for path in SOURCES:
        hosts |= set(re.findall(r"https?://([A-Za-z0-9.-]+)", path.read_text(encoding="utf-8")))
    assert hosts == ALLOWED_HOSTS


def test_no_telemetry_or_error_reporting_library_is_installed_for_the_app():
    wanted = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    for name in ("sentry", "posthog", "segment", "mixpanel", "amplitude", "datadog", "rollbar", "bugsnag",
                 "newrelic", "opentelemetry", "honeycomb", "logrocket"):
        assert name not in wanted


def test_streamlit_usage_statistics_are_turned_off():
    settings = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert settings["browser"]["gatherUsageStats"] is False


def test_the_page_loads_no_font_or_script_from_another_site():
    page_files = [ROOT / ".streamlit" / "config.toml", ROOT / "coach" / "theme.py", ROOT / "coach" / "mascot.py"]
    for path in page_files:
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"""(src|href|url)\s*[=(]\s*["']?https?://""", text), path.name
        assert "@import" not in text
