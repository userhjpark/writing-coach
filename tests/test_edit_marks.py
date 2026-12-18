"""User-testing fix 2: a removed spot gets a small gap marker, not a yellow word.

Bug: after 빼 보기 on 진짜, the next word 많이 got the yellow "뺀 자리" mark, and the inserted
[감상하다] used the same yellow."""
from fakes import call
from test_app import fake_services, send, start

from coach.drops import drop_word, marked_view
from coach.highlight import GAP, INSERTED_COLOR, edit_view

YELLOW = "#ffe08a"


def test_marked_view_gives_the_position_of_each_gap_not_the_word_after_it():
    new, _ = drop_word("오늘 진짜 피곤했다. 진짜 좋았다.", "진짜")
    text, gaps = marked_view(new)
    assert text == "오늘 피곤했다. 좋았다." and gaps == [3, 11]
    assert [text[g:g + 3] for g in gaps] == ["피곤했", "좋았다"]  # where the words were left out


def test_the_next_word_is_not_marked_and_a_gap_marker_stands_between_the_words():
    html = edit_view("오늘 많이 걸었다", inserted=[], gaps=[3])
    assert "많이" in html and f"background:{YELLOW}" not in html and "<mark" not in html
    assert html.count(GAP) == 1 and html.index(GAP) < html.index("많이")


def test_inserted_words_have_their_own_style_that_is_not_the_yellow_of_changes():
    html = edit_view("장르의 음악을 [감상하다] 좋았다", inserted=[[9, 15]], gaps=[])
    assert f"background:{INSERTED_COLOR}" in html and YELLOW not in html and INSERTED_COLOR != YELLOW
    assert ">[감상하다]</mark>" in html


def test_text_is_escaped_and_a_gap_at_the_end_is_kept():
    html = edit_view("a<b>", inserted=[], gaps=[4])
    assert "&lt;b&gt;" in html and "<b>" not in html and html.count(GAP) == 1


def test_on_the_page_a_dropped_word_leaves_a_gap_and_no_yellow(tmp_path):
    services = fake_services(tmp_path, call("ask_question", question="무엇이 좋았나요?", reason="근거"))
    at = send(start(services), "오늘 진짜 많이 걸었다. 진짜 좋았다.")
    at.toggle(key="drop_진짜").set_value(True).run()
    assert not at.exception
    shown = [h.proto.body for h in at.get("html")][-1]
    assert GAP in shown and "background:#ffe08a" not in shown
    assert any("뺀 자리" in c.value for c in at.caption)
    assert not any("노란 곳이 뺀 자리" in c.value for c in at.caption)
