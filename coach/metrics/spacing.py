"""Spacing hints made by code with kiwipiepy: 하고싶지만 -> 하고 싶지만. No model call.

kiwipiepy's spacer is noisy on its own (it splits 밤새서 and 순수체급으로, and 5시간이라도), so a word
is hinted only when it holds a bound noun (때문, 번, 것) or an auxiliary verb (싶), which are the
usual missing spaces, and it is short enough for the suggestion to be readable. The text is never
changed; the user decides.
"""
from coach.metrics.morph import base_tag, kiwi, tokenize

MAX_HINTS = 3
MAX_LENGTH = 10  # a longer unspaced run (chat text) gets a messy suggestion, so it is left alone
SPACING_TAGS = {"NNB", "VX"}


def _pieces(line: str) -> list:
    """[(original eojeol, the same eojeol as kiwi would space it)]. Spaces are only added."""
    spaced = kiwi().space(line)
    pairs, at = [], 0
    for word in line.split():
        piece = ""
        while len(piece.replace(" ", "")) < len(word) and at < len(spaced):
            piece += spaced[at]
            at += 1
        pairs.append((word, piece.strip()))
        while at < len(spaced) and spaced[at] == " ":
            at += 1
    return pairs


def spacing_hints(text: str) -> list:
    hints, seen = [], set()
    for line in text.splitlines():
        if not line.strip():
            continue
        for original, spaced in _pieces(line):
            if (" " not in spaced or original in seen or len(original) > MAX_LENGTH
                    or spaced.replace(" ", "") != original):
                continue
            if SPACING_TAGS & {base_tag(t.tag) for t in tokenize(original)}:
                seen.add(original)
                hints.append({"original": original, "spaced": spaced,
                              "message": f"‘{original}’ → ‘{spaced}’: 띄어 쓰면 읽기 쉬워요."})
    return hints[:MAX_HINTS]
