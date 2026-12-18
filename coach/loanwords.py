"""외래어: loanwords such as 디깅 and 딥하게, found by code as their own category.

The list is data/loanwords.json plus the words I add on 내 기록. It is separate from
data/slang.json and from find_overused (the R2/R4 detector), which never sees these words.
The page merges them into its own copy of the findings.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "loanwords.json"


@lru_cache(maxsize=1)
def loanword_entries() -> list:
    return json.loads(DATA.read_text(encoding="utf-8"))["words"]


def find_loanwords(text: str, extra=()) -> list:
    """Findings-shaped items (expression, type, count, positions) for each loanword in the text."""
    entries = list(loanword_entries()) + [
        {"word": word, "match": word, "means": "", "refined": []} for word in extra]
    items = []
    for entry in entries:
        spans = [[m.start(), m.end()] for m in re.finditer(
            r"(?<![가-힣])" + re.escape(entry["match"]), text)]
        if spans:
            items.append({"expression": entry["word"], "type": "loanword", "count": len(spans),
                          "positions": spans, "means": entry.get("means", ""),
                          "refined": list(entry.get("refined") or [])})
    return sorted(items, key=lambda item: item["positions"][0])


def add_loanwords(findings: dict, text: str, extra=()) -> dict:
    """A copy of the findings with the loanwords added; the original is not changed."""
    found = [item for item in find_loanwords(text, extra)
             if item["expression"] not in {i["expression"] for i in findings["items"]}]
    return {**findings, "items": sorted([*findings["items"], *found], key=lambda i: i["positions"][0])}
