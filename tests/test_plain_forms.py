"""12/19 (user testing): suggest the plain, common form of an expression, and keep the copula and tense of a noun.

1. A dictionary entry marked (속되게), or one whose definition only points to a plainer form, is replaced by that
   plainer form when the dictionary has it: "녹초를 부르다" is defined "(속되게) 녹초가 되다.", so "녹초가 되다" is
   suggested, with its own meaning and examples (dictionary data only). It is inserted in the writer's tense: [녹초가 되었다].
2. A noun suggestion keeps the copula and tense: "떡볶이가 완전 레전드였다" + 압권 -> "떡볶이가 [압권이었다]"."""
import pytest
from fakes import Response

from coach.dictionary.client import DictionaryClient
from coach.insertion import insert_headword

# --- a tiny fake dictionary: word -> (code, raw headword, definition, examples) ---------------------

ENTRIES = {
    "녹초를 부르다": ("7001", "녹초를 부르다", "(속되게) 녹초가 되다.", ["밤새 일했더니 {녹초를 불러서} 쓰러졌다."]),
    "녹초가 되다": ("7002", "녹초(가) 되다", "몹시 지쳐서 아무것도 할 수 없게 되다.", ["하루 종일 걸었더니 {녹초가 되었다}."]),
    "힘이 빠지다": ("7003", "힘이 빠지다", "기운이 빠지다.", ["오래 걸었더니 {힘이 빠졌다}."]),
    "기운이 빠지다": ("7004", "기운이 빠지다", "몸에 있던 기운이 없어지다.", ["달리기를 하고 나니 {기운이 빠졌다}."]),
    "골이 나다": ("7005", "골이 나다", "(속되게) 화가 나다.", ["그는 {골이 나서} 문을 닫았다."]),
    "뻗다": ("7006", "뻗다", "(속되게) 몹시 지쳐 쓰러지다.", ["마라톤을 하고 {뻗었다}."]),
    "뻗어 눕다": ("7007", "뻗어 눕다", "(속되게) 몹시 지치고 힘이 하나도 없어 드러눕다.", ["그는 {뻗어 누웠다}."]),
}


class FakeDict:
    def __init__(self, hidden=()):
        self.calls, self.hidden = [], set(hidden)

    def __call__(self, url, params, timeout):
        self.calls.append((url.rsplit("/", 1)[-1], params["q"]))
        if url.endswith("/search"):
            entry = ENTRIES.get(params["q"])
            if not entry or params["q"] in self.hidden:
                return Response({"channel": {"total": 0}})
            code, raw, definition, _ = entry
            return Response({"channel": {"total": 1, "item": [
                {"word": raw, "sense": [{"target_code": code, "definition": definition}]}]}})
        entry = next(e for e in ENTRIES.values() if e[0] == params["q"])
        return Response({"channel": {"total": "1", "item": {"target_code": int(entry[0]), "wordInfo": {"word": entry[1]},
                         "senseInfo": {"definition": entry[2],
                                       "example_info": [{"example": e} for e in entry[3]]}}}})


def search(query, kind="idiom", hidden=()):
    http = FakeDict(hidden)
    return DictionaryClient("KEY", get=http).search(query, kind), http


# --- 1. the plainer form -------------------------------------------------------------------------

def test_a_속되게_entry_is_replaced_by_the_plain_form_it_points_to():
    results, _ = search("녹초를 부르다")
    assert [r["headword"] for r in results] == ["녹초가 되다"]
    plain = results[0]
    assert plain["target_code"] == "7002" and plain["definition"] == ENTRIES["녹초가 되다"][2]
    assert plain["examples"] == ["하루 종일 걸었더니 {녹초가 되었다}."]  # meaning and examples are the dictionary's, unchanged
    assert plain["plainer_than"] == "녹초를 부르다"


def test_a_definition_that_just_points_to_another_form_is_followed_even_without_the_mark():
    results, _ = search("힘이 빠지다")
    assert [r["headword"] for r in results] == ["기운이 빠지다"] and results[0]["plainer_than"] == "힘이 빠지다"


