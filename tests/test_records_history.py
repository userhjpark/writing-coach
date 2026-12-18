"""내 기록 lists past entries by date: draft and rewrite side by side, changed sentences
highlighted, and the before -> after counts (E4)."""
from test_my_record_page import page, services, shown

from coach.highlight import highlight

DRAFT_A = "오늘 진짜 피곤했다. 밥을 먹었다."
REVISED_A = "오늘 몹시 피곤했다. 밥을 먹었다."
DRAFT_B = "어제는 비가 왔다."


def add(svc, created, draft, revised=None, counts=None):
    record = svc.store.save_draft(draft)
    stored = svc.store.load(record["id"])
    stored["created"] = created
    stored["id"] = record["id"]
    if revised:
        stored["revised"] = revised
    if counts:
        stored["counts"] = counts
    svc.store._write(stored)
    return stored


def bodies(at):
    return [h.proto.body for h in at.get("html")]


def test_entries_are_listed_by_date_newest_date_first(tmp_path):
    svc = services(tmp_path)
    add(svc, "2026-12-16T10:00:00", DRAFT_B)
    add(svc, "2026-12-18T10:00:00", DRAFT_A, REVISED_A)
    text = shown(page(svc))
    assert "2026-12-18" in text and "2026-12-16" in text
    assert text.index("2026-12-18") < text.index("2026-12-16")


def test_the_draft_and_the_rewrite_are_side_by_side_in_two_columns(tmp_path):
    svc = services(tmp_path)
    add(svc, "2026-12-18T10:00:00", DRAFT_A, REVISED_A)
    at = page(svc)
    assert not at.exception
    assert len(at.columns) >= 2
    html = bodies(at)
    assert "오늘 진짜 피곤했다." in html[0] and "오늘 몹시 피곤했다." in html[1]  # draft first, rewrite second
    assert "내 글" in shown(at) and "고쳐 쓴 글" in shown(at)


def test_only_the_changed_sentence_is_highlighted_in_both_columns(tmp_path):
    svc = services(tmp_path)
    add(svc, "2026-12-18T10:00:00", DRAFT_A, REVISED_A)
    draft_html, revised_html = bodies(page(svc))[:2]
    assert ">오늘 몹시 피곤했다.</mark>" in revised_html and revised_html.count("<mark") == 1
    assert ">오늘 진짜 피곤했다.</mark>" in draft_html and draft_html.count("<mark") == 1


def test_the_counts_before_and_after_are_shown_with_the_entry(tmp_path):
    svc = services(tmp_path)
    add(svc, "2026-12-18T10:00:00", DRAFT_A, REVISED_A,
        counts=[{"expression": "진짜", "before": 4, "after": 1}])
    assert "진짜 4번 → 1번" in shown(page(svc))


def test_an_entry_without_a_rewrite_says_so_and_has_no_counts(tmp_path):
    svc = services(tmp_path)
    add(svc, "2026-12-16T10:00:00", DRAFT_B)
    at = page(svc)
    assert "아직 고쳐 쓴 글이 없어요" in shown(at)
    assert "→" not in shown(at).replace("→ ", "→ ") or "번 →" not in shown(at)
    assert "어제는 비가 왔다." in bodies(at)[0]


def test_two_entries_on_one_day_show_the_newer_first(tmp_path):
    svc = services(tmp_path)
    add(svc, "2026-12-18T09:00:00", "아침 글이다.")
    add(svc, "2026-12-18T21:00:00", "저녁 글이다.")
    html = "".join(bodies(page(svc)))
    assert html.index("저녁 글이다.") < html.index("아침 글이다.")


def test_nothing_is_listed_when_saving_is_off(tmp_path):
    at = page(services(tmp_path, enabled=False))
    assert not at.exception and "저장된 글이 아직 없어요" in shown(at)
    assert not at.get("html")


def test_the_shared_highlight_escapes_html_and_marks_the_spans():
    out = highlight("a <b> c", [{"type": "slang", "positions": [[2, 5]]}])
    assert "&lt;b&gt;" in out and "<mark" in out and "<b>" not in out
