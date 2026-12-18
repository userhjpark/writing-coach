"""넣어 보기: what the rewrite box gets when I try a suggested expression.

Only the predicate (the last word of the phrase) is replaced by [expression]. The object and the
adverbs in front of it stay, because the suggestion is for the predicate. The one exception is an
overused intensifier (진짜, 너무 ...): it is the reason the phrase was flagged, so it may be dropped.
"""
from coach.agent.levels import DROPPABLE, INTENSIFIERS, MODIFIERS

INTENSIFYING = DROPPABLE | INTENSIFIERS | MODIFIERS


def droppable_words(findings: dict) -> set:
    """Intensifiers that are flagged as overused in this draft."""
    return {item["expression"] for item in findings["items"]} & INTENSIFYING


def replace_predicate(phrase: str, headword: str, droppable: set) -> tuple:
    """(the text that stands in for `phrase`, the [headword] token inside it)."""
    words = phrase.split(" ")
    kept = [word for word in words[:-1] if word not in (droppable & INTENSIFYING)]
    token = f"[{headword}]"
    return " ".join([*kept, token]), token
