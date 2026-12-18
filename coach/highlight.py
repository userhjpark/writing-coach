"""Mark spans of a text with <mark>, with the text itself HTML-escaped."""
import html


def highlight(text, items):
    spans = sorted((s, e, i["type"]) for i in items for s, e in i["positions"])
    out, last = [], 0
    for start, end, kind in spans:
        if start < last:
            continue
        color = {"slang": "#ffe08a", "loanword": "#e6d7ff"}.get(kind, "#bfe3ff")
        out.append(html.escape(text[last:start]))
        out.append(f'<mark style="background:{color}">{html.escape(text[start:end])}</mark>')
        last = end
    out.append(html.escape(text[last:]))
    return f'<div style="white-space:pre-wrap">{"".join(out)}</div>'


INSERTED_COLOR = "#c9efc9"  # green: a word I put in from a suggestion (yellow means a changed sentence)
GAP = ('<span title="뺀 자리" style="color:#d9822b;font-size:0.7em;vertical-align:super;'
       'margin:0 1px">▾</span>')


def edit_view(text, inserted, gaps):
    """The rewrite box's text with a small marker where I left a word out (the next word is not
    marked) and a green mark on each inserted [expression]."""
    events = sorted([(s, 0, e) for s, e in inserted] + [(g, 1, g) for g in gaps])
    out, last = [], 0
    for start, kind, end in events:
        if start < last:
            continue
        out.append(html.escape(text[last:start]))
        if kind == 1:
            out.append(GAP)
            last = start
        else:
            out.append(f'<mark style="background:{INSERTED_COLOR}">{html.escape(text[start:end])}</mark>')
            last = end
    out.append(html.escape(text[last:]))
    return f'<div style="white-space:pre-wrap">{"".join(out)}</div>'
