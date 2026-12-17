"""Read the saved dictionary responses in cache/ (the originals R1 compares against)."""
import html
import json
from pathlib import Path

from coach.dictionary.headword import display_headword, variants
from coach.dictionary.parse import parse_view


def _items(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def saved_view(code: str, cache: Path) -> dict | None:
    """Definition and source-free examples from the saved view response, or None if not saved."""
    path = Path(cache) / f"view_{code}.json"
    if not path.exists():
        return None
    return parse_view(json.loads(path.read_text(encoding="utf-8")))


def headwords(code: str, cache: Path) -> list:
    """Every accepted spelling of the entry: from its view response and from search responses."""
    cache = Path(cache)
    raws = []
    path = cache / f"view_{code}.json"
    if path.exists():
        for item in _items(json.loads(path.read_text(encoding="utf-8")).get("channel", {}).get("item")):
            word = (item.get("wordInfo") or {}).get("word")
            if word:
                raws.append(word)
    for search in cache.glob("search_*.json"):
        body = json.loads(search.read_text(encoding="utf-8"))
        for item in _items(body.get("channel", {}).get("item")):
            if any(str(s.get("target_code")) == str(code) for s in _items(item.get("sense"))):
                raws.append(html.unescape(item["word"]))
    forms = []
    for raw in raws:
        forms += [display_headword(raw), *variants(raw)]
    return forms
