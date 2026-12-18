"""R3': friends judge the same 30 items blind; compare friend-me agreement with the AI judge's."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from make_r3_friend_survey import build_survey  # noqa: E402
from tally_r3_friends import main, parse_answers, tally  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IDS = [f"i{n:02d}" for n in range(1, 31)]
MINE = {i: ("괜찮음" if n % 3 else "과함") for n, i in enumerate(IDS)}


def sheet(wrong=0, style="{n} {v}"):
    flip = {"괜찮음": "과함", "과함": "괜찮음"}
    return "\n".join(style.format(n=n, v=flip[MINE[i]] if n <= wrong else MINE[i])
                     for n, i in enumerate(IDS, 1))


def test_answers_are_read_by_number_in_several_common_styles():
    for style in ("{n} {v}", "{n}: {v}", "{n}. {v}", "{n}번 {v}"):
        assert parse_answers(sheet(style=style), IDS) == MINE
    short = "\n".join(f"{n} {'괜' if MINE[i] == '괜찮음' else '과'}" for n, i in enumerate(IDS, 1))
    assert parse_answers(short, IDS) == MINE


def test_an_incomplete_or_unclear_sheet_is_refused_not_guessed():
    with pytest.raises(ValueError) as error:
        parse_answers("1 괜찮음\n2 글쎄\n3 과함", IDS)
    assert "27" in str(error.value) or "missing" in str(error.value).lower()


def test_each_friend_is_compared_to_me_and_the_average_is_taken():
    friends = [parse_answers(sheet(wrong=3), IDS), parse_answers(sheet(wrong=7), IDS)]
    result = tally(friends, MINE, judge_matches=25)
    assert result["friends"] == [27, 23] and result["average"] == 25.0
    assert result["passed"] is True  # 25 >= 25: equal passes


def test_the_judge_below_the_friend_average_fails():
    friends = [parse_answers(sheet(wrong=3), IDS)]
    assert tally(friends, MINE, judge_matches=26)["passed"] is False
    assert tally(friends, MINE, judge_matches=27)["passed"] is True


def test_the_judge_is_not_asked_for_here_when_runs_are_missing(tmp_path, capsys):
    records = tmp_path / "records" / "r3_friends"
    records.mkdir(parents=True)
    (records / "a.txt").write_text(sheet(wrong=4), encoding="utf-8")
    (records / "b.txt").write_text(sheet(wrong=2), encoding="utf-8")
    main(["--friends", str(records), "--mine", str(ROOT / "data/eval/r3_mine.json"),
          "--items", str(ROOT / "data/eval/r3_items.json"), "--runs", str(tmp_path / "no_runs")])
    out = capsys.readouterr().out
    assert "friend 1: 26/30" in out and "friend 2: 28/30" in out and "average 27.0" in out
    assert "needs all 3" in out and "R3′: PASS" not in out and "R3′: FAIL" not in out


def test_names_in_file_names_are_never_printed(tmp_path, capsys):
    records = tmp_path / "f"
    records.mkdir()
    (records / "minji.txt").write_text(sheet(), encoding="utf-8")
    main(["--friends", str(records), "--mine", str(ROOT / "data/eval/r3_mine.json"),
          "--items", str(ROOT / "data/eval/r3_items.json"), "--runs", str(tmp_path / "no_runs")])
    assert "minji" not in capsys.readouterr().out


def test_the_survey_has_30_numbered_items_the_level_guide_and_no_answers():
    items = json.loads((ROOT / "data/eval/r3_items.json").read_text(encoding="utf-8"))["items"]
    levels = (ROOT / "data/levels.md").read_text(encoding="utf-8")
    survey = build_survey(items, levels)
    for number, item in enumerate(items, 1):
        assert f"{number}." in survey and item["expression"] in survey and item["sentence"] in survey
        assert item["id"] not in survey
    assert "[표현 수준 기준]" in survey and "일상" in survey and "괜찮음" in survey and "과함" in survey
    assert "AI" not in survey.split("[표현 수준 기준]")[0].replace("AI 판정자", "")  # no hint of the judge's answers
    mine = json.loads((ROOT / "data/eval/r3_mine.json").read_text(encoding="utf-8"))["answers"]
    assert "정답" not in survey and "내 판정" not in survey and len(mine) == 30
