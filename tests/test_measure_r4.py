"""measure_r4.py reads my_writing/ (only I run it) and prints numbers, never any text."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from measure_r4 import load_period, main  # noqa: E402

SECRET = "비밀스러운문장"
FRONT = "---\ncategory: experience\n---\n"


def write(folder, name, body):
    (folder / name).write_text(body, encoding="utf-8")


@pytest.fixture
def folder(tmp_path):
    habit = "오늘 진짜 너무 피곤했다. 진짜 너무 좋았다. 진짜 너무 웃겼다."
    varied = "새벽 공기가 차갑고 맑았다. 발표 자료를 꼼꼼히 다듬었다. 친구와 따뜻한 국물을 나누었다."
    for day in ("05", "08", "10", "11"):
        write(tmp_path, f"2026-12-{day}.md", FRONT + habit + SECRET)
    for day in ("13", "15", "16", "17"):
        write(tmp_path, f"2026-12-{day}.md", FRONT + varied)
    write(tmp_path, "2026-12-12.md", varied)  # between the periods: not used
    write(tmp_path, "notes.md", varied)  # no date: not used
    return tmp_path


def test_periods_are_chosen_by_the_date_in_the_file_name(folder):
    assert len(load_period(folder, "2026-12-05", "2026-12-11")) == 4
    assert len(load_period(folder, "2026-12-13", "2026-12-17")) == 4


def test_frontmatter_is_removed(folder):
    assert all("category" not in t for t in load_period(folder, "2026-12-05", "2026-12-11"))


def test_two_files_on_one_day_are_both_used_in_order(tmp_path):
    write(tmp_path, "2026-12-05_a.md", "첫째")
    write(tmp_path, "2026-12-05_b.md", "둘째")
    assert load_period(tmp_path, "2026-12-05", "2026-12-05") == ["첫째", "둘째"]


def test_prints_numbers_and_the_verdict_but_no_text(folder):
    lines = []
    main(["--dir", str(folder)], out=lines.append)
    text = "\n".join(lines)
    assert "PASS" in text and "100" in text
    assert SECRET not in text and "진짜" not in text and "피곤" not in text


def test_fewer_than_three_texts_is_refused_without_text(tmp_path):
    write(tmp_path, "2026-12-05.md", SECRET)
    lines = []
    with pytest.raises(SystemExit) as stop:
        main(["--dir", str(tmp_path)], out=lines.append)
    assert SECRET not in str(stop.value) and SECRET not in "".join(lines)


def test_detail_prints_the_count_per_expression_for_each_period(folder):
    lines = []
    main(["--dir", str(folder), "--detail"], out=lines.append)
    text = "\n".join(lines)
    assert "진짜" in text and "너무" in text and "First week" in text
    assert SECRET not in text  # only the flagged expressions, never sentences


def test_without_detail_no_expression_is_printed(folder):
    lines = []
    main(["--dir", str(folder)], out=lines.append)
    assert "진짜" not in "\n".join(lines)


def test_files_come_with_their_names_and_the_rewrites_folder_is_never_read(tmp_path):
    from measure_r4 import load_period_files

    write(tmp_path, "2026-12-13.md", "초고")
    (tmp_path / "rewrites").mkdir()
    write(tmp_path / "rewrites", "2026-12-13.md", "고쳐 쓴 글")
    assert load_period_files(tmp_path, "2026-12-13", "2026-12-17") == [("2026-12-13.md", "초고")]
    assert load_period(tmp_path, "2026-12-13", "2026-12-17") == ["초고"]
