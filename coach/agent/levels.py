"""What may be suggested at each level, checked by code.

Suggestions replace a phrase (진짜 피곤했다), not a single word. data/levels.md is the
standard for the levels (also used for R3):
  일상        a plain, correct word or an everyday idiom, or just dropping the filler
  어른스럽게   a precise verb or adjective, or an everyday idiom
  멋드러지게   a less common or literary idiom, or a proverb
Code checks the kind of expression. How common or literary an idiom is, the model judges.
"""
from coach.metrics.morph import base_tag, tokenize

HIGHER = {"어른스럽게", "멋드러지게"}
INTENSIFIERS = {
    "정말", "정말로", "참", "참말", "참으로", "진정", "실로", "매우", "아주", "몹시", "무척", "대단히",
    "굉장히", "상당히", "꽤", "퍽", "심히", "지극히", "훨씬", "엄청", "너무나", "되게", "진짜로",
}
# Words that say the same thing as the overused one, so they are no step up.
NEAR_SYNONYMS = {
    "진짜": {"참되다", "진실하다", "진실되다", "참답다"},
    "너무": {"너무하다", "지나치다"},
    "근데": {"그런데", "그러나", "하지만", "그렇지만", "한데", "그런데도"},
    "것 같다": {"듯하다", "듯싶다", "같다", "성싶다", "법하다"},
    "그냥": {"그저", "그대로"},
    "약간": {"조금", "다소", "살짝"},
    "살짝": {"조금", "다소", "약간"},
    "완전": {"완전히", "완전하다", "아주"},
}
# Fillers that a sentence usually survives without.
DROPPABLE = {"진짜", "너무", "약간", "뭔가", "그냥", "살짝", "완전", "되게"}


def _spans(text: str, part: str):
    start = text.find(part)
    while part and start != -1:
        yield start, start + len(part)
        start = text.find(part, start + 1)


def _has_other_word(phrase: str, inside: list) -> bool:
    """Is there a content word in the phrase besides the overused one?"""
    for t in tokenize(phrase):
        tag = base_tag(t.tag)
        if tag in {"NNB", "NP", "NR"} or tag[:1] not in {"N", "V", "X", "M"}:
            continue
        if all(t.start >= e or t.start + t.len <= s for s, e in inside):
            return True
    return False


def overused_in_phrase(phrase: str, draft: str, findings: dict) -> list:
    """The overused expressions inside `phrase`; empty unless it is a real phrase of the draft."""
    for start, end in _spans(draft, phrase):
        hits = [(item["expression"], s - start, e - start)
                for item in findings["items"] for s, e in item["positions"]
                if start <= s and e <= end]
        if hits and _has_other_word(phrase, [(s, e) for _, s, e in hits]):
            return [name for name, _, _ in hits]
    return []


def _fits_grown_up(entry: dict) -> bool:
    return entry["kind"] == "idiom" or (
        entry["kind"] == "word" and entry["headword"].endswith("다"))


def check_option(entry: dict, level: str, phrase: str, draft: str, findings: dict) -> str | None:
    """Why this option is not allowed, or None."""
    if findings["items"]:
        words = overused_in_phrase(phrase, draft, findings)
        if not words:
            return ("'replaces' must be a phrase copied from the writing that contains an "
                    "overused word together with the words it belongs to.")
    elif not phrase or phrase not in draft:
        return "'replaces' must be a phrase copied from the writing."
    else:
        words = []
    if not entry["examples"]:
        return "The dictionary has no example for this expression."
    if level not in HIGHER:
        return None
    forms = set(entry["variants"])
    if forms & INTENSIFIERS:
        return "A plain intensifier is allowed only at 일상."
    for word in words:
        if forms & NEAR_SYNONYMS.get(word, set()):
            return "A near-synonym of the same word is not allowed above 일상."
    if level == "어른스럽게" and not _fits_grown_up(entry):
        return "어른스럽게 needs a verb or adjective (a word ending in 다), or an everyday idiom."
    if level == "멋드러지게" and entry["kind"] not in {"idiom", "proverb"}:
        return "멋드러지게 needs an idiom or proverb."
    return None


def usable_levels(entry: dict) -> list:
    """The levels an entry can be offered at, whatever the phrase."""
    if not entry["examples"]:
        return []
    levels = ["일상"]
    if not set(entry["variants"]) & INTENSIFIERS:
        if _fits_grown_up(entry):
            levels.append("어른스럽게")
        if entry["kind"] in {"idiom", "proverb"}:
            levels.append("멋드러지게")
    return levels


def drop_options(phrases: list, draft: str, findings: dict) -> list:
    """For 일상: the filler in each phrase that could simply be left out."""
    drops = []
    for phrase in phrases:
        for word in overused_in_phrase(phrase, draft, findings):
            drop = {"word": word, "phrase": phrase}
            if word in DROPPABLE and drop not in drops:
                drops.append(drop)
    return drops
