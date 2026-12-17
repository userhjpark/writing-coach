"""Hints made by code alone, with no model call: very long sentences and parenthetical asides."""
import re

from coach.text_stats import count_eojeol

LIMIT = 25
SENTENCE = re.compile(r"[^.!?…\n]+")
ASIDE = re.compile(r"\(([^()\n]{1,60})\)")
HANGUL = re.compile(r"[가-힣]")
ASIDE_MESSAGE = "괄호 속 혼잣말을 문장으로 풀거나 빼 보면 어때요?"


def long_sentences(text: str, limit: int = LIMIT) -> list:
    hints = []
    for match in SENTENCE.finditer(text):
        sentence = match.group().strip()
        count = count_eojeol(sentence) if sentence else 0
        if count > limit:
            hints.append({"sentence": sentence, "eojeol": count,
                          "message": f"이 문장은 {count}어절이에요. 나눠 보면 어때요?"})
    return hints


def asides(text: str) -> list:
    """Parentheses with spoken words inside, not numbers or abbreviations like (3) or (KTX)."""
    return [{"text": m.group(), "start": m.start(), "end": m.end(), "message": ASIDE_MESSAGE}
            for m in ASIDE.finditer(text) if HANGUL.search(m.group(1))]
