"""Pull meanings and examples out of API responses without rewording anything."""
import html
import re

from coach.dictionary.headword import display_headword
from coach.metrics.morph import tokenize

SENSE_NO = re.compile(r"sense_no=(\d+)")


def _as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def parse_search(body: dict) -> list:
    """[(raw headword, target_code), ...] in the order the dictionary returned them."""
    found = []
    for item in _as_list(body.get("channel", {}).get("item")):
        for sense in _as_list(item.get("sense")):
            found.append((html.unescape(item["word"]), str(sense["target_code"])))
    return found


def _similar(sense: dict) -> list:
    """The 비슷한말 of the sense: [{'target_code', 'word'}]. Other relations (상위어, 방언) are not used."""
    found = []
    for relation in _as_list(sense.get("relation_info")):
        match = SENSE_NO.search(str(relation.get("link") or ""))
        if relation.get("type") == "비슷한말" and match:
            found.append({"target_code": match.group(1),
                          "word": display_headword(re.sub(r"\d+$", "", str(relation.get("word") or "")))})
    return found


def parse_view(body: dict) -> dict | None:
    """Definition and examples of one sense. Examples with a source are copyrighted: skipped."""
    items = _as_list(body.get("channel", {}).get("item"))
    if not items or "senseInfo" not in items[0]:
        return None
    sense = items[0]["senseInfo"]
    return {
        "word_raw": html.unescape(str((items[0].get("wordInfo") or {}).get("word") or "")),
        "similar": _similar(sense),
        "definition": html.unescape(sense["definition"]).strip(),
        "pos": sense.get("pos", ""),
        "examples": [
            html.unescape(e["example"]).strip()
            for e in _as_list(sense.get("example_info"))
            if not e.get("source")
        ],
    }


def display_example(example: str) -> str:
    return example.replace("{", "").replace("}", "")


def _is_sentence(example: str) -> bool:
    """Ends like a sentence (…키워 냈다.), not like a fragment (훌륭한 작품.)."""
    tokens = [t for t in tokenize(display_example(example)) if not t.tag.startswith("S")]
    return bool(tokens) and tokens[-1].tag == "EF"


def examples_for_display(examples: list) -> list:
    """Full sentences first, longest first; the rest keep the dictionary's order."""
    return sorted(examples, key=lambda e: (0, -len(e)) if _is_sentence(e) else (1, 0))
