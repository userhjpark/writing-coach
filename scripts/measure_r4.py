"""R4: compare the last week's drafts with the first week's baseline. Run it yourself.

    .venv/bin/python scripts/measure_r4.py

Reads my_writing/ (files named YYYY-MM-DD*.md, optional --- frontmatter ---). Prints numbers
only, never any text. Periods: first week 12/5-12/11, last week 12/13-12/17 (change with
--first-start/--first-end/--last-start/--last-end). The last week must be drafts written
before using the coach.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from coach.metrics.stats import StatsError, compare_periods  # noqa: E402

DATE = re.compile(r"(\d{4}-\d{2}-\d{2})")
FRONTMATTER = re.compile(r"\A---\s*\n.*?\n---\s*(\n|\Z)", re.S)


def load_period(folder: Path, start: str, end: str) -> list:
    """Texts of the files dated start..end (inclusive), in file-name order, frontmatter removed."""
    texts = []
    for path in sorted(Path(folder).iterdir()):
        match = DATE.match(path.name)
        if not match or path.suffix not in {".md", ".txt"} or not start <= match.group(1) <= end:
            continue
        text = FRONTMATTER.sub("", path.read_text(encoding="utf-8"), count=1).strip()
        if text:
            texts.append(text)
    return texts


def main(argv=None, out=print):
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default=str(ROOT / "my_writing"))
    parser.add_argument("--first-start", default="2026-12-05")
    parser.add_argument("--first-end", default="2026-12-11")
    parser.add_argument("--last-start", default="2026-12-13")
    parser.add_argument("--last-end", default="2026-12-17")
    args = parser.parse_args(argv)
    first = load_period(args.dir, args.first_start, args.first_end)
    last = load_period(args.dir, args.last_start, args.last_end)
    try:
        result = compare_periods(first, last)
    except StatsError as error:
        sys.exit(str(error))
    for name, part in (("First week", result["first"]), ("Last week ", result["last"])):
        out(f"{name}: {part['texts']} texts, {part['eojeol']} eojeol, {part['flagged']} slang/repeated, "
            f"{part['per_100']:.2f} per 100 eojeol, {part['distinct']}/{part['vocab_tokens']} different words "
            f"= {part['ratio']:.3f}")
    out(f"Slang/repeats per 100 eojeol went {'down' if result['per_100_improved'] else 'not down'}; "
        f"different-word share went {'up' if result['ratio_improved'] else 'not up'}.")
    out("R4: " + ("PASS" if result["passed"] else "FAIL"))


if __name__ == "__main__":
    main()
