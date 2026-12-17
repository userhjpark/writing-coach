"""My habits over time: slang and repeated expressions in each saved draft, computed by code."""
from coach.habits import habit_rows, habit_totals

ENTRIES = [
    {"created": "2026-12-13T10:00:00", "draft": "오늘 진짜 너무 피곤했다. 진짜 힘들었다."},
    {"created": "2026-12-13T21:00:00", "draft": "저녁에는 진짜 맛있는 라멘을 먹었다."},
    {"created": "2026-12-15T09:00:00", "draft": "새벽 공기가 차갑고 맑았다. 발표 자료를 다듬었다."},
]


def test_one_row_per_day_in_date_order_with_all_drafts_of_that_day():
    rows = habit_rows(list(reversed(ENTRIES)))
    assert [r["date"] for r in rows] == ["2026-12-13", "2026-12-15"]
    assert rows[0]["drafts"] == 2 and rows[1]["drafts"] == 1


def test_numbers_are_flagged_expressions_per_100_eojeol():
    first, second = habit_rows(ENTRIES)
    assert first["flagged"] == 4  # 진짜 x3 and 너무
    assert first["per_100"] == round(100 * first["flagged"] / first["eojeol"], 2)
    assert second["flagged"] == 0 and second["per_100"] == 0


def test_totals_list_each_expression_with_its_count_most_frequent_first():
    totals = habit_totals(ENTRIES)
    assert totals[0] == ("진짜", 3) and ("너무", 1) in totals


def test_no_records_means_no_rows():
    assert habit_rows([]) == [] and habit_totals([]) == []
