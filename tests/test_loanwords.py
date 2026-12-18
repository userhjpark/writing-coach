"""User-testing fix 3: a separate 외래어 category (디깅, 딥하게), apart from slang and from R2/R4."""
import hashlib
import json
from pathlib import Path

from fakes import FakeModel, Response, call
from test_app import fake_services, send, start
from streamlit.testing.v1 import AppTest

from coach import loanwords
from coach.agent.levels import target_phrases
from coach.agent.log import DecisionLog
from coach.agent.loop import suggestion_stage
from coach.dictionary.client import DictionaryClient
from coach.memory import MemoryStore
from coach.metrics.overused import find_overused

ROOT = Path(__file__).resolve().parent.parent
DRAFT = "요즘 음악 디깅을 했다. 딥하게 파고들었다. 디깅이 즐겁다."


def test_the_word_list_is_its_own_file_and_slang_json_is_untouched():
    data = json.loads((ROOT / "data" / "loanwords.json").read_text(encoding="utf-8"))
    words = {entry["word"] for entry in data["words"]}
    assert {"디깅", "딥하게"} <= words
    assert all(entry["means"] for entry in data["words"])  # a search hint for each, never shown
    slang = (ROOT / "data" / "slang.json").read_text(encoding="utf-8")
    assert "디깅" not in slang and "딥하" not in slang


def test_r2_and_r4_do_not_see_loanwords():
    assert all(i["expression"] not in {"디깅", "딥하게"} for i in find_overused(DRAFT)["items"])


def test_loanwords_are_found_with_positions_a_count_and_the_loanword_type():
    items = loanwords.find_loanwords(DRAFT)
    by = {i["expression"]: i for i in items}
    assert by["디깅"]["type"] == "loanword" and by["디깅"]["count"] == 2
    assert [DRAFT[s:e] for s, e in by["디깅"]["positions"]] == ["디깅", "디깅"]
    assert [DRAFT[s:e] for s, e in by["딥하게"]["positions"]] == ["딥하"]  # the stem, so 딥한 and 딥하다 count


def test_a_loanword_inside_another_word_is_not_found():
    assert loanwords.find_loanwords("큐디깅 이야기") == []


def test_my_own_words_are_found_too():
    items = loanwords.find_loanwords("오늘 뽀대가 났다", extra=["뽀대"])
    assert [i["expression"] for i in items] == ["뽀대"] and items[0]["means"] == ""


def test_findings_are_merged_without_changing_the_originals():
    base = find_overused("진짜 좋았다. 진짜 신났다.")
    merged = loanwords.add_loanwords(base, "진짜 좋았다. 디깅 했다. 진짜 신났다.", [])
    assert [i["expression"] for i in merged["items"]] == ["진짜", "디깅"] or "디깅" in [i["expression"] for i in merged["items"]]
    assert base["items"] == find_overused("진짜 좋았다. 진짜 신났다.")["items"]  # the input is not changed


def test_the_phrase_for_a_loanword_runs_to_the_word_it_belongs_to():
    findings = loanwords.add_loanwords(find_overused("요즘 디깅을 했다."), "요즘 디깅을 했다.", [])
    assert [(t["word"], t["phrase"], t["kind"]) for t in target_phrases("요즘 디깅을 했다.", findings)] == [
        ("디깅", "디깅을 했다", "loanword")]


DICT = {"파고들다": "1", "깊다": "2"}


def get(url, params, timeout):
    q = params["q"]
    if url.endswith("/search"):
        items = [{"word": q, "sense": [{"target_code": DICT[q]}]}] if q in DICT else []
        return Response({"channel": {"item": items}})
    return Response({"channel": {"item": {"senseInfo": {
        "definition": "깊이 연구하다.", "example_info": [{"example": "지어낸 예문이다."}]}}}})


def run(*replies, findings=None, draft="요즘 음악 디깅을 했다."):
    model = FakeModel(*replies)
    findings = findings or loanwords.add_loanwords(find_overused(draft), draft, [])
    return suggestion_stage(model, DictionaryClient("k", get=get), draft, findings, "", DecisionLog(),
                            blocked=set()), model


def pick(code="1", level="어른스럽게"):
    return call("suggest_expressions", reason="맞다", suggestions=[
        {"target_code": code, "level": level, "replaces": "디깅을 했다"}])


def search(word):
    return call("search_dictionary", query=word, kind="word", reason="확인")


def test_a_korean_word_can_replace_a_loanword_phrase():
    result, model = run(search("파고들다"), pick())
    assert [(s["headword"], s["replaces"]) for s in result["suggestions"]] == [("파고들다", "디깅을 했다")]
    asked = "\n".join(str(m["content"]) for m in model.requests[0]["messages"])
    assert "외래어" in asked and "깊이 파고들다" in asked  # the hint from data/loanwords.json


def test_a_refined_word_is_searched_first_when_the_list_has_one(monkeypatch):
    entries = [{"word": "디깅", "match": "디깅", "means": "깊이 파고들다", "refined": ["파고들기"]}]
    monkeypatch.setattr(loanwords, "loanword_entries", lambda: entries)
    findings = loanwords.add_loanwords(find_overused("요즘 디깅을 했다."), "요즘 디깅을 했다.", [])
    _, model = run(search("파고들다"), pick(), findings=findings, draft="요즘 디깅을 했다.")
    asked = "\n".join(str(m["content"]) for m in model.requests[0]["messages"])
    assert "다듬은 말" in asked and "파고들기" in asked


def test_the_meaning_and_example_still_come_only_from_the_dictionary():
    result, _ = run(search("파고들다"), pick())
    assert result["suggestions"][0]["definition"] == "깊이 연구하다."
    assert result["suggestions"][0]["examples"]


def test_the_page_lists_a_loanword_as_its_own_kind_with_its_own_colour(tmp_path):
    services = fake_services(tmp_path, call("ask_question", question="무엇이 좋았나요?", reason="근거"))
    at = send(start(services), DRAFT)
    assert not at.exception
    lines = [m.value for m in at.markdown if "외래어" in m.value]
    assert any("디깅" in line and "이 글 2번" in line for line in lines)
    shown = [h.proto.body for h in at.get("html")][0]
    assert "underline dotted" in shown and ">디깅</mark>" in shown  # a red dotted underline, its own kind


def test_my_own_list_is_added_on_my_record_page_and_used_on_the_write_page(tmp_path):
    services = fake_services(tmp_path)
    memory = services.memory
    assert memory.add_loanword("뽀대") and memory.loanwords() == ["뽀대"]
    memory.remove_loanword("뽀대")
    assert memory.loanwords() == []
    page = AppTest.from_file(str(ROOT / "pages" / "1_내_기록.py"), default_timeout=60)
    page.session_state["services"] = services
    page.run()
    page.text_input(key="new_loanwords").input("뽀대")
    page.button(key="add_loanwords").click().run()
    assert services.memory.loanwords() == ["뽀대"] and not page.exception
    services.model = FakeModel(call("ask_question", question="무엇이 좋았나요?", reason="근거"))
    at = send(start(services), "오늘 뽀대가 났다.")
    assert any("뽀대" in m.value and "외래어" in m.value for m in at.markdown)


def test_the_loanword_list_is_saved_with_my_other_lists(tmp_path):
    store = MemoryStore(tmp_path / "memory.json", enabled=True)
    store.add_loanword("뽀대")
    assert MemoryStore(tmp_path / "memory.json", enabled=True).loanwords() == ["뽀대"]
