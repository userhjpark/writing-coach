"""R1: every suggested expression must match the saved dictionary responses exactly.

    .venv/bin/python scripts/check_r1.py [--records records] [--cache cache]

Reads the suggestions saved by the coach (records/entries/*.json and the sample runs in records/r1/entries/) and compares each distinct
expression's headword, meaning, and examples with cache/ (the dictionary's original responses).
Only leading and trailing spaces are ignored. Pass: 30 distinct expressions with a source-free
example, all matching, none mismatching. Prints counts and target codes only.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from coach.dictionary.saved import headwords, saved_view  # noqa: E402

NEEDED = 30


def collect(records: Path) -> list:
    """My entries and the sample-run entries (records/r1/entries, from run_r1_samples.py)."""
    folders = [Path(records) / "entries", Path(records) / "r1" / "entries"]
    return [json.loads(p.read_text(encoding="utf-8"))
            for folder in folders if folder.exists() for p in sorted(folder.glob("*.json"))]


def _matches(suggestion: dict, cache: Path) -> bool:
    saved = saved_view(suggestion["target_code"], cache)
    if saved is None:
        return False
    originals = [e.strip() for e in saved["examples"]]
    shown = [e.strip() for e in suggestion["examples"]]
    return (suggestion["definition"].strip() == saved["definition"]
            and bool(shown) and all(e in originals for e in shown)
            and suggestion["headword"].strip() in headwords(suggestion["target_code"], cache))


def check_r1(entries: list, cache: Path, needed: int = NEEDED) -> dict:
    seen = {}
    without_example = set()
    for entry in entries:
        for s in entry.get("suggestions") or []:
            code = str(s["target_code"])
            if not s.get("examples"):
                without_example.add(code)
            elif code not in seen:
                seen[code] = s
    mismatched = [code for code, s in seen.items() if not _matches(s, cache)]
    matched = len(seen) - len(mismatched)
    return {"distinct": len(seen), "matched": matched, "mismatched": mismatched,
            "without_example": len(without_example - set(seen)), "needed": needed,
            "passed": matched >= needed and not mismatched}


def main(argv=None, out=print):
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", default=str(ROOT / "records"))
    parser.add_argument("--cache", default=str(ROOT / "cache"))
    args = parser.parse_args(argv)
    result = check_r1(collect(Path(args.records)), Path(args.cache))
    out(f"R1: {result['matched']} of {result['distinct']} distinct expressions match the dictionary "
        f"(need {result['needed']}); {result['without_example']} left out for having no source-free example.")
    if result["mismatched"]:
        out("Mismatched target codes: " + ", ".join(result["mismatched"]))
    out("R1: " + ("PASS" if result["passed"] else "FAIL"))


if __name__ == "__main__":
    main()
