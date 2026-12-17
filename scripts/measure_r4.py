"""R4: compare the last week's drafts with the first week's baseline. Run it yourself.

    .venv/bin/python scripts/measure_r4.py

Reads my_writing/ (files named YYYY-MM-DD*.md, optional --- frontmatter ---). Prints numbers
only, never any text. With --detail it also prints the flagged expressions (not sentences),
in the terminal only; do not paste that output into the repository. Periods: first week 12/5-12/11, last week 12/13-12/17 (change with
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


def read_text(path: Path) -> str:
    """The file's text without its frontmatter."""
    return FRONTMATTER.sub("", Path(path).read_text(encoding="utf-8"), count=1).strip()


def load_period_files(folder: Path, start: str, end: str) -> list:
    """[(file name, text)] of the files dated start..end (inclusive), in file-name order.

    Only files directly in the folder are read, so a subfolder such as rewrites/ is never counted.
    """
    found = []
    for path in sorted(Path(folder).iterdir()):
        match = DATE.match(path.name)
        if not path.is_file() or not match or path.suffix not in {".md", ".txt"} \
                or not start <= match.group(1) <= end:
            continue
        text = read_text(path)
        if text:
            found.append((path.name, text))
    return found


def load_period(folder: Path, start: str, end: str) -> list:
    """Texts of the files dated start..end (inclusive), in file-name order, frontmatter removed."""
    return [text for _, text in load_period_files(folder, start, end)]


def main(argv=None, out=print):
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default=str(ROOT / "my_writing"))
    parser.add_argument("--first-start", default="2026-12-05")
    parser.add_argument("--first-end", default="2026-12-11")
    parser.add_argument("--last-start", default="2026-12-13")
    parser.add_argument("--last-end", default="2026-12-17")
    parser.add_argument("--detail", action="store_true",
                        help="also print, in the terminal only, the count per flagged expression")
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
    if args.detail:
        for name, key in (("First week", "first"), ("Last week ", "last")):
            counts = sorted(result["details"][key].items(), key=lambda kv: (-kv[1], kv[0]))
            out(f"{name} by expression: " + ", ".join(f"{word} {n}" for word, n in counts))
    out(f"Slang/repeats per 100 eojeol went {'down' if result['per_100_improved'] else 'not down'}; "
        f"different-word share went {'up' if result['ratio_improved'] else 'not up'}.")
    out("R4: " + ("PASS" if result["passed"] else "FAIL"))


if __name__ == "__main__":
    main()
