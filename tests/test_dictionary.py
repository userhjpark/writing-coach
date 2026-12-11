"""우리말샘 search: meanings and examples come from the dictionary only. Saved fixtures."""
import pytest
import requests
from fakes import FakeDictionaryHTTP, Response, fixture

from coach.dictionary.client import DictionaryClient
from coach.dictionary.headword import display_headword, variants
from coach.dictionary.parse import display_example, parse_view
from coach.tools.search_dictionary import search_dictionary

KEY = "SECRET-DICT-KEY"


def client(tmp_path, get=None):
    return DictionaryClient(KEY, cache_dir=tmp_path, get=get or FakeDictionaryHTTP())


def test_word_meaning_and_examples_match_the_source(tmp_path):
    result = search_dictionary(client(tmp_path), "눈엣가시", "word")
    entry = next(r for r in result["results"] if r["target_code"] == "311")
    source = fixture("view_311.json")["channel"]["item"]["senseInfo"]
    assert entry["definition"] == source["definition"]
    assert entry["examples"] == [e["example"] for e in source["example_info"]]
    assert entry["headword"] == "눈엣가시"
    assert result["error"] is None


def test_idiom_headword_comes_from_the_search_response(tmp_path):
    http = FakeDictionaryHTTP()
    result = search_dictionary(client(tmp_path, http), "발이 넓다", "idiom")
    entry = result["results"][0]
    assert entry["headword_raw"] == "발(이) 넓다[너르다]"
    assert entry["headword"] == "발이 넓다"
    assert len(entry["examples"]) == 1
    params = http.calls[0][1]
    assert (params["advanced"], params["type1"], params["method"]) == ("y", "idiom", "include")


def test_proverb_without_examples_says_so(tmp_path):
    result = search_dictionary(client(tmp_path), "장날", "proverb")
    entry = next(r for r in result["results"] if r["target_code"] == "600498")
    assert entry["examples"] == []
    assert entry["example_note"] == "예문 없음"
    assert "&lt;" not in entry["definition"]


def test_sourced_examples_are_skipped():
    body = {"channel": {"item": {"target_code": 1, "senseInfo": {
        "definition": "뜻",
        "example_info": [
            {"example": "출처가 있는 지어낸 예문", "source": "어떤 신문"},
            {"example": "출처가 없는 지어낸 예문"},
        ],
    }}}}
    assert parse_view(body)["examples"] == ["출처가 없는 지어낸 예문"]


def test_braces_are_removed_only_for_display():
    assert display_example("{눈엣가시} 같은 존재.") == "눈엣가시 같은 존재."


@pytest.mark.parametrize("raw, shown, forms", [
    ("발(이) 넓다[너르다]", "발이 넓다", {"발이 넓다", "발 넓다", "발이 너르다", "발 너르다"}),
    ("가는[가던] 날이 장날", "가는 날이 장날", {"가는 날이 장날", "가던 날이 장날"}),
    ("눈엣-가시", "눈엣가시", {"눈엣가시"}),
])
def test_headword_forms(raw, shown, forms):
    assert display_headword(raw) == shown
    assert set(variants(raw)) == forms


def test_raw_responses_are_saved_for_r1(tmp_path):
    c = client(tmp_path)
    search_dictionary(c, "눈엣가시", "word")
    assert (tmp_path / "view_311.json").exists()
    assert list(tmp_path.glob("search_*.json"))
    assert KEY not in "".join(p.read_text(encoding="utf-8") for p in tmp_path.iterdir())


def test_no_cache_dir_writes_nothing():
    c = DictionaryClient(KEY, cache_dir=None, get=FakeDictionaryHTTP())
    assert search_dictionary(c, "눈엣가시", "word")["results"]


def test_no_match_is_an_empty_result(tmp_path):
    result = search_dictionary(client(tmp_path), "없는말", "word")
    assert result["results"] == [] and result["error"] is None


def raising(exception):
    def get(url, params, timeout):
        raise exception(f"failed for {url}?key={params['key']}")

    return get


@pytest.mark.parametrize("get", [
    raising(requests.Timeout),
    raising(requests.ConnectionError),
    lambda url, params, timeout: Response("oops", status_code=500),
    lambda url, params, timeout: Response("<error>not json</error>"),
    lambda url, params, timeout: Response(
        {"error": {"error_code": "020", "message": "Unregistered key"}}
    ),
])
def test_api_errors_are_results_and_never_leak_the_key(tmp_path, get):
    result = search_dictionary(client(tmp_path, get), "눈엣가시", "word")
    assert result["results"] == []
    assert result["error"]
    assert KEY not in result["error"]


@pytest.mark.parametrize("query, kind", [("", "word"), ("눈", "sentence")])
def test_bad_arguments_are_results_too(tmp_path, query, kind):
    assert search_dictionary(client(tmp_path), query, kind)["error"]


def made_up_dictionary(headwords):
    """headwords: {query: [headword, ...]}. Every sense gets the same made-up meaning."""
    codes = {}

    def get(url, params, timeout):
        if url.endswith("/search"):
            items = [{"word": w, "sense": [{"target_code": str(codes.setdefault(w, len(codes) + 1))}]}
                     for w in headwords.get(params["q"], [])]
            return Response({"channel": {"item": items}})
        return Response({"channel": {"item": {"senseInfo": {"definition": "지어낸 뜻"}}}})

    return DictionaryClient("k", get=get)


def headwords(result):
    return [r["headword"] for r in result["results"]]


def test_a_noun_search_also_finds_the_adjective_or_verb():
    c = made_up_dictionary({"기진맥진": ["기진-맥진"], "기진맥진하다": ["기진맥진-하다"]})
    assert headwords(search_dictionary(c, "기진맥진", "word")) == ["기진맥진하다", "기진맥진"]


def test_a_full_idiom_with_no_match_is_searched_by_its_core_word():
    others = [f"마음에 없는 말 {i}" for i in range(10)]
    c = made_up_dictionary({"마음": [*others, "마음(이) 놓이다"]})
    assert headwords(search_dictionary(c, "마음이 놓이다", "idiom"))[0] == "마음이 놓이다"
