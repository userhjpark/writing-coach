"""아직 남은 말: what the detector still finds in the CURRENT rewrite. Code only, no model call.

Words inside [ ] (expressions I put in from a suggestion) do not count: they are masked with spaces of the same length,
so every position still points at the right place in the text."""
import re

from coach.agent.levels import is_slang

INSERT = re.compile(r"\[[^\]]*\]")
DONE = "유행어와 말버릇을 모두 고쳤어요."


def mask_inserts(text: str) -> str:
    return INSERT.sub(lambda m: " " * len(m.group()), text)


def _name(item: dict) -> str:
    count = len(item["positions"])
    habit = item["type"] == "repetition" or (item["type"] == "slang" and not is_slang(item["expression"]))
    return f"{item['expression']} {count}번" if habit or count > 1 else item["expression"]


def line(items: list) -> str:
    """'아직 남은 말: 진짜 3번, 너무 1번, 개꿀' in the order the words stand in the text, or the all-done sentence."""
    if not items:
        return DONE
    ordered = sorted(items, key=lambda i: i["positions"][0])
    return "아직 남은 말: " + ", ".join(_name(i) for i in ordered)


def marks(items: list) -> list:
    """(start, end, type) of every remaining word, for the red underline."""
    return sorted((s, e, i["type"]) for i in items for s, e in i["positions"])
