"""Convert a bracket marking file into an answers JSON file.

Run from the project root:   .venv/bin/python scripts/convert_marking.py
Other files:                 .venv/bin/python scripts/convert_marking.py --input FILE --output FILE
Defaults are data/examples/marking.txt and data/examples/answers.json.
The posts are always read from data/examples/posts.json.

This script only reads the brackets: [[slang or habit]] and {{repeated}}.
It does not detect anything and does not import any detection code.
"""
import argparse
import json
import re
import sys
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent.parent / "data" / "examples"

TYPES = {"[[": "slang", "{{": "repeat"}
CLOSING = {"[[": "]]", "{{": "}}"}
BRACKET = re.compile(r"(\[\[|\]\]|\{\{|\}\})")
BUNDLE_LINE = re.compile(r"=== bundle (\S+) \| done: (yes|no)")
POST_LINE = re.compile(r"\[(t\d+)\] (.*)")


class MarkingError(Exception):
    """marking.txt cannot be converted."""


def convert(marking_text, posts):
    """Return the answers for marking_text. posts is the content of posts.json."""
    lines, done = read_lines(marking_text)
    expected = [post["post_id"] for bundle in posts["bundles"] for post in bundle["posts"]]
    unknown = sorted(set(lines) - set(expected))
    if unknown:
        raise MarkingError(f"unknown post id: {', '.join(unknown)}")

    bundles = []
    for bundle in posts["bundles"]:
        bundle_id = bundle["bundle_id"]
        results = []
        for post in bundle["posts"]:
            post_id = post["post_id"]
            if post_id not in lines:
                raise MarkingError(f"{post_id}: missing from the marking file")
            line_bundle, marked = lines[post_id]
            if line_bundle != bundle_id:
                raise MarkingError(f"{post_id}: listed under bundle {line_bundle}, not {bundle_id}")
            plain, marks = read_marks(post_id, marked)
            if plain != post["text"]:
                raise MarkingError(f"{post_id}: the text differs from posts.json (only add brackets)")
            results.append({"post_id": post_id, "checked": done[bundle_id], "marks": marks})
        bundles.append({"bundle_id": bundle_id, "posts": results})

    return {
        "_description": "R2 answers. Generated from marking.txt by scripts/convert_marking.py. Do not edit by hand.",
        "bundles": bundles,
    }


def read_lines(marking_text):
    """Return {post_id: (bundle_id, marked_text)} and {bundle_id: done}."""
    lines, done, bundle_id = {}, {}, None
    for number, line in enumerate(marking_text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if match := BUNDLE_LINE.fullmatch(line):
            bundle_id = match[1]
            done[bundle_id] = match[2] == "yes"
        elif (match := POST_LINE.fullmatch(line)) and bundle_id:
            if match[1] in lines:
                raise MarkingError(f"{match[1]}: listed twice")
            lines[match[1]] = (bundle_id, match[2])
        else:
            raise MarkingError(f"line {number}: cannot read this line")
    return lines, done


def read_marks(post_id, marked):
    """Return the text without brackets, and one mark for each bracket pair."""
    plain, marks, opened = "", [], None
    for part in BRACKET.split(marked):
        if part in TYPES:
            if opened:
                raise MarkingError(f"{post_id}: brackets inside brackets")
            opened = (part, len(plain))
        elif part in CLOSING.values():
            if not opened or CLOSING[opened[0]] != part:
                raise MarkingError(f"{post_id}: '{part}' has no matching opening bracket")
            opening, start = opened
            if start == len(plain):
                raise MarkingError(f"{post_id}: empty brackets")
            marks.append({"surface": plain[start:], "type": TYPES[opening], "start": start, "end": len(plain)})
            opened = None
        else:
            if any(char in part for char in "[]{}"):
                raise MarkingError(f"{post_id}: single or extra bracket")
            plain += part
    if opened:
        raise MarkingError(f"{post_id}: '{opened[0]}' is not closed")
    for mark in marks:
        # nth: which occurrence of this surface in the post, counting from 1.
        mark["nth"] = sum(plain.startswith(mark["surface"], i) for i in range(mark["start"] + 1))
    return plain, marks


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Convert bracket marks into answers.")
    parser.add_argument("--input", type=Path, default=EXAMPLES / "marking.txt", help="marking file to read")
    parser.add_argument("--output", type=Path, default=EXAMPLES / "answers.json", help="answers file to write")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if args.input.resolve() == args.output.resolve():
        sys.exit("error: --input and --output must be different files")
    posts = json.loads((EXAMPLES / "posts.json").read_text(encoding="utf-8"))
    try:
        answers = convert(args.input.read_text(encoding="utf-8"), posts)
        output = json.dumps(answers, ensure_ascii=False, indent=2) + "\n"
        args.output.write_text(output, encoding="utf-8")
    except (MarkingError, OSError, UnicodeError) as error:
        sys.exit(f"error: {error}")
    all_posts = [post for bundle in answers["bundles"] for post in bundle["posts"]]
    count = sum(len(post["marks"]) for post in all_posts)
    checked = sum(post["checked"] for post in all_posts)
    print(f"{args.output} written: {count} marks, {checked} of {len(all_posts)} posts checked")


if __name__ == "__main__":
    main()
