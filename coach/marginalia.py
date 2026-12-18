"""A teacher's marks: small numbers in my text, matching numbered notes below it."""
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩"


def label(number: int) -> str:
    return CIRCLED[number - 1] if 1 <= number <= len(CIRCLED) else f"({number})"


def number_phrases(draft: str, phrases) -> list:
    """[{phrase, number, label, end}] in the order the phrases stand in the draft; each once.
    A phrase that is not in the draft gets no number."""
    found = {}
    for phrase in phrases:
        at = draft.find(phrase)
        if phrase and at >= 0 and phrase not in found:
            found[phrase] = at
    rows = []
    for number, (phrase, at) in enumerate(sorted(found.items(), key=lambda kv: kv[1]), 1):
        rows.append({"phrase": phrase, "number": number, "label": label(number), "end": at + len(phrase)})
    return rows
