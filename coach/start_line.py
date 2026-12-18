"""The one small line on the start screen, made from my saved records (counted by code)."""


def start_line(entries: list):
    """"쓴 글 8편, '너무' 3번 줄었어요": how many drafts, and the expression that went down the most
    between my drafts and my rewrites in total. Only a real decrease is named."""
    if not entries:
        return None
    gain = {}
    for entry in entries:
        for row in entry.get("counts") or []:
            gain[row["expression"]] = gain.get(row["expression"], 0) + row["before"] - row["after"]
    line = f"쓴 글 {len(entries)}편"
    best = sorted((name for name, total in gain.items() if total > 0), key=lambda n: (-gain[n], n))
    return f"{line}, '{best[0]}' {gain[best[0]]}번 줄었어요" if best else line
