"""12/20: in the rewrite step the red marks only showed on the first draft, so I could not tell what was left.

Under the rewrite box a live line "아직 남은 말: 진짜 3번, 너무 1번, 개꿀" is computed by the detector (code only, no model
call) from the CURRENT rewrite, and those words are underlined in red in the preview under the box, like on the first
draft. When nothing is left: "유행어와 말버릇을 모두 고쳤어요." Words inside [ ] inserts do not count."""
from fakes import call
from test_app import fake_services, send, start

from coach.highlight import edit_view
from coach.remaining import line, mask_inserts

DRAFT = "진짜 진짜 진짜 너무 피곤했다. 밥은 개꿀이었다."


def item(name, kind, *positions):
    return {"expression": name, "type": kind, "count": len(positions), "positions": [list(p) for p in positions]}


# --- the pure pieces -------------------------------------------------------------------------------------------

def test_inserts_in_square_brackets_are_masked_with_spaces_of_the_same_length():
    text = "밥은 [개꿀이었다] 좋았다."
    masked = mask_inserts(text)
    assert len(masked) == len(text) and "개꿀" not in masked and masked.startswith("밥은 ") and masked.endswith(" 좋았다.")


def test_the_line_names_habit_words_with_their_counts_and_slang_by_name_in_text_order():
    items = [item("진짜", "slang", (0, 2), (3, 5), (6, 8)), item("너무", "slang", (9, 11)), item("개꿀", "slang", (20, 22))]
    assert line(items) == "아직 남은 말: 진짜 3번, 너무 1번, 개꿀"


def test_slang_used_twice_gets_its_count():
    assert line([item("개꿀", "slang", (0, 2), (5, 7))]) == "아직 남은 말: 개꿀 2번"


def test_a_repeated_word_gets_its_count_and_a_loanword_its_name():
    items = [item("친구", "repetition", (0, 2), (4, 6), (8, 10)), item("뷰", "loanword", (12, 13))]
    assert line(items) == "아직 남은 말: 친구 3번, 뷰"


def test_nothing_left_says_so():
    assert line([]) == "유행어와 말버릇을 모두 고쳤어요."


def test_the_preview_underlines_the_remaining_words_in_red():
    html = edit_view("진짜 좋았다.", [], [], marks=[(0, 2, "slang")])
    assert "<mark" in html and "wavy" in html and ">진짜</mark>" in html


# --- on the page -------------------------------------------------------------------------------------------------

def page(tmp_path):
    services = fake_services(
        tmp_path, call("ask_question", question="그때 어떤 마음이었나요?", reason="근거"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게", "replaces": "진짜 진짜 진짜 너무 피곤했다"}]))
    at = send(start(services), DRAFT)
    at.button(key="suggest").click().run()
    assert not at.exception
    return at, services


def captions(at):
    return [c.value for c in at.caption]


def remaining(at):
    return [c for c in captions(at) if c.startswith("아직 남은 말") or c.startswith("유행어와 말버릇을 모두")]


def test_the_line_starts_from_the_first_draft_and_is_under_the_box(tmp_path):
    at, _ = page(tmp_path)
    assert remaining(at) == ["아직 남은 말: 진짜 3번, 너무 1번, 개꿀"]
    labels = []

    def walk(node):
        for child in getattr(node, "children", {}).values():
            labels.append(getattr(child, "label", None) or getattr(child, "value", None))
            walk(child)
    walk(at.main)
    assert labels.index("고쳐 쓴 글") < labels.index(remaining(at)[0]) < labels.index("이대로 완료하기")


def test_it_follows_the_rewrite_live_with_no_model_call(tmp_path):
    at, services = page(tmp_path)
    before = len(services.model.requests)
    at.text_area(key="revised_input").input("진짜 피곤했다. 밥은 개꿀이었다.").run()
    assert remaining(at) == ["아직 남은 말: 진짜 1번, 개꿀"]
    at.text_area(key="revised_input").input("몹시 피곤했다. 밥이 정말 맛있었다.").run()
    assert remaining(at) == ["유행어와 말버릇을 모두 고쳤어요."]
    assert len(services.model.requests) == before


def test_words_inside_square_brackets_do_not_count(tmp_path):
    at, _ = page(tmp_path)
    at.text_area(key="revised_input").input("[기진맥진했다]. 밥은 [개꿀이었다] 좋았다.").run()
    assert remaining(at) == ["유행어와 말버릇을 모두 고쳤어요."]


def test_the_preview_under_the_box_underlines_what_is_left(tmp_path):
    at, _ = page(tmp_path)
    at.text_area(key="revised_input").input("진짜 피곤했다. 밥은 개꿀이었다.").run()
    previews = [h.proto.body for h in at.get("html") if "wavy" in h.proto.body and "밥은" in h.proto.body]
    assert any(">진짜</mark>" in p and ">개꿀</mark>" in p for p in previews)
