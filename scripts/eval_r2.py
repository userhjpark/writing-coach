"""R2: how many of my marked slang/repeated expressions the detector finds. Run it with ./score.

    ./score                         (reads the answer-key path from .score_answers, not committed)
    .venv/bin/python scripts/eval_r2.py --answers PATH

Prints totals only: never a post id, expression, or position. Refuses to score if the answer
file's SHA-256 differs from data/examples/answers.sha256 (committed 12/6, before any detector).
A detection is found when it overlaps a mark of the same type (slang or repeat).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from coach.metrics.overused import find_overused  # noqa: E402

PASS_PERCENT = 90


def _detections(text: str, others: list) -> list:
    found = []
    for item in find_overused(text, others)["items"]:
        kind = "slang" if item["type"] == "slang" else "repeat"
        found += [(kind, start, end) for start, end in item["positions"]]
    return found


def evaluate(posts: dict, answers: dict) -> dict:
    marks_by_post = {p["post_id"]: p["marks"] for b in answers["bundles"] for p in b["posts"]}
    marked = found = false_hits = 0
    for bundle in posts["bundles"]:
        texts = {p["post_id"]: p["text"] for p in bundle["posts"]}
        for post_id, text in texts.items():
            if post_id not in marks_by_post:
                sys.exit("The answer file does not match the posts.")
            others = [t for i, t in texts.items() if i != post_id]
            detections = _detections(text, others)
            marks = marks_by_post[post_id]
            overlap = lambda d, m: d[0] == m["type"] and d[1] < m["end"] and d[2] > m["start"]  # noqa: E731
            marked += len(marks)
            found += sum(any(overlap(d, m) for d in detections) for m in marks)
            false_hits += sum(not any(overlap(d, m) for m in marks) for d in detections)
    return {"marked": marked, "found": found, "false_hits": false_hits,
            "percent": round(100 * found / marked, 1) if marked else 0.0,
            "passed": marked > 0 and found * 100 >= PASS_PERCENT * marked}


def answers_path(argument, config: Path) -> Path:
    if argument:
        return Path(argument)
    if not Path(config).exists():
        sys.exit("No answer file given. Use --answers PATH or put the path in .score_answers.")
    return Path(Path(config).read_text(encoding="utf-8").strip())


def main(argv=None, out=print):
    parser = argparse.ArgumentParser()
    parser.add_argument("--answers")
    parser.add_argument("--sha", default=str(ROOT / "data" / "examples" / "answers.sha256"))
    parser.add_argument("--posts", default=str(ROOT / "data" / "examples" / "posts.json"))
    args = parser.parse_args(argv)

    path = answers_path(args.answers, ROOT / ".score_answers")
    if not path.exists():
        sys.exit("The answer file was not found.")
    data = path.read_bytes()
    expected = {line.split()[1]: line.split()[0] for line in Path(args.sha).read_text(encoding="utf-8").splitlines()
                if len(line.split()) == 2}
    if expected.get("answers.json") != hashlib.sha256(data).hexdigest():
        sys.exit("The answer file's hash does not match answers.sha256. Not scoring.")
    answers = json.loads(data.decode("utf-8"))
    if not all(p["checked"] for b in answers["bundles"] for p in b["posts"]):
        sys.exit("The marking is not finished (some posts are not checked). Not scoring.")
    result = evaluate(json.loads(Path(args.posts).read_text(encoding="utf-8")), answers)
    out(f"R2: {result['found']} of {result['marked']} marks found ({result['percent']}%), "
        f"{result['false_hits']} false hits (not part of the pass). Pass line {PASS_PERCENT}%: "
        + ("PASS" if result["passed"] else "FAIL"))


if __name__ == "__main__":
    main()
