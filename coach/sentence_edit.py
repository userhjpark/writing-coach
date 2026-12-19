"""Editing one judged sentence: the same sentence is changed in the full rewrite, nothing else."""
import re


def replace_sentence(text: str, old: str, new: str, near: int = 0):
    """`text` with the occurrence of `old` nearest to `near` replaced by `new`; None if it is not there."""
    spots = [m.start() for m in re.finditer(re.escape(old), text)]
    if not spots:
        return None
    at = min(spots, key=lambda spot: abs(spot - near))
    return text[:at] + new + text[at + len(old):]


def refresh_positions(sentences: list, revised: str) -> list:
    """The sentences with start/end found again in the (edited) rewrite, in order."""
    fixed, cursor = [], 0
    for item in sentences:
        at = revised.find(item["sentence"], cursor)
        if at < 0:
            at = revised.find(item["sentence"])
        if at < 0:
            fixed.append(item)
            continue
        fixed.append({**item, "start": at, "end": at + len(item["sentence"])})
        cursor = at + len(item["sentence"])
    return fixed


def current_sentence(box: str, draft: str, item: dict, judged_texts) -> dict | None:
    """The sentence a card stands for, as it stands in the rewrite box NOW: {"sentence", "start", "original"}, or None.

    If the card's own sentence is still in the box, it is that. If I edited the box itself, it is the changed sentence
    nearest to the card's place that no other card holds. (The small edit box may still hold the old sentence.)"""
    from coach.metrics.changes import changed_sentences  # local import: this module is imported by the page early
    if item["sentence"] in box:
        return {"sentence": item["sentence"], "start": item["start"], "original": item["original"]}
    others = set(judged_texts) - {item["sentence"]}
    found = [c for c in changed_sentences(draft, box) if c["sentence"] not in others]
    if not found:
        return None
    return min(found, key=lambda c: abs(c["start"] - item["start"]))
