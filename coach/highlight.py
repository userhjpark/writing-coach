"""Mark spans of a text with <mark>, with the text itself HTML-escaped."""
import html


def highlight(text, items):
    spans = sorted((s, e, i["type"]) for i in items for s, e in i["positions"])
    out, last = [], 0
    for start, end, kind in spans:
        if start < last:
            continue
        color = "#ffe08a" if kind == "slang" else "#bfe3ff"
        out.append(html.escape(text[last:start]))
        out.append(f'<mark style="background:{color}">{html.escape(text[start:end])}</mark>')
        last = end
    out.append(html.escape(text[last:]))
    return f'<div style="white-space:pre-wrap">{"".join(out)}</div>'
