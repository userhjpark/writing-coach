"""Headword notation: '-' and '^' are removed; (x) is optional; [x] can replace the word before it."""
import itertools
import re

BRACKET = re.compile(r"([^\s\[\]]+)\[([^\]]+)\]")
OPTIONAL = re.compile(r"\(([^)]*)\)")


def _clean(raw: str) -> str:
    return " ".join(raw.replace("-", "").replace("^", "").split())


def display_headword(raw: str) -> str:
    """The form shown on screen: keep (x), drop [x]."""
    return _clean(OPTIONAL.sub(r"\1", re.sub(r"\[[^\]]*\]", "", raw)))


def variants(raw: str) -> list:
    """Every form that should be treated as this expression."""
    parts, last = [], 0
    for m in BRACKET.finditer(raw):
        parts.append([raw[last : m.start()]])
        parts.append([m.group(1), *re.split(r"\s*[/,]\s*", m.group(2))])
        last = m.end()
    parts.append([raw[last:]])

    forms = []
    for combo in itertools.product(*parts):
        text = "".join(combo)
        pieces = OPTIONAL.split(text)  # odd indexes are the optional parts
        choices = [[p, ""] if i % 2 else [p] for i, p in enumerate(pieces)]
        for choice in itertools.product(*choices):
            form = _clean("".join(choice))
            if form not in forms:
                forms.append(form)
    return forms
