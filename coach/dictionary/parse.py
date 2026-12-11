"""Pull meanings and examples out of API responses without rewording anything."""
import html

from coach.metrics.morph import tokenize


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


def parse_view(body: dict) -> dict | None:
    """Definition and examples of one sense. Examples with a source are copyrighted: skipped."""
    items = _as_list(body.get("channel", {}).get("item"))
    if not items or "senseInfo" not in items[0]:
        return None
    sense = items[0]["senseInfo"]
    return {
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
