"""우리말샘 extras (C4): the view's 비슷한말 become extra candidates (dictionary calls, no model
call), and a search can match the 뜻풀이 (advanced=y, target=9)."""
import json
from pathlib import Path

from fakes import FakeModel, Response, call, fixture

from coach.agent.log import DecisionLog
from coach.agent.loop import suggestion_stage
from coach.agent.prompts import suggestion
from coach.dictionary.client import DictionaryClient, DictionaryError
from coach.dictionary.parse import parse_view
from coach.metrics.overused import find_overused
from coach.tools.search_dictionary import SCHEMA, search_dictionary

SIMILAR_VIEW = {"channel": {"total": "1", "item": {
    "target_code": 217063, "wordInfo": {"word": "안중-정", "word_type": "한자어"},
    "senseInfo": {"definition": "눈엣가시와 같은 사람.", "pos": "명사",
                  "example_info": [{"example": "그는 우리 집안의 안중정이다."}]}}}}


class Dictionary:
    """Search finds 눈엣가시 (311). Views: 311 has relation_info; 217063 is its 비슷한말."""

    def __init__(self, similar_fails=False):
        self.calls, self.similar_fails = [], similar_fails

    def __call__(self, url, params, timeout):
        self.calls.append((url.rsplit("/", 1)[-1], dict(params)))
        if url.endswith("/search"):
            return Response(fixture("search_nuneotgasi.json"))
        if params["q"] == "217063":
            return Response({"error": {"error_code": "010"}}) if self.similar_fails else Response(SIMILAR_VIEW)
        path = Path(__file__).parent / "fixtures" / f"view_{params['q']}.json"
        return Response(fixture(path.name) if path.exists() else {"channel": {"total": "0"}})


def client(tmp_path, get=None):
    return DictionaryClient("k", cache_dir=tmp_path, get=get or Dictionary())


def test_parse_view_reads_the_similar_words_and_the_raw_headword():
    view = parse_view(fixture("view_311.json"))
    assert view["similar"] == [{"target_code": "217063", "word": "안중정"}]  # 상위어 and 방언 are not used
    assert view["word_raw"] == "눈엣-가시"


def test_a_view_without_relations_has_no_similar_words():
    assert parse_view(fixture("view_603249.json"))["similar"] == []


def test_the_similar_word_is_added_as_a_candidate_with_its_own_meaning(tmp_path):
    results = client(tmp_path).search("눈엣가시", "word")
    main = next(r for r in results if r["target_code"] == "311")
    extra = next(r for r in results if r["target_code"] == "217063")
    assert extra["definition"] == "눈엣가시와 같은 사람."
    assert extra["examples"] == ["그는 우리 집안의 안중정이다."]
    assert extra["headword"] == "안중정" and extra["via"] == main["headword"]
    assert "via" not in main


def test_the_similar_word_costs_dictionary_calls_only(tmp_path):
    get = Dictionary()
    client(tmp_path, get).search("눈엣가시", "word")
    assert ("view", {"key": "k", "req_type": "json", "method": "target_code", "q": "217063"}) in get.calls


def test_if_the_similar_word_cannot_be_read_the_main_result_stays(tmp_path):
    results = client(tmp_path, Dictionary(similar_fails=True)).search("눈엣가시", "word")
    assert {r["target_code"] for r in results} == {"311"}


def test_at_most_two_similar_words_are_added(tmp_path):
    many = fixture("view_311.json")
    info = many["channel"]["item"]["senseInfo"]
    info["relation_info"] = [{"link": f"https://x/view?sense_no={n}", "type": "비슷한말", "word": f"말{n}"}
                             for n in (1, 2, 3, 4)]

    def get(url, params, timeout):
        if url.endswith("/view") and params["q"] == "311":
            return Response(many)
        if url.endswith("/view") and params["q"] in {"1", "2", "3", "4"}:
            return Response(SIMILAR_VIEW)
        return Response(fixture("search_nuneotgasi.json"))

    results = client(tmp_path, get).search("눈엣가시", "word")
    assert len([r for r in results if r["target_code"] != "311"]) <= 2 and len(results) >= 2


def test_a_meaning_search_uses_target_9_and_its_own_cache_file(tmp_path):
    get = Dictionary()
    c = client(tmp_path, get)
    c.search("미워하는 사람", "word", by="meaning")
    params = next(p for name, p in get.calls if name == "search")
    assert params["advanced"] == "y" and params["target"] == 9 and params["method"] == "include"
    assert params["q"] == "미워하는 사람"  # not changed into ...하다
    c.search("미워하는 사람", "word")
    names = [p.name for p in tmp_path.glob("search_*.json")]
    assert any("_t9_" in n for n in names) and any("_t9_" not in n for n in names)  # not one shared file


def test_the_tool_passes_by_and_refuses_unknown_values(tmp_path):
    assert search_dictionary(client(tmp_path), "미워하는 사람", "word", "meaning")["error"] is None
    assert search_dictionary(client(tmp_path), "눈엣가시", "word", "magic")["error"]
    assert SCHEMA["function"]["parameters"]["properties"]["by"]["enum"] == ["headword", "meaning"]
    assert "by" not in SCHEMA["function"]["parameters"]["required"]


def test_the_model_sees_which_candidate_came_from_a_similar_word(tmp_path):
    draft = "그 사람은 진짜 눈엣가시 같았다. 진짜 싫었다."
    model = FakeModel(
        call("search_dictionary", query="눈엣가시", kind="word", reason="뜻을 찾는다"),
        call("suggest_expressions", reason="맞다", suggestions=[]))
    suggestion_stage(model, DictionaryClient("k", get=Dictionary()), draft, find_overused(draft), "",
                     DecisionLog())
    tool_message = next(m for m in model.requests[1]["messages"] if m["role"] == "tool")
    results = json.loads(tool_message["content"])["results"]
    assert any(r.get("via") for r in results)


def test_the_instructions_tell_the_model_about_meaning_search_and_similar_words():
    text = suggestion()
    assert "by" in text and "meaning" in text and "비슷한말" in text


def test_a_similar_word_passes_the_r1_check_from_the_saved_responses(tmp_path):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import check_r1
    results = client(tmp_path).search("눈엣가시", "word")
    extra = next(r for r in results if r["target_code"] == "217063")
    entry = {"suggestions": [{k: extra[k] for k in ("target_code", "headword", "headword_raw",
                                                      "definition", "examples")}]}
    assert check_r1.check_r1([entry], tmp_path, needed=1)["matched"] == 1
