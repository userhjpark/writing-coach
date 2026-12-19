"""The sentence on the start screen, made from my saved records (counted by code).

"지금까지 글 7편을 썼어요. 고쳐 쓴 글에서는 초고보다 '진짜'가 모두 6번 줄었어요."

What the number means: for every saved entry, the expression's count in the draft minus its count in the
rewrite of that same draft, added up over all entries. It is not the first entry against the latest one.
Only a real decrease is named.
"""

FRIENDLY = "아직 쓴 글이 없어요. 오늘 첫 글을 써 볼까요?"


def _subject(word: str) -> str:
    """'진짜'가 / '대박'이. Anything that does not end in a Hangul syllable gets '표현' so no particle is guessed."""
    last = word[-1]
    if "가" <= last <= "힣":
        return f"'{word}'{'이' if (ord(last) - 0xAC00) % 28 else '가'}"
    return f"'{word}' 표현이"


def start_line(entries: list) -> str:
    if not entries:
        return FRIENDLY
    gain = {}
    for entry in entries:
        for row in entry.get("counts") or []:
            gain[row["expression"]] = gain.get(row["expression"], 0) + row["before"] - row["after"]
    line = f"지금까지 글 {len(entries)}편을 썼어요."
    best = sorted((name for name, total in gain.items() if total > 0), key=lambda n: (-gain[n], n))
    if not best:
        return line
    return f"{line} 고쳐 쓴 글에서는 초고보다 {_subject(best[0])} 모두 {gain[best[0]]}번 줄었어요."
