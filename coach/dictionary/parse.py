"""Pull meanings and examples out of API responses without rewording anything."""
import html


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
        "examples": [
            html.unescape(e["example"]).strip()
            for e in _as_list(sense.get("example_info"))
            if not e.get("source")
        ],
    }


def display_example(example: str) -> str:
    return example.replace("{", "").replace("}", "")
