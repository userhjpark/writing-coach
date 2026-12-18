"""Redesign: slang and repeats are red wavy underlines, changed sentences a pencil-yellow highlight,
suggestions are small numbers ①②③ in my text with matching numbered notes below."""
from fakes import call
from test_app import fake_services, send, start

from coach.highlight import CARET, edit_view, highlight
from coach.marginalia import label, number_phrases
from coach.theme import PALETTE

TEXT = "오늘 진짜 피곤했다. 그냥 잤다."


def tag(html, word):
    start = html.index(f">{word}</mark>")
    return html[html.rindex("<mark", 0, start):start]


def test_slang_and_repeats_are_red_wavy_underlines_not_boxes():
    for kind in ("slang", "repetition"):
        mark = tag(highlight(TEXT, [{"type": kind, "positions": [[3, 5]]}]), "진짜")
        assert "underline wavy" in mark and "background:none" in mark.replace(" ", "")
        assert PALETTE["red"] in mark or "var(--pen" in mark


def test_a_loanword_is_a_red_dotted_underline_and_a_changed_sentence_is_pencil_yellow():
    loan = tag(highlight(TEXT, [{"type": "loanword", "positions": [[3, 5]]}]), "진짜")
    assert "underline dotted" in loan and "wavy" not in loan
    changed = tag(highlight(TEXT, [{"type": "changed", "positions": [[3, 5]]}]), "진짜")
    assert f"background:{PALETTE['highlighter']}" in changed and "wavy" not in changed
    assert f"color:{PALETTE['ink']}" in changed  # ink on yellow, in dark mode too


def test_numbers_stand_after_the_phrase_they_belong_to_and_text_is_escaped():
    html = highlight("<b>진짜</b> 피곤했다. 잤다.", [], notes=[(14, "①"), (18, "②")])
    assert "<b>" not in html and "&lt;b&gt;" in html
    assert html.index("피곤했다") < html.index("①") < html.index("잤다") and "②" in html
    assert "<sup" in html


def test_a_number_inside_a_mark_goes_after_the_mark():
    html = highlight("오늘 진짜", [{"type": "slang", "positions": [[3, 5]]}], notes=[(4, "①")])
    assert html.index("</mark>") < html.index("①")


def test_phrases_are_numbered_in_the_order_they_stand_in_the_text():
    draft = "오늘 진짜 너무 피곤했다. 그리고 완전 좋았다."
    rows = number_phrases(draft, ["완전 좋았다", "너무 피곤했다", "없는 구절", "완전 좋았다"])
    assert [(r["number"], r["phrase"], r["label"]) for r in rows] == [
        (1, "너무 피곤했다", "①"), (2, "완전 좋았다", "②")]
    assert rows[0]["end"] == draft.index("너무 피곤했다") + len("너무 피곤했다")
    assert label(10) == "⑩" and label(11) == "(11)"


def test_the_gap_marker_is_a_red_caret_and_inserted_words_are_green():
    html = edit_view("오늘 많이 걸었다", inserted=[], gaps=[3])
    assert CARET in html and html.count(CARET) == 1
    assert PALETTE["green"] in edit_view("[감상하다]", inserted=[[0, 6]], gaps=[])


def margin_page(tmp_path):
    services = fake_services(
        tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="근거"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게", "replaces": "진짜 아무것도 하기 싫었다"}]))
    at = send(start(services), "오늘 진짜 너무 피곤했다. 진짜 아무것도 하기 싫었다.")
    at.button(key="suggest").click().run()
    assert not at.exception
    return at


def test_on_the_page_my_text_carries_the_number_and_the_note_below_matches_it(tmp_path):
    at = margin_page(tmp_path)
    shown = [h.proto.body for h in at.get("html")][0]
    assert "②" in shown and shown.index("하기 싫었다") < shown.index("②")  # ① is the first phrase, 너무 피곤했다
    notes = [m.value for m in at.markdown if m.value.startswith("②")]
    assert notes and "진짜 아무것도 하기 싫었다" in notes[0]  # the numbered note names the phrase
    assert "**발이 넓다**" in [m.value for m in at.markdown]  # the expression, plain
    assert "문학처럼" in [c.value for c in at.caption]  # the level, small plain text
    assert any(t.value.startswith("뜻:") for t in at.text)
    assert not any(m.value.startswith("### ") for m in at.markdown)
