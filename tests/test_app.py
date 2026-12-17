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
        call("report_judgements", results=[
            {"number": 1, "natural": True, "reason": "자연스러워요."}]),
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

    revised = DRAFT.replace("진짜 아무것도 하기 싫었다.", "내 친구는 발이 넓다.")
    at.text_area(key="revised_input").input(revised)
    at.button(key="judge").click().run()
    assert not at.exception
    assert "자연스러워요." in texts(at)
    record = services.store.load(record["id"])
    assert record["draft"] == DRAFT and record["revised"] == revised
    assert record["judgement"]["sentences"][0]["natural"] is True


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


def boxes(at):
    """The text inside each bordered box."""
    found = []

    def inside(node):
        values = [str(node.value)] if hasattr(node, "value") and not hasattr(node, "children") else []
        for child in getattr(node, "children", {}).values():
            values += inside(child)
        return values

    def walk(node):
        if getattr(node, "type", "") == "flex_container" and node.proto.flex_container.border:
            found.append("\n".join(inside(node)))
            return
        for child in getattr(node, "children", {}).values():
            walk(child)

    walk(at.main)
    return found


def two_phrase_services(tmp_path, *more):
    return fake_services(
        tmp_path,
        call("ask_question", question="무엇이 가장 힘들었나요?", reason="이유가 없다"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게",
             "replaces": "진짜 아무것도 하기 싫었다"}]),
        *more,
    )


def suggested(tmp_path, *more):
    services = two_phrase_services(tmp_path, *more)
    at = send(start(services))
    at.button(key="suggest").click().run()
    assert not at.exception
    return at, services


def test_each_phrase_has_its_own_box_with_its_hint_and_suggestions(tmp_path):
    at, _ = suggested(tmp_path)
    first, second = boxes(at)  # in the order of the text
    assert first.startswith("내 글: 너무 피곤했다")
    assert "‘너무’ 빼도" in first and "발이 넓다" not in first
    assert second.startswith("내 글: 진짜 아무것도 하기 싫었다")
    assert "‘진짜’ 빼도" in second and "발이 넓다" in second and "뜻:" in second


def test_the_rewrite_box_starts_with_my_whole_draft(tmp_path):
    at, _ = suggested(tmp_path)
    assert at.text_area(key="revised_input").value == DRAFT
    assert not at.selectbox  # one box for everything, nothing to pick first


def test_judging_it_unchanged_costs_no_model_call(tmp_path):
    at, services = suggested(tmp_path)
    calls = len(services.model.requests)
    at.button(key="judge").click().run()
    assert not at.exception
    assert "아직 고친 곳이 없어요" in texts(at)
    assert len(services.model.requests) == calls
    assert "revised" not in services.store.entries()[0]


def test_the_revision_is_shown_with_changes_highlighted_and_saved_apart(tmp_path):
    reply = call("report_judgements", results=[{"number": 1, "natural": True, "reason": "좋아요."}])
    at, services = suggested(tmp_path, reply)
    revised = DRAFT.replace("진짜 아무것도 하기 싫었다.", "손가락 하나 까딱하기 싫었다.")
    at.text_area(key="revised_input").input(revised)
    at.button(key="judge").click().run()
    assert not at.exception
    assert at.text_area(key="revised_input").value == revised  # my edit stays
    shown = [h.proto.body for h in at.get("html")][-1]
    assert ">손가락 하나 까딱하기 싫었다.</mark>" in shown
    assert "오늘 진짜 너무 피곤했다." in shown and shown.count("<mark") == 1
    assert "좋아요." in texts(at)
    record = services.store.entries()[0]
    assert record["draft"] == DRAFT and record["revised"] == revised


def test_asking_for_suggestions_again_does_not_erase_my_edit(tmp_path):
    at, _ = suggested(
        tmp_path, call("suggest_expressions", reason="없다", suggestions=[]))
    at.text_area(key="revised_input").input(DRAFT + " 푹 잤다.")
    at.button(key="suggest").click().run()
    assert at.text_area(key="revised_input").value == DRAFT + " 푹 잤다."


