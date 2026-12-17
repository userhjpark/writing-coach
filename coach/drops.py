"""빼 보기: leave an intensifier out of the rewrite box, and put it back.

Each removed word is replaced by an invisible marker (a zero-width character), so the spots can
be shown and the word can be restored exactly. The user decides; nothing is changed unasked.
"""
import re

# Only plain intensifiers: dropping slang is handled by suggestions, and dropping 것 같다 or
# 근데 can change the meaning.
MARKERS = {"진짜": "\u200b", "너무": "\u200c", "완전": "\u200d", "되게": "\u2060"}
ALL_MARKERS = "".join(MARKERS.values())


def drop_word(text: str, word: str) -> tuple:
    """Replace every standalone `word ` (followed by one space) with its marker."""
    # "Standalone" ignores the markers of other left-out words in front of it.
    return re.subn(rf"(?<![^\s{ALL_MARKERS}]){re.escape(word)} ", MARKERS[word], text)


def restore_word(text: str, word: str) -> str:
    return text.replace(MARKERS[word], word + " ")


def clean(text: str) -> str:
    return text.translate({ord(m): None for m in ALL_MARKERS})


def marked_view(text: str) -> tuple:
    """(text without markers, spans of the word now standing at each removed spot)."""
    out, spots = [], []
    for char in text:
        if char in ALL_MARKERS:
            spots.append(len(out))
        else:
            out.append(char)
    shown = "".join(out)
    spans = []
    for spot in dict.fromkeys(spots):
        found = re.match(r"\S+", shown[spot:])
        if found:
            spans.append([spot, spot + found.end()])
    return shown, spans
