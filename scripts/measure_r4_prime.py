"""R4′: the first three final drafts against my rewrite of each, measured exactly like R4.

    .venv/bin/python scripts/measure_r4_prime.py [--save data/eval/r4_prime_result.txt]

Reads my_writing/ and my_writing/rewrites/ (only I run it). Prints numbers only, never any text.
It uses coach.metrics.stats.compare_periods, the same code R4 uses: the drafts take the place of
the first week and the rewrites the place of the last week. Both numbers must improve.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from measure_r4 import load_period_files, read_text  # noqa: E402

from coach.metrics.stats import StatsError, compare_periods  # noqa: E402

PAIRS = 3


def measure(folder, rewrites, start: str, end: str) -> dict:
    drafts = load_period_files(folder, start, end)[:PAIRS]
    if len(drafts) < PAIRS:
        sys.exit(f"Need at least {PAIRS} final drafts (found {len(drafts)}).")
    rewritten = []
    for number, (name, _) in enumerate(drafts, 1):
        path = Path(rewrites) / name
        text = read_text(path) if path.is_file() else ""
        if not text:
            sys.exit(f"No rewrite for entry {number}: R4′ is not measured with a missing rewrite.")
        rewritten.append(text)
    try:
        return compare_periods([text for _, text in drafts], rewritten)
    except StatsError as error:
        sys.exit(str(error))


def lines(result: dict) -> list:
    rows = []
    for name, part in (("Final drafts", result["first"]), ("Rewrites   ", result["last"])):
        rows.append(f"{name}: {part['texts']} texts, {part['eojeol']} eojeol, {part['flagged']} slang/repeated, "
                    f"{part['per_100']:.2f} per 100 eojeol, {part['distinct']}/{part['vocab_tokens']} different "
                    f"words = {part['ratio']:.3f}")
    rows.append(f"Slang/repeats per 100 eojeol went {'down' if result['per_100_improved'] else 'not down'}; "
                f"different-word share went {'up' if result['ratio_improved'] else 'not up'}.")
    rows.append("R4′: " + ("PASS" if result["passed"] else "FAIL"))
    return rows


def main(argv=None, out=print):
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default=str(ROOT / "my_writing"))
    parser.add_argument("--rewrites", default=None)
    parser.add_argument("--start", default="2026-12-13")
    parser.add_argument("--end", default="2026-12-17")
    parser.add_argument("--save", default=None, help="write the numbers (no text) to this file")
    args = parser.parse_args(argv)
    result = measure(args.dir, args.rewrites or Path(args.dir) / "rewrites", args.start, args.end)
    rows = lines(result)
    for row in rows:
        out(row)
    if args.save:
        Path(args.save).write_text(
            "R4′ result (final drafts 1-3 vs my rewrites; numbers only, measured with scripts/measure_r4_prime.py)\n\n"
            + "\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
