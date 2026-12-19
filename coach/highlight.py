"""Marks on a text, with the text itself HTML-escaped.

A red pen underlines slang and repeats (wavy) and loanwords (dotted); a pencil-yellow highlight shows
a changed sentence; green shows a word I put in from a suggestion; a small red caret shows where I
left a word out; small red numbers point to the notes below. Colours come from coach/theme.py."""
import html

from coach.theme import PALETTE

PEN = f"var(--pen,{PALETTE['red']})"
INSERTED_COLOR = PALETTE["green"]  # a word I put in from a suggestion
CHANGED = f"background:{PALETTE['highlighter']};color:{PALETTE['ink']};padding:0 2px"
INSERTED = f"background:{INSERTED_COLOR};color:{PALETTE['ink']};padding:0 2px"
CARET = (f'<span title="뺀 자리" style="color:{PEN};font-family:\'Gowun Dodum\',sans-serif;'
         f'font-size:.85em;vertical-align:text-top;margin:0 1px">\u2227</span>')
GAP = CARET


def _underline(style: str) -> str:
    return (f"background:none;color:inherit;text-decoration:underline {style} {PEN};"
            "text-decoration-thickness:1.5px;text-underline-offset:5px")


STYLES = {"slang": _underline("wavy"), "repetition": _underline("wavy"), "loanword": _underline("dotted"),
          "changed": CHANGED}


def _number(label: str) -> str:
    return (f'<sup style="color:{PEN};font-family:\'Gowun Dodum\',sans-serif;font-size:.72em;'
            f'margin:0 2px 0 1px">{html.escape(label)}</sup>')


def highlight(text, items, notes=()):
    """`items`: [{"type", "positions"}]; `notes`: [(position, "①")] shown after that position."""
    marks = sorted((s, e, i["type"]) for i in items for s, e in i["positions"])
    notes = sorted(notes)
    out, state = [], {"cursor": 0, "next": 0}

    def flush(upto):  # plain text up to `upto`, with the numbers that stand on the way
        while state["next"] < len(notes) and notes[state["next"]][0] <= upto:
            at = max(notes[state["next"]][0], state["cursor"])
            out.append(html.escape(text[state["cursor"]:at]))
            out.append(_number(notes[state["next"]][1]))
            state["cursor"], state["next"] = at, state["next"] + 1
        out.append(html.escape(text[state["cursor"]:upto]))
        state["cursor"] = upto

    for start, end, kind in marks:
        if start < state["cursor"]:
            continue
        flush(start)
        out.append(f'<mark style="{STYLES.get(kind, STYLES["repetition"])}">{html.escape(text[start:end])}</mark>')
        state["cursor"] = end
        while state["next"] < len(notes) and notes[state["next"]][0] <= end:  # a number inside a mark goes after it
            out.append(_number(notes[state["next"]][1]))
            state["next"] += 1
    flush(len(text))
    return f'<div style="white-space:pre-wrap;font-family:\'Gowun Batang\',serif">{"".join(out)}</div>'


def edit_view(text, inserted, gaps, marks=()):
    """The rewrite box's text with a small red caret where I left a word out (the next word is not
    marked), a green mark on each inserted [expression], and the red pen under what is still left
    (`marks`: [(start, end, type)])."""
    events = sorted([(s, 0, e, "") for s, e in inserted] + [(g, 1, g, "") for g in gaps]
                    + [(s, 2, e, kind) for s, e, kind in marks])
    out, last = [], 0
    for start, kind, end, label in events:
        if start < last:
            continue
        out.append(html.escape(text[last:start]))
        if kind == 1:
            out.append(CARET)
            last = start
        elif kind == 2:
            out.append(f'<mark style="{STYLES.get(label, STYLES["repetition"])}">{html.escape(text[start:end])}</mark>')
            last = end
        else:
            out.append(f'<mark style="{INSERTED}">{html.escape(text[start:end])}</mark>')
            last = end
    out.append(html.escape(text[last:]))
    return f'<div style="white-space:pre-wrap;font-family:\'Gowun Batang\',serif">{"".join(out)}</div>'
