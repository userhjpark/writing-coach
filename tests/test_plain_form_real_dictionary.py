"""12/19 (found by running the real flow): "녹초를 부르다" was still suggested and inserted as [녹초를 불렀다].

The earlier fix (tests/test_plain_forms.py) assumed the dictionary has an entry "녹초가 되다". It does not: a search for
that idiom returns nothing, and "녹초(를) 부르다" ("(속되게) 녹초가 되다.") is the only idiom with 녹초. What the
dictionary does have is the noun 녹초 ("맥이 풀어져 몸을 제대로 가누지 못하는 상태.", example "{녹초가} 되어 잠이 들다.").

So when the pointer ("녹초가 되다") has no entry but is "<noun>가 되다" and the noun has one, the noun's entry is suggested
(its own meaning and example, nothing written by the coach) and goes into the box as [녹초가 되었다]."""
from fakes import FakeModel, Response, call
from test_app import send, start

from coach.agent.log import DecisionLog
from coach.dictionary.client import DictionaryClient
from coach.services import Services
from coach.tools.save_record import RecordStore

ENTRIES = {  # what the real dictionary returns (copied from the cached responses)
    ("idiom", "녹초를 부르다"): ("601957", "녹초(를) 부르다", "(속되게) 녹초가 되다.",
                              ["어쩐지 너무 심하게 운동을 한다 싶더니 결국 {녹초를 부르는} 지경이 되고 말았군."], "구"),
    ("word", "녹초"): ("9537", "녹초", "맥이 풀어져 몸을 제대로 가누지 못하는 상태.", ["{녹초가} 되어 잠이 들다."], "명사"),
}


class RealLikeDictionary:
    def __init__(self):
        self.calls = []

    def __call__(self, url, params, timeout):
        self.calls.append((url.rsplit("/", 1)[-1], params.get("q"), params.get("target")))
        if url.endswith("/search"):
            for (_, query), (code, raw, definition, _, _) in ENTRIES.items():
                if params["q"] == query:
                    return Response({"channel": {"total": 1, "item": [
                        {"word": raw, "sense": [{"target_code": code, "definition": definition}]}]}})
            return Response({"channel": {"total": 0}})
        entry = next(e for e in ENTRIES.values() if e[0] == params["q"])
        return Response({"channel": {"total": "1", "item": {"target_code": int(entry[0]), "wordInfo": {"word": entry[1]},
                         "senseInfo": {"definition": entry[2], "pos": entry[4],
                                       "example_info": [{"example": e} for e in entry[3]]}}}})


def search(query, kind="idiom"):
    return DictionaryClient("KEY", get=RealLikeDictionary()).search(query, kind)


def test_the_noun_entry_is_suggested_instead_of_the_slangy_idiom():
    results = search("녹초를 부르다")
    assert [r["headword"] for r in results] == ["녹초"]
    plain = results[0]
    assert plain["target_code"] == "9537" and plain["definition"] == ENTRIES[("word", "녹초")][2]
    assert plain["examples"] == ["{녹초가} 되어 잠이 들다."]  # the dictionary's own words, unchanged
    assert plain["plainer_than"] == "녹초를 부르다"


def test_it_goes_into_the_box_as_the_plain_form_with_my_tense():
    plain = search("녹초를 부르다")[0]
    assert plain["insert_as"] == "녹초가 되다"
    from coach.insertion import insert_headword
    assert insert_headword("진짜 피곤했다.", "진짜 피곤했다", plain["insert_as"], {"진짜"}, 0).text == "[녹초가 되었다]."


def test_when_neither_form_exists_the_entry_is_kept_as_it_is():
    entries = dict(ENTRIES)
    del entries[("word", "녹초")]
    import test_plain_form_real_dictionary as me
    me.ENTRIES, saved = entries, me.ENTRIES
    try:
        results = search("녹초를 부르다")
    finally:
        me.ENTRIES = saved
    assert [r["headword"] for r in results] == ["녹초를 부르다"] and "insert_as" not in results[0]


def test_a_noun_pointer_is_only_used_for_the_x_가_되다_pattern():
    # "(속되게) 화가 나다." points to something that is not "<noun>가 되다": nothing is replaced
    assert DictionaryClient.insert_form("화가 나다") is None
    assert DictionaryClient.insert_form("녹초가 되다") == ("녹초", "녹초가 되다")
    assert DictionaryClient.insert_form("거지가 되다") == ("거지", "거지가 되다")
    assert DictionaryClient.insert_form("어른이 되다") == ("어른", "어른이 되다")
    assert DictionaryClient.insert_form("녹초를 되다") is None


# --- the page: the real flow --------------------------------------------------------------------------------------

def test_the_page_shows_the_noun_entry_and_inserts_the_plain_form(tmp_path):
    services = Services(model=FakeModel(
        call("ask_question", question="그때 어떤 마음이었나요?", about="진짜 너무 피곤했다", reason="근거"),
        call("search_dictionary", query="녹초를 부르다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "9537", "level": "어른스럽게", "replaces": "진짜 너무 피곤했다"}])),
        dictionary=DictionaryClient("k", cache_dir=None, get=RealLikeDictionary()),
        store=RecordStore(tmp_path, enabled=True), log=DecisionLog())
    at = send(start(services), "진짜 너무 피곤했다. 그래서 일찍 잤다.")
    at.button(key="suggest").click().run()
    assert not at.exception
    markdown = " ".join(m.value for m in at.markdown)
    assert "**녹초를 부르다**" not in markdown and "**녹초**" in markdown
    (toggle,) = [t for t in at.toggle if t.label == "넣어 보기"]
    toggle.set_value(True).run()
    assert at.text_area(key="revised_input").value == "[녹초가 되었다]. 그래서 일찍 잤다."


def test_the_plain_form_can_be_offered_at_everyday_and_grown_up_but_not_as_a_literary_idiom():
    from coach.agent.levels import usable_levels
    plain = search("녹초를 부르다")[0]
    assert usable_levels(plain) == ["일상", "어른스럽게"]
    bare_noun = {**plain}
    del bare_noun["insert_as"]
    assert usable_levels(bare_noun) == ["일상"]  # a plain noun alone is still everyday only
