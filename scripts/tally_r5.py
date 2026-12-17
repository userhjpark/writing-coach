"""R5: count the friends' answers.

    .venv/bin/python scripts/tally_r5.py [--responses FILE] [--key FILE]
    .venv/bin/python scripts/tally_r5.py --kind rewrite       # R5-추가 (records/r5_rewrite/)

responses.json (records/r5/, never committed) maps a friend's number to the side they chose:
    {"1": {"1": "A", "2": "B", "3": "A"}, "2": {...}, ...}
A friend counts for the last week if they chose the last week's text in 2 of the 3 pairs.
Pass: more than half of the friends (exactly half fails). At least 5 friends. Prints numbers only.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIN_FRIENDS = 5


def tally(responses: dict, key: dict) -> dict:
    if len(responses) < MIN_FRIENDS:
        sys.exit(f"Need at least {MIN_FRIENDS} friends; have {len(responses)}.")
    chose_last = 0
    for friend, choices in responses.items():
        if set(choices) != set(key) or any(side not in ("A", "B") for side in choices.values()):
            sys.exit(f"Friend {friend}: the answers must be A or B for every pair ({', '.join(sorted(key))}).")
        picked_last = sum(choices[pair] == key[pair] for pair in key)
        chose_last += picked_last >= 2
    return {"friends": len(responses), "chose_last": chose_last,
            "percent": round(100 * chose_last / len(responses), 1),
            "passed": chose_last * 2 > len(responses)}


def default_dir(kind: str) -> Path:
    return ROOT / "records" / ("r5_rewrite" if kind == "rewrite" else "r5")


def main(argv=None, out=print):
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=("drafts", "rewrite"), default="drafts")
    parser.add_argument("--responses")
    parser.add_argument("--key")
    args = parser.parse_args(argv)
    folder = default_dir(args.kind)
    result = tally(json.loads(Path(args.responses or folder / "responses.json").read_text(encoding="utf-8")),
                   json.loads(Path(args.key or folder / "key.json").read_text(encoding="utf-8")))
    verdict = "PASS" if result["passed"] else "FAIL"
    if args.kind == "rewrite":
        out(f"R5-추가: {result['chose_last']} of {result['friends']} friends chose my rewrite "
            f"({result['percent']}%). {verdict}")
    else:
        out(f"R5: {result['chose_last']} of {result['friends']} friends chose the last week's texts "
            f"({result['percent']}%). {verdict}")


if __name__ == "__main__":
    main()
