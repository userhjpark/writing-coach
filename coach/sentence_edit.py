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
