"""R5: build the blind pairs for the friends. Run it yourself (it reads my_writing/).

    .venv/bin/python scripts/make_r5.py

Pairs: the nth first-week text against the nth last-week text, for n = 1..3 (same category).

    .venv/bin/python scripts/make_r5.py --kind rewrite     # R5-추가

R5-추가 pairs the first three final drafts with my own rewrite of each after using the coach.
The rewrites are in my_writing/rewrites/, named like the draft (never counted in R4 or R5).
Output goes to records/r5_rewrite/ instead of records/r5/.
Dates and frontmatter are removed and the left/right order is random. Writes, under records/r5/
(never committed): survey.md (send this to the friends) and key.json (which side is the last
week's text, for tally_r5.py; keep it to yourself).
"""
import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from measure_r4 import load_period, load_period_files, read_text  # noqa: E402

PAIRS = 3
INTRO = ("아래 세 쌍에서, 각 쌍마다 A와 B 중 더 잘 쓴 글을 하나 골라 주세요. "
         "누가 쓴 글인지, 언제 쓴 글인지는 밝히지 않습니다.\n")


def make_pairs(first: list, last: list, rng: random.Random) -> list:
    if len(first) < PAIRS or len(last) < PAIRS:
        sys.exit(f"Need at least {PAIRS} texts in each period (first: {len(first)}, last: {len(last)}).")
    pairs = []
    for n in range(PAIRS):
        last_is = rng.choice("AB")
        pairs.append({"A": last[n] if last_is == "A" else first[n],
                      "B": last[n] if last_is == "B" else first[n], "last_is": last_is})
    return pairs


def default_out(kind: str) -> Path:
    return ROOT / "records" / ("r5_rewrite" if kind == "rewrite" else "r5")


def rewrite_inputs(folder: Path, rewrites: Path, start: str, end: str):
    """The first three final drafts and my rewrite of each. No rewrite for one of them: stop."""
    drafts = load_period_files(folder, start, end)[:PAIRS]
    if len(drafts) < PAIRS:
        sys.exit(f"Need at least {PAIRS} final drafts (found {len(drafts)}).")
    rewritten = []
    for number, (name, _) in enumerate(drafts, 1):
        path = Path(rewrites) / name
        text = read_text(path) if path.is_file() else ""
        if not text:
            sys.exit(f"No rewrite for entry {number}. The survey is not made: pairs are not chosen by hand.")
        rewritten.append(text)
    return [text for _, text in drafts], rewritten


def main(argv=None, rng=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=("drafts", "rewrite"), default="drafts")
    parser.add_argument("--dir", default=str(ROOT / "my_writing"))
    parser.add_argument("--rewrites", default=str(ROOT / "my_writing" / "rewrites"))
    parser.add_argument("--out", default=None)
    parser.add_argument("--first-start", default="2026-12-05")
    parser.add_argument("--first-end", default="2026-12-11")
    parser.add_argument("--last-start", default="2026-12-13")
    parser.add_argument("--last-end", default="2026-12-17")
    args = parser.parse_args(argv)
    if args.kind == "rewrite":
        first, last = rewrite_inputs(Path(args.dir), Path(args.rewrites), args.last_start, args.last_end)
    else:
        first = load_period(args.dir, args.first_start, args.first_end)
        last = load_period(args.dir, args.last_start, args.last_end)
    pairs = make_pairs(first, last, rng or random.SystemRandom())
    out = Path(args.out) if args.out else default_out(args.kind)
    out.mkdir(parents=True, exist_ok=True)
    parts = [INTRO]
    for n, pair in enumerate(pairs, 1):
        parts.append(f"\n## 쌍 {n}\n\n### A\n\n{pair['A']}\n\n### B\n\n{pair['B']}\n")
    (out / "survey.md").write_text("\n".join(parts), encoding="utf-8")
    (out / "key.json").write_text(
        json.dumps({str(n): p["last_is"] for n, p in enumerate(pairs, 1)}, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out / 'survey.md'} and {out / 'key.json'}. Send only survey.md.")


if __name__ == "__main__":
    main()
