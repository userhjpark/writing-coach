"""Block model text that writes sentences for the user.

A heuristic: it catches offered sentences, new quotations, and close rephrasings of the
user's own sentences. It cannot catch every rewrite, so the decision log should be checked.
"""
import re

from coach.metrics.morph import base_tag, tokenize
from coach.metrics.overused import slang_expressions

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


def slang_in(text: str, extra=()) -> list:
    """The slang (대박, 개꿀, 레전드 …) that `text` repeats, in the order it appears. A question must never quote
    slang back: it asks in plain words. `extra` adds words the code found in the writing. One-letter entries are
    skipped (찐 is also the start of 찐빵), and a word only counts where it starts a word."""
    forms = {e for e in [*slang_expressions(), *extra] if len(e.strip()) >= 2 and re.fullmatch(r"[가-힣 ]+", e.strip())}
    found = []
    for form in forms:
        match = re.search(r"(?<![가-힣])" + re.escape(form.strip()), text)
        if match:
            found.append((match.start(), form.strip()))
    return [form for _, form in sorted(found)]


def check_question(question: str, draft: str) -> str | None:
    question = question.strip()
    if not question.endswith("?") or len(_sentences(question)) != 1 or question.count("?") != 1:
        return "It must be exactly one question ending in '?'."
    if len(question) > MAX_LENGTH:
        return "The question is too long."
    return check_message(question, draft)


MAX_PART_WORDS = 3
MAX_ALTERNATIVE_LENGTH = 40
MAX_SHARED_WORDS = 2  # a frame may hold a couple of the user's words, not their sentence
MAX_EXAMPLE_LENGTH = 150


def check_part(part: str, sentence: str) -> str | None:
    """The quoted part must be a few of the user's own words, exactly as they are in the sentence."""
    part = part.strip()
    if not part:
        return "No part was given."
    if len(part.split()) > MAX_PART_WORDS:
        return "The part is longer than three words."
    if _normalized(part) not in _normalized(sentence):
        return "The part is not in the sentence."
    return None


def check_alternative(item, written: str) -> str | None:
    """One way to phrase the awkward part: a short frame with … where the user's words go,
    and when to use it. It is not a sentence for the user, so it may not copy their sentence."""
    if not isinstance(item, dict):
        return "The alternative is not a pattern with a 'when'."
    pattern, when = str(item.get("pattern") or "").strip(), str(item.get("when") or "").strip()
    if not pattern or not when:
        return "An alternative needs a pattern and when to use it."
    if len(pattern) > MAX_ALTERNATIVE_LENGTH or len(when) > MAX_ALTERNATIVE_LENGTH:
        return "The alternative is too long to be a frame."
    if "…" not in pattern and "..." not in pattern:
        return "The pattern has no … where the user's words go, so it may be a whole sentence."
    if len(_words(pattern) & _words(written)) > MAX_SHARED_WORDS:
        return "The pattern copies too many of the user's own words."
    if check_message(when, written):
        return "The 'when' text writes wording for the user."
    return None


def check_example(example: str, sentence: str) -> str | None:
    """The example sentence shown only on request: one statement, not the user's sentence again.

    It may use the user's topic and words. It is never put into the user's text by the coach;
    the page shows it and the user decides.
    """
    example = example.strip()
    if not example:
        return "No example was given."
    if len(example) > MAX_EXAMPLE_LENGTH:
        return "The example is too long."
    if "?" in example or len(_sentences(example)) != 1:
        return "The example must be one statement."
    if _normalized(example) == _normalized(sentence):
        return "The example is the user's own sentence."
    return None


MAX_PROPOSAL_WORDS = 4
MAX_PROPOSAL_LENGTH = 25


def check_proposal(expression: str, phrase: str, draft: str) -> str | None:
    """An AI proposal (not from the dictionary) must be a short fragment, never a sentence and
    never a rewrite of the user's phrase."""
    expression = str(expression or "").strip()
    if not expression:
        return "No expression was given."
    if len(expression) > MAX_PROPOSAL_LENGTH or len(expression.split()) > MAX_PROPOSAL_WORDS:
        return "The proposal is too long to be a fragment."
    if re.search(r"[.!?。]", expression):
        return "The proposal is a sentence, not a fragment."
    if _normalized(phrase) in _normalized(expression):
        return "The proposal contains the user's phrase."
    if OFFERS.search(expression):
        return "The proposal offers wording for the user."
    if len(_words(expression) & _words(draft)) > MAX_SHARED_WORDS:
        return "The proposal copies too many of the user's own words."
    return None
