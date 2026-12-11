"""Block model text that writes sentences for the user.

A heuristic: it catches offered sentences, new quotations, and close rephrasings of the
user's own sentences. It cannot catch every rewrite, so the decision log should be checked.
"""
import re

from coach.metrics.morph import base_tag, tokenize

OFFERS = re.compile(
    r"이렇게\s*(써|쓰|바꿔|바꾸|고쳐|고치)|다음과\s*같이|예를\s*들(면|어)|예\s*:|고치면|"
    r"바꿔\s*쓰면|고\s*써\s*보|라고\s*(써|쓰|하면|해\s*보)|다고\s*(써|쓰|하면)|→|->"
)
QUOTED = re.compile(r"[\"'“‘「『]([^\"'“”‘’「」『』]+)[\"'”’」』]")
QUESTION_WORDS = re.compile(r"무엇|무슨|어떤|어떻|어땠|어때|왜|누구|누가|언제|어디|어느|뭐|뭘|얼마|몇")
MAX_LENGTH = 150


def _words(sentence: str) -> set:
    return {t.form for t in tokenize(sentence)
            if base_tag(t.tag) in {"NNG", "NNP", "XR", "VV", "VA", "MAG"}}


def _sentences(text: str) -> list:
    return [s.strip() for s in re.split(r"(?<=[.!?。])\s+|\n+", text) if s.strip()]


def _normalized(text: str) -> str:
    """Letters and digits only, so spacing and punctuation do not matter."""
    return re.sub(r"[\W_]+", "", text)


def _rephrases(sentence: str, draft: str) -> bool:
    mine = _words(sentence)
    for original in _sentences(draft):
        theirs = _words(original)
        shared = mine & theirs
        if len(shared) >= 3 and len(shared) / len(theirs) >= 0.6 and sentence not in draft:
            return True
    return False


def check_message(text: str, draft: str, allowed=()) -> str | None:
    """Return why the text is rejected, or None if it may be shown."""
    if len(text) > MAX_LENGTH * 2:
        return "The text is too long for feedback."
    if OFFERS.search(text):
        return "The text offers wording for the user."
    for quoted in QUOTED.findall(text):
        # A changed, added, or removed word still fails: only spacing and punctuation may differ.
        if (len(quoted.split()) >= 3 and _normalized(quoted) not in _normalized(draft)
                and quoted not in allowed):
            return "The text quotes a sentence the user did not write."
    for sentence in _sentences(text):
        asks = sentence.endswith("?") and QUESTION_WORDS.search(sentence)
        if not asks and _rephrases(sentence, draft):
            return "The text rephrases the user's sentence."
    return None


def check_question(question: str, draft: str) -> str | None:
    question = question.strip()
    if not question.endswith("?") or len(_sentences(question)) != 1 or question.count("?") != 1:
        return "It must be exactly one question ending in '?'."
    if len(question) > MAX_LENGTH:
        return "The question is too long."
    return check_message(question, draft)
