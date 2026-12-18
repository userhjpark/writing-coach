"""My first draft and my rewrite side by side: which parts changed, as marks for coach.highlight."""
from coach.metrics.changes import changed_sentences


def change_marks(draft: str, revised: str) -> tuple:
    """(marks on the draft for the sentences that were replaced, marks on the rewrite for the new ones)."""
    changed = changed_sentences(draft, revised)
    left = [[draft.find(c["original"]), draft.find(c["original"]) + len(c["original"])]
            for c in changed if c["original"] and c["original"] in draft]
    right = [[c["start"], c["end"]] for c in changed]
    return left, right
