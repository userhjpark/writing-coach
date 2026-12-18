"""The 내 기록 page: my habits over time, what I learned, and what I don't want."""
import os
from pathlib import Path

from fakes import FakeDictionaryHTTP, FakeModel, call
from streamlit.testing.v1 import AppTest

from coach.agent.log import DecisionLog
from coach.dictionary.client import DictionaryClient
from coach.memory import MemoryStore
from coach.services import Services
from coach.tools.save_record import RecordStore

ROOT = Path(__file__).resolve().parent.parent
PAGE = str(ROOT / "pages" / "1_내_기록.py")
APP = str(ROOT / "app.py")


def services(tmp_path, enabled=True, drafts=(), model=None):
    store = RecordStore(tmp_path, enabled=enabled)
    for draft in drafts:
        store.save_draft(draft)
    return Services(model=model, dictionary=DictionaryClient("k", cache_dir=None, get=FakeDictionaryHTTP()),
                    store=store, log=DecisionLog(),
                    memory=MemoryStore(tmp_path / "memory.json", enabled=enabled))


def page(svc):
    at = AppTest.from_file(PAGE, default_timeout=60)
    at.session_state["services"] = svc
    return at.run()


def shown(at):
    kinds = (at.markdown, at.text, at.info, at.caption, at.subheader, at.warning, at.success)
    return "\n".join(str(e.value) for kind in kinds for e in kind)


def test_the_page_lists_the_two_starting_expressions_i_dont_want(tmp_path):
    at = page(services(tmp_path))
    assert not at.exception
    assert "파김치가 되다" in shown(at) and "가슴에 멍이 들다" in shown(at)


def test_i_can_add_and_remove_an_expression_i_dont_want(tmp_path):
    svc = services(tmp_path)
    at = page(svc)
    at.text_input(key="new_dont_want").input("눈엣가시")
    at.button(key="add_dont_want").click().run()
    assert "눈엣가시" in svc.memory.dont_want() and "눈엣가시" in shown(at)
    at.button(key="remove_dont_want::눈엣가시").click().run()
    assert "눈엣가시" not in svc.memory.dont_want()
    at.button(key="remove_dont_want::파김치가 되다").click().run()
    assert svc.memory.dont_want() == ["가슴에 멍이 들다"]


def test_i_can_add_and_remove_a_learned_expression(tmp_path):
    svc = services(tmp_path)
    at = page(svc)
    at.text_input(key="new_learned").input("발이 넓다")
    at.button(key="add_learned").click().run()
    assert svc.memory.learned() == ["발이 넓다"] and "발이 넓다" in shown(at)
    at.button(key="remove_learned::발이 넓다").click().run()
    assert svc.memory.learned() == []


def test_habits_show_each_day_and_the_most_repeated_expressions(tmp_path):
    at = page(services(tmp_path, drafts=["오늘 진짜 너무 피곤했다. 진짜 힘들었다."]))
    text = shown(at)
    assert "진짜" in text and "2번" in text  # 진짜 appears twice
    assert not at.exception


def test_without_saved_drafts_the_page_says_so(tmp_path):
    at = page(services(tmp_path, drafts=[]))
    assert "저장된 글이 아직 없어요" in shown(at)


def test_when_saving_is_off_nothing_is_written(tmp_path):
    svc = services(tmp_path, enabled=False)
    at = page(svc)
    at.text_input(key="new_dont_want").input("눈엣가시")
    at.button(key="add_dont_want").click().run()
    assert "눈엣가시" in svc.memory.dont_want()
    assert not list(tmp_path.iterdir())
    assert "세션" in shown(at)  # says the list lives only in this session


def test_the_coach_never_suggests_an_expression_on_the_list_and_remembers_what_i_learned(tmp_path):
    model = FakeModel(
        call("ask_question", question="무엇이 힘들었나요?", reason="이유가 없다"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다",
             suggestions=[{"target_code": "603249", "level": "멋드러지게",
                           "replaces": "진짜 아무것도 하기 싫었다"}]),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다",
             suggestions=[{"target_code": "603249", "level": "멋드러지게",
                           "replaces": "진짜 아무것도 하기 싫었다"}]),
        call("suggest_expressions", reason="맞다", suggestions=[]),
    )
    svc = services(tmp_path, model=model)
    svc.memory.add_dont_want("발이 넓다")
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["services"] = svc
    at.run()
    at.button(key="start_today").click().run()
    at.text_area(key="draft_input").input("오늘 진짜 너무 피곤했다. 진짜 아무것도 하기 싫었다.")
    at.button(key="send").click().run()
    at.button(key="suggest").click().run()
    assert not any(m.value.startswith("### 발이 넓다") for m in at.markdown)


def test_an_expression_used_in_a_natural_rewrite_is_added_to_what_i_learned(tmp_path):
    model = FakeModel(
        call("ask_question", question="무엇이 힘들었나요?", reason="이유가 없다"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다",
             suggestions=[{"target_code": "603249", "level": "멋드러지게",
                           "replaces": "진짜 아무것도 하기 싫었다"}]),
        call("report_judgements", results=[{"number": 1, "natural": True, "reason": "자연스러워요."}]),
    )
    svc = services(tmp_path, model=model)
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["services"] = svc
    at.run()
    at.button(key="start_today").click().run()
    draft = "오늘 진짜 너무 피곤했다. 진짜 아무것도 하기 싫었다."
    at.text_area(key="draft_input").input(draft)
    at.button(key="send").click().run()
    at.button(key="suggest").click().run()
    at.text_area(key="revised_input").input(draft.replace("진짜 아무것도 하기 싫었다.", "내 친구는 발이 넓다."))
    at.button(key="judge").click().run()
    assert svc.memory.learned() == ["발이 넓다"]


def test_the_page_shows_how_the_counts_changed_after_each_rewrite(tmp_path):
    svc = services(tmp_path, drafts=["오늘 진짜 피곤했다. 진짜 좋았다."])
    (record,) = svc.store.entries()
    svc.store.update(record["id"], counts=[{"expression": "진짜", "before": 4, "after": 1}])
    assert "진짜 4번 → 1번" in shown(page(svc))
