"""Which sentences of a revision differ from the draft. Spacing alone is not a change."""
import re
from difflib import SequenceMatcher

from coach.metrics.morph import kiwi


def _sentences(text: str) -> list:
    """(start, end) of each sentence; a line break always ends one."""
    spans = []
    for line in re.finditer(r"[^\n]+", text):
        if line.group().strip():
            spans += [(line.start() + s.start, line.start() + s.end)
                      for s in kiwi().split_into_sents(line.group())]
    return spans


def _key(text: str) -> str:
    return " ".join(text.split())


def changed_sentences(draft: str, revised: str) -> list:
    """Sentences of `revised` that are new or edited, each with the draft text it replaced."""
    before = [draft[s:e] for s, e in _sentences(draft)]
    spans = _sentences(revised)
    old = [_key(t) for t in before]
    new = [_key(revised[s:e]) for s, e in spans]
    changed = []
    for tag, i1, i2, j1, j2 in SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes():
        if tag not in {"replace", "insert"}:
            continue
        for j in range(j1, j2):
            if new[j] in old:  # only moved
                continue
            start, end = spans[j]
            changed.append({"sentence": revised[start:end].strip(), "start": start,
                            "end": start + len(revised[start:end].rstrip()),
                            "original": " ".join(before[i1:i2])})
    return changed