def test_if_the_plain_form_is_not_in_the_dictionary_the_entry_is_kept():
    results, _ = search("녹초를 부르다", hidden={"녹초가 되다"})
    assert [r["headword"] for r in results] == ["녹초를 부르다"] and "plainer_than" not in results[0]


def test_a_속되게_entry_with_a_real_definition_is_kept_and_no_lookup_is_made():
    results, http = search("뻗어 눕다")
    assert [r["headword"] for r in results] == ["뻗어 눕다"]
    assert [q for kind, q in http.calls if kind == "search"] == ["뻗어 눕다"]  # nothing was looked up for a pointer


def test_a_plain_entry_is_left_alone_and_costs_no_extra_search():
    results, http = search("기운이 빠지다")
    assert [r["headword"] for r in results] == ["기운이 빠지다"]
    assert [q for kind, q in http.calls if kind == "search"] == ["기운이 빠지다"]


def test_the_pointer_must_match_a_headword_exactly():
    # "골이 나다" is defined "(속되게) 화가 나다." but 화가 나다 is not a headword here: the entry stays
    results, _ = search("골이 나다")
    assert [r["headword"] for r in results] == ["골이 나다"]


# --- inserted in the writer's tense --------------------------------------------------------------

@pytest.mark.parametrize("mine, expected", [
    ("피곤했다.", "[녹초가 되었다]."),
    ("피곤해서 쓰러졌다.", "[녹초가 되어서] 쓰러졌다."),
    ("피곤하다.", "[녹초가 되다]."),
    ("피곤한 하루였다.", "[녹초가 된] 하루였다."),
])
def test_a_plain_idiom_goes_in_with_my_tense(mine, expected):
    assert insert_headword(mine, "피곤했다", "녹초가 되다", set(), 0).text == expected


# --- 2. a noun keeps the copula and the tense -----------------------------------------------------

DROP = {"완전", "진짜", "너무"}


def test_the_example_from_the_page_with_the_whole_phrase_still_there():
    result = insert_headword("떡볶이가 완전 레전드였다.", "완전 레전드였다", "압권", DROP, 0)
    assert result.text == "떡볶이가 [압권이었다]."
    assert (result.original, result.standing, result.token) == ("완전 레전드였다", "[압권이었다]", "[압권이었다]")


def test_after_i_deleted_the_intensifier():
    assert insert_headword("떡볶이가 레전드였다.", "완전 레전드였다", "압권", DROP, 0).text == "떡볶이가 [압권이었다]."


@pytest.mark.parametrize("mine, headword, expected", [
    ("떡볶이가 레전드였다.", "최고", "떡볶이가 [최고였다]."),                # a noun ending in a vowel: 였, not 이었
    ("떡볶이가 레전드였다.", "일품", "떡볶이가 [일품이었다]."),              # ending in a consonant: 이었
    ("떡볶이가 레전드였지만 비쌌다.", "압권", "떡볶이가 [압권이었지만] 비쌌다."),
    ("떡볶이가 레전드이다.", "압권", "떡볶이가 [압권이다]."),
    ("떡볶이는 레전드였고 국물도 좋았다.", "압권", "떡볶이는 [압권이었고] 국물도 좋았다."),
])
def test_a_noun_suggestion_keeps_the_copula_and_the_ending(mine, headword, expected):
    assert insert_headword(mine, "레전드였다", headword, DROP, 0).text == expected


def test_a_verb_or_adjective_in_my_text_still_gets_a_noun_with_the_copula():
    assert insert_headword("정말 피곤했다.", "정말 피곤했다", "녹초", DROP, 0).text == "[녹초였다]."


def test_a_noun_in_my_text_without_a_copula_is_replaced_as_it_is():
    assert insert_headword("떡볶이는 레전드!", "레전드", "압권", DROP, 0).text == "떡볶이는 [압권]!"
