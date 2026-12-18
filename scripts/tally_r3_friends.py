"""R3′: friends judged the same 30 items; compare friend-me agreement with the AI judge's.

    .venv/bin/python scripts/tally_r3_friends.py

Reads records/r3_friends/*.txt (never committed): one file per friend, answers numbered 1..30 in the
order of the survey, no names inside. Prints "friend 1", "friend 2" ... in file order, never file names.
Each friend's agreement with me is matches out of 30; the average is taken over friends. The judge
passes if its majority agreement with me (3 runs, as in R3) is at least that average. It needs
all 3 judge runs; until then only the friends' numbers are printed.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from judge_r3 import RUN_COUNT, agreement  # noqa: E402

LABEL = {"괜찮음": "괜찮음", "괜찮": "괜찮음", "괜": "괜찮음", "과함": "과함", "과": "과함"}
LINE = re.compile(r"^\s*(\d+)\s*(?:번|[.:)\-])?\s*(괜찮음|괜찮|과함|괜|과)")


def parse_answers(text: str, ids: list) -> dict:
    """{item id: label} from numbered lines. A missing or unclear answer is refused, not guessed."""
    answers = {}
    for line in text.splitlines():
        match = LINE.match(line)
        if match and 1 <= int(match.group(1)) <= len(ids):
            answers[ids[int(match.group(1)) - 1]] = LABEL[match.group(2)]
    missing = [n for n, i in enumerate(ids, 1) if i not in answers]
    if missing:
        raise ValueError(f"missing {len(missing)} of {len(ids)} answers (items {', '.join(map(str, missing[:8]))}"
                         f"{'...' if len(missing) > 8 else ''}); the sheet is not used")
    return answers


def tally(friends: list, mine: dict, judge_matches: int) -> dict:
    matches = [sum(sheet.get(i) == answer for i, answer in mine.items()) for sheet in friends]
    average = sum(matches) / len(matches)
    return {"friends": matches, "average": average, "judge": judge_matches,
            "passed": judge_matches >= average}


def judge_matches(runs_dir: Path, mine: dict):
    runs = []
    for number in range(1, RUN_COUNT + 1):
        path = Path(runs_dir) / f"run{number}.json"
        if not path.exists():
            return None
        run = json.loads(path.read_text(encoding="utf-8"))
        if not run["complete"]:
            return None
        runs.append(run)
    return agreement(runs, mine)["matches"]


def main(argv=None, out=print):
    parser = argparse.ArgumentParser()
    parser.add_argument("--friends", default=str(ROOT / "records" / "r3_friends"))
    parser.add_argument("--mine", default=str(ROOT / "data" / "eval" / "r3_mine.json"))
    parser.add_argument("--items", default=str(ROOT / "data" / "eval" / "r3_items.json"))
    parser.add_argument("--runs", default=str(ROOT / "data" / "eval" / "r3_judge"))
    args = parser.parse_args(argv)
    mine = json.loads(Path(args.mine).read_text(encoding="utf-8"))["answers"]
    ids = [item["id"] for item in json.loads(Path(args.items).read_text(encoding="utf-8"))["items"]]
    files = sorted(Path(args.friends).glob("*.txt")) if Path(args.friends).is_dir() else []
    if not files:
        sys.exit("No friend answers found (records/r3_friends/*.txt). R3′ is optional; nothing to tally.")
    sheets = []
    for number, path in enumerate(files, 1):
        try:
            sheets.append(parse_answers(path.read_text(encoding="utf-8"), ids))
        except ValueError as error:
            sys.exit(f"friend {number}: {error}")
    matches = [sum(s.get(i) == a for i, a in mine.items()) for s in sheets]
    for number, count in enumerate(matches, 1):
        out(f"friend {number}: {count}/{len(mine)} ({100 * count / len(mine):.1f}%)")
    average = sum(matches) / len(matches)
    out(f"{len(matches)} friend(s), average {average:.1f}/{len(mine)} ({100 * average / len(mine):.1f}%)")
    judge = judge_matches(Path(args.runs), mine)
    if judge is None:
        out(f"The AI judge's number needs all {RUN_COUNT} complete runs; not available yet, so no pass or fail.")
        return
    result = tally(sheets, mine, judge)
    out(f"AI judge (majority of {RUN_COUNT} runs): {judge}/{len(mine)} ({100 * judge / len(mine):.1f}%)")
    out("R3′: " + ("PASS" if result["passed"] else "FAIL") + " (the judge must reach at least the friends' average)")


if __name__ == "__main__":
    main()
