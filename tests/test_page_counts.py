"""Counting on the write page (D): this draft first, the period total in brackets, at most 5
repeats used 3+ times in THIS draft. find_overused and the R2/R4 rules are not changed."""
import copy

from fakes import call
from test_app import fake_services, send, start, texts

from coach.metrics.counts import compare_counts
from coach.metrics.overused import find_overused
from coach.page_counts import count_label, for_page

PERIOD = ["어제 진짜 힘들었다. 진짜 졸렸다."]  # 진짜 twice in the period
DRAFT = "오늘 진짜 피곤했다. 밥을 먹었다. 밥이 맛있었다. 밥값이 비쌌다."


def item(found, name):
    return next(i for i in found["items"] if i["expression"] == name)


def test_count_label_puts_this_draft_first_and_the_period_in_brackets():
    found = find_overused("오늘 진짜 피곤했다.", PERIOD)
    assert count_label(item(found, "진짜"), True) == "이 글 1번 (이번 주 3번)"
    assert count_label(item(found, "진짜"), False) == "이 글 1번"


def test_a_word_used_three_times_in_the_week_but_once_here_is_not_a_repeat():
    period = ["친구랑 갔다. 친구가 웃었다.", "친구를 봤다."]
    found = find_overused("오늘 친구를 만났다. 영화를 봤다.", period)
    assert "친구" in [i["expression"] for i in found["items"]]  # find_overused still reports it
    assert "친구" not in [i["expression"] for i in for_page(found)["items"]]


def test_a_word_used_three_times_in_this_draft_is_a_repeat():
    found = find_overused("친구를 만났다. 친구가 웃었다. 친구와 먹었다.")
    assert "친구" in [i["expression"] for i in for_page(found)["items"]]


def test_slang_is_kept_even_once_and_repeats_are_cut_to_five_by_count():
    words = ["사과", "포도", "수박", "딸기", "참외", "복숭아"]
    text = " ".join(f"{w}를 샀다. {w}를 먹었다. {w}가 맛있다." + (" 사과도 샀다." if w == "사과" else "")
                    for w in words) + " 진짜 맛있었다."
    page = for_page(find_overused(text))
    repeats = [i for i in page["items"] if i["type"] == "repetition"]
    names = [i["expression"] for i in page["items"]]
    assert len(repeats) <= 5 and "진짜" in names
    assert "사과" in names  # the most used stays when the list is cut
    positions = [i["positions"][0] for i in page["items"]]
    assert positions == sorted(positions)


def test_for_page_does_not_change_what_find_overused_found():
    found = find_overused("친구를 만났다. 친구가 웃었다. 친구와 먹었다. 진짜 좋았다.", PERIOD)
    before = copy.deepcopy(found)
    for_page(found)
    assert found == before


def test_counts_are_per_draft_not_per_period():
    before = find_overused("오늘 진짜 피곤했다.", PERIOD)
    after = find_overused("오늘 피곤했다.", PERIOD)
    assert item(before, "진짜")["count"] == 3  # the period total, as before
    assert {r["expression"]: (r["before"], r["after"]) for r in compare_counts(before, after)}["진짜"] == (1, 0)


def test_the_page_shows_this_draft_first_and_the_period_in_brackets(tmp_path):
    services = fake_services(tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="근거"))
    for earlier in PERIOD:
        services.store.save_draft(earlier)
    at = send(start(services), "오늘 진짜 피곤했다.")
    assert not at.exception
    assert "진짜** · 유행어·말버릇 · 이 글 1번 (이번 주 3번)" in texts(at)


def test_the_period_total_counts_first_drafts_only(tmp_path):
    services = fake_services(tmp_path, call("ask_question", question="무엇이 힘들었나요?", reason="근거"))
    saved = services.store.save_draft("어제 진짜 힘들었다.")
    services.store.update(saved["id"], revised="진짜 진짜 진짜 진짜 진짜 진짜 좋았다.")  # a rewrite is not a draft
    at = send(start(services), "오늘 진짜 피곤했다.")
    assert "이 글 1번 (이번 주 2번)" in texts(at)
