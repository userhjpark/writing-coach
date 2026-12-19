"""Korean particles chosen by the last sound of a word (code, not guessing)."""


def _has_final(word: str) -> bool | None:
    """True/False for a Hangul syllable with/without a final consonant, None for anything else."""
    last = word[-1]
    if "가" <= last <= "힣":
        return (ord(last) - 0xAC00) % 28 != 0
    return None


def topic(word: str) -> str:
    """은/는: '감정은', '묘사는'."""
    final = _has_final(word)
    return f"{word} 표현은" if final is None else f"{word}{'은' if final else '는'}"


def subject(word: str) -> str:
    """이/가: '대박이', '진짜가'. A word that does not end in a Hangul syllable gets '표현' so no particle is guessed."""
    final = _has_final(word)
    return f"{word} 표현이" if final is None else f"{word}{'이' if final else '가'}"


def obj(word: str) -> str:
    """을/를: '진짜를', '대박을'. A word that does not end in a Hangul syllable gets '표현' so no particle is guessed."""
    final = _has_final(word)
    return f"{word} 표현을" if final is None else f"{word}{'을' if final else '를'}"
