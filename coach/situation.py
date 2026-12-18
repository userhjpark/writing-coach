"""The situation I choose (일상 / 어른스럽게 / 멋드러지게) decides how suggestions are shown.

Options that fit the situation come first, the one at the same level before the lower ones, and
higher ones come last with a note. Nothing is hidden: I decide. Only the order and the note change.
"""
LEVELS = ["일상", "어른스럽게", "멋드러지게"]
OVER = "이 글엔 과할 수 있어요"
# What the page calls the levels. The internal names (and data/levels.md, used for R3) do not change.
UI_NAMES = {"멋드러지게": "문학처럼"}


def ui_level(level: str) -> str:
    return UI_NAMES.get(level, level)


def ui_text(text: str) -> str:
    """A text for the page with the internal level names swapped for the UI names."""
    for internal, shown in UI_NAMES.items():
        text = text.replace(internal, shown)
    return text


def order_options(options: list, situation) -> list:
    """[(option, too_high)] with the options that fit the situation first."""
    if situation not in LEVELS:
        return [(o, False) for o in sorted(options, key=lambda o: LEVELS.index(o["level"]))]
    want = LEVELS.index(situation)

    def key(option):
        rank = LEVELS.index(option["level"])
        return (rank > want, abs(want - rank))

    return [(o, LEVELS.index(o["level"]) > want) for o in sorted(options, key=key)]