SLANG_DRAFT = "마지막 공연은 진짜 레전드였다. 집에 와서 바로 잤다."


def slang_page(tmp_path, answer="마지막 곡을 다 같이 불렀어요."):
    services = fake_services(
        tmp_path,
        call("ask_question", question="무엇이 가장 좋았나요?", reason="이유가 없다"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게", "replaces": "진짜 레전드였다"}]),
    )
    at = send(start(services), SLANG_DRAFT)
    at.text_area(key="answer_input").input(answer)
    at.button(key="suggest").click().run()
    assert not at.exception
    return at, services


def test_my_answer_is_shown_above_the_rewrite_box_and_not_inserted(tmp_path):
    at, _ = slang_page(tmp_path)
    assert "**내 대답**" in [m.value for m in at.markdown]
    assert "마지막 곡을 다 같이 불렀어요." in [t.value for t in at.text]
    assert at.text_area(key="revised_input").value == SLANG_DRAFT


def insert_toggle(at):
    (toggle,) = [t for t in at.toggle if t.label == "넣어 보기"]
    return toggle


def test_the_toggle_puts_the_headword_in_brackets_and_takes_it_out_again(tmp_path):
    at, services = slang_page(tmp_path)
    insert_toggle(at).set_value(True).run()
    assert not at.exception
    inserted = "마지막 공연은 [발이 넓다]. 집에 와서 바로 잤다."
    assert at.text_area(key="revised_input").value == inserted
    assert any(">[발이 넓다]</mark>" in h.proto.body for h in at.get("html"))
    insert_toggle(at).set_value(False).run()
    assert at.text_area(key="revised_input").value == SLANG_DRAFT
    assert not any("[발이 넓다]" in h.proto.body for h in at.get("html"))
    assert services.store.entries()[0]["draft"] == SLANG_DRAFT


def test_the_toggle_keeps_my_other_edits(tmp_path):
    at, _ = slang_page(tmp_path)
    at.text_area(key="revised_input").input(SLANG_DRAFT + " 꿈도 꿨다.").run()
    insert_toggle(at).set_value(True).run()
    insert_toggle(at).set_value(False).run()
    assert at.text_area(key="revised_input").value == SLANG_DRAFT + " 꿈도 꿨다."


def test_the_toggle_does_nothing_if_i_already_rewrote_the_phrase(tmp_path):
    at, _ = slang_page(tmp_path)
    mine = "마지막 공연은 잊지 못할 거다."
    at.text_area(key="revised_input").input(mine).run()
    insert_toggle(at).set_value(True).run()
    assert not at.exception
    assert at.text_area(key="revised_input").value == mine
    assert insert_toggle(at).value is False


def test_a_concrete_draft_goes_straight_to_suggestions_without_a_question(tmp_path):
    services = fake_services(
        tmp_path,
        call("start_suggestions", reason="글이 이미 구체적이다"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다",
             suggestions=[{"target_code": "603249", "level": "멋드러지게",
                           "replaces": "진짜 아무것도 하기 싫었다"}]),
    )
    at = send(start(services))
    assert not at.exception
    assert "발이 넓다" in texts(at) and "코치의 질문" not in texts(at)
    assert "질문은 건너뛰었어요" in texts(at)
    assert at.text_area(key="revised_input")  # the rewrite box is there
    assert any(e["step"] == "choose_action" and e["decision"] == "suggest" for e in services.log.entries)


def test_a_draft_with_nothing_to_change_gets_a_pass_message_and_no_suggestions(tmp_path):
    services = fake_services(tmp_path, call("pass_draft", reason="바꿀 표현이 없다"))
    at = send(start(services), "오늘 학교에서 발표를 했다. 자료는 어제 도서관에서 다듬었다.")
    assert not at.exception
    assert "고칠 곳이 없어 보여요" in texts(at)
    assert "코치의 질문" not in texts(at) and "써 볼 만한 표현" not in texts(at)
    assert len(services.model.requests) == 1


def test_chat_spelling_is_asked_first_and_the_model_waits_for_the_answer(tmp_path):
    services = fake_services(tmp_path, call("ask_question", question="무슨 일이 있었나요?", reason="근거"))
    draft = "오늘 미쳣다 시험이 너무 길었다."
    at = send(start(services), draft)
    assert "혹시 '미쳤다'를 쓰려던 거예요?" in texts(at)
    assert services.model.requests == []  # nothing is sent to the model until I answer
    at.button(key="spell_yes_3").click().run()
    assert at.session_state["draft"] == draft  # my text is never changed
    assert any(i["expression"] == "미쳤다" for i in at.session_state["findings"]["items"])
    at.button(key="send").click().run()
    assert len(services.model.requests) == 1 and "혹시 '미쳤다'" not in texts(at)


def test_saying_no_ignores_the_word_and_does_not_ask_again(tmp_path):
    services = fake_services(tmp_path, call("ask_question", question="무슨 일이 있었나요?", reason="근거"))
    at = send(start(services), "오늘 미쳣다 시험이 너무 길었다.")
    at.button(key="spell_no_3").click().run()
    assert not any(i["expression"] == "미쳤다" for i in at.session_state["findings"]["items"])
    at.button(key="send").click().run()
    assert "혹시 '미쳤다'" not in texts(at) and len(services.model.requests) == 1


def test_long_sentences_and_asides_get_code_only_hints_without_any_model_call():
    long_sentence = " ".join(["친구가"] * 26) + "."
    at = send(start(), f"시험을 망쳤다 (핑계인가) 그래도 괜찮다. {long_sentence}")
    assert not at.exception
    assert "이 문장은 26어절이에요. 나눠 보면 어때요?" in texts(at)
    assert "괄호 속 혼잣말을 문장으로 풀거나 빼 보면 어때요?" in texts(at)


# ---- 빼 보기 and the before -> after counts (user-testing feedback, item 5) ----

def toggle_keys(at):
    return {t.key for t in at.toggle}


def test_only_plain_intensifiers_get_a_leave_out_toggle():
    at = send(start(), "오늘 진짜 레전드였다. 근데 비가 올 것 같다. 너무 좋았다.")
    keys = toggle_keys(at)
    assert {"drop_진짜", "drop_너무"} <= keys
    assert not {k for k in keys if "레전드" in k or "근데" in k or "것 같다" in k}


def test_leaving_it_out_changes_only_the_rewrite_box_and_putting_it_back_restores_my_words(tmp_path):
    services = fake_services(tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="근거"))
    at = send(start(services))
    at.toggle(key="drop_진짜").set_value(True).run()
    box = at.text_area(key="revised_input").value
    assert "진짜" not in box.replace("\u200b", "") and "너무" in box
    assert at.session_state["draft"] == DRAFT  # the draft itself is never changed
    at.toggle(key="drop_진짜").set_value(False).run()
    assert at.text_area(key="revised_input").value == DRAFT


def test_after_judging_each_count_is_shown_before_and_after_and_saved(tmp_path):
    services = fake_services(
        tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="근거"),
        call("report_judgements", results=[{"number": 1, "natural": True, "reason": "자연스러워요."},
                                           {"number": 2, "natural": True, "reason": "자연스러워요."}]))
    at = send(start(services))
    at.toggle(key="drop_진짜").set_value(True).run()
    at.button(key="judge").click().run()
    assert not at.exception
    assert "진짜 2번 → 0번" in texts(at)
    (record,) = services.store.entries()
    assert {"expression": "진짜", "before": 2, "after": 0} in record["counts"]
    assert "\u200b" not in record["revised"] and record["revised"] != DRAFT


def test_the_page_uses_the_mascot_instead_of_a_plain_spinner():
    source = Path(APP).read_text(encoding="utf-8")
    assert "st.spinner" not in source and "waiting()" in source
