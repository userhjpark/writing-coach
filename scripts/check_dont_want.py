"""R3″: count the saved suggestions that are on my don't-want list. Run it yourself.

    .venv/bin/python scripts/check_dont_want.py

Reads the suggestions saved in records/entries/ and records/r1/entries/, and my list from
records/memory.json (the two starting expressions if there is no file). Prints counts and the
expressions found, never any sentence. Pass: 0 found.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from coach.dictionary.headword import display_headword, variants  # noqa: E402
from coach.memory import MemoryStore  # noqa: E402

FOLDERS = ("entries", "r1/entries")


def forms_of(suggestion: dict) -> set:
    raw = str(suggestion.get("headword_raw") or suggestion.get("headword") or "")
    return {str(suggestion.get("headword") or ""), display_headword(raw), *variants(raw)} - {""}


def scan(records: Path, blocked: set) -> dict:
    entries = suggestions = 0
    found = []
    for folder in FOLDERS:
        for path in sorted((Path(records) / folder).glob("*.json")):
            try:
                entry = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            entries += 1
            for suggestion in entry.get("suggestions") or []:
                suggestions += 1
                if forms_of(suggestion) & blocked:
                    found.append(str(suggestion.get("headword")))
    return {"entries": entries, "suggestions": suggestions, "found": found}


def main(argv=None, out=print):
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", default=str(ROOT / "records"))
    args = parser.parse_args(argv)
    memory = MemoryStore(Path(args.records) / "memory.json", enabled=True)
    result = scan(Path(args.records), memory.blocked_forms())
    out(f"List: {len(memory.dont_want())} expressions. Scanned {result['entries']} saved entries, "
        f"{result['suggestions']} suggestions.")
    out(f"On my don't-want list: {len(result['found'])}"
        + (": " + ", ".join(sorted(set(result["found"]))) if result["found"] else ""))
    out("R3″: " + ("PASS" if not result["found"] else "FAIL"))


if __name__ == "__main__":
    main()
