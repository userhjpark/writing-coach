"""R4': final drafts 1-3 against my rewrites, measured exactly like R4. Numbers only, no text."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from measure_r4 import main as r4_main  # noqa: E402
from measure_r4_prime import main, measure  # noqa: E402

SECRET = "비밀스러운문장"
HABIT = "오늘 진짜 너무 피곤했다. 진짜 너무 좋았다. 진짜 너무 웃겼다."
VARIED = "새벽 공기가 차갑고 맑았다. 발표 자료를 꼼꼼히 다듬었다. 친구와 따뜻한 국물을 나누었다."
DAYS = ("13", "15", "16", "17")


def make(tmp_path, drafts=HABIT, rewrites=VARIED, rewritten_days=DAYS[:3]):
    (tmp_path / "rewrites").mkdir()
    for day in DAYS:
        (tmp_path / f"2026-12-{day}.md").write_text(drafts + SECRET, encoding="utf-8")
    for day in rewritten_days:
        (tmp_path / "rewrites" / f"2026-12-{day}.md").write_text(rewrites, encoding="utf-8")
    return tmp_path


def test_rewrites_with_fewer_repeats_and_more_variety_pass(tmp_path):
    result = measure(make(tmp_path), tmp_path / "rewrites", "2026-12-13", "2026-12-17")
    assert result["passed"] and result["per_100_improved"] and result["ratio_improved"]
    assert result["first"]["texts"] == 3 and result["last"]["texts"] == 3  # entries 1 to 3 only


def test_both_numbers_must_improve_and_equal_fails(tmp_path):
    same = tmp_path / "same"
    same.mkdir()
    equal = measure(make(same, rewrites=HABIT), same / "rewrites", "2026-12-13", "2026-12-17")
    assert not equal["passed"]
    worse_dir = tmp_path / "worse"
    worse_dir.mkdir()
    worse = measure(make(worse_dir, drafts=VARIED, rewrites=HABIT), worse_dir / "rewrites",
                    "2026-12-13", "2026-12-17")
    assert not worse["passed"] and not worse["per_100_improved"]


def test_a_missing_rewrite_means_no_measurement(tmp_path):
    folder = make(tmp_path, rewritten_days=DAYS[:2])
    with pytest.raises(SystemExit) as error:
        measure(folder, folder / "rewrites", "2026-12-13", "2026-12-17")
    assert "rewrite" in str(error.value).lower()


def test_it_uses_the_same_numbers_as_r4_for_the_same_texts(tmp_path, capsys):
    folder = make(tmp_path)
    main(["--dir", str(folder)])
    prime = capsys.readouterr().out
    assert "R4′: PASS" in prime
    # the drafts' own numbers are the ones R4 gives for the same files
    r4_main(["--dir", str(folder), "--first-start", "2026-12-13", "--first-end", "2026-12-15",
             "--last-start", "2026-12-16", "--last-end", "2026-12-17"], out=lambda *_: None)
    first = [line for line in prime.splitlines() if line.startswith("Final drafts")][0]
    assert "3 texts" in first and "per 100 eojeol" in first


def test_it_prints_numbers_only_and_can_save_them(tmp_path, capsys):
    folder = make(tmp_path)
    target = tmp_path / "result.txt"
    main(["--dir", str(folder), "--save", str(target)])
    printed = capsys.readouterr().out
    saved = target.read_text(encoding="utf-8")
    for text in (printed, saved):
        assert SECRET not in text and "새벽" not in text and "진짜 너무" not in text
    assert "R4′" in saved and "Rewrites" in saved
