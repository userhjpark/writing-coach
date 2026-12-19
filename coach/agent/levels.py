"""What may be suggested at each level, checked by code.

Suggestions replace a phrase (진짜 피곤했다), not a single word. data/levels.md is the
standard for the levels (also used for R3):
  일상        a plain, correct word or an everyday idiom, or just dropping the filler
  어른스럽게   a precise verb or adjective, or an everyday idiom
  멋드러지게   a less common or literary idiom, or a proverb
Code checks the kind of expression. How common or literary an idiom is, the model judges.
"""
import re

from coach.metrics.morph import base_tag, tokenize
from coach.metrics.overused import slang_expressions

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
# Only intensifiers can be left out safely. Dropping 근데 can break the connection.
DROPPABLE = {"진짜", "너무", "완전", "되게"}
# Dropping 것 같다 can change the meaning (없을 것 같았다 is not 없었다), so ask instead.
GUESS_QUESTION = "짐작이에요, 내 마음이에요? 내 마음이면 단정해서 써 봐도 돼요."
HINTED = DROPPABLE | {"것 같다"}
# These carry no content of their own, so no expression is searched for them.
FUNCTION_WORDS = {"근데", "것 같다", "뭔가", "그냥", "헐"}
# These strengthen what follows: the phrase runs up to the next verb or adjective.
MODIFIERS = {"진짜", "너무", "완전", "되게", "약간", "살짝"}
MAX_TARGETS = 3
# What each slang word tends to mean: search terms for the model, never shown to the user.
SLANG_MEANINGS = {
    "레전드": "압권, 일품", "대박": "굉장하다, 횡재", "개꿀": "횡재, 이득", "개이득": "횡재, 이득",
    "꿀잼": "흥미진진하다", "노잼": "따분하다", "현타": "허탈하다, 회의감", "킹받다": "약오르다, 부아",
    "멘붕": "아연실색, 당황하다", "존맛": "별미, 일품", "갑분싸": "썰렁하다", "갓생": "부지런하다, 알차다",
    "미쳤다": "압권, 놀랍다", "폼 미쳤다": "물이 오르다", "럭키비키": "다행, 행운", "억텐": "억지스럽다",
}
# Slang that is a verb or a rule, so "어떤 점이 ...였어요?" would not read as Korean.
NOT_NOUNS = {"킹받다", "미쳤다", "폼 미쳤다", "개- 강조"}


def is_slang(word: str) -> bool:
    return word in slang_expressions() and word not in FUNCTION_WORDS


def _words_in(phrase: str) -> set:
    """Base forms of the content words in the phrase (맛있어서 -> 맛있다)."""
    tokens = tokenize(phrase)
    forms = set()
    for i, t in enumerate(tokens):
        tag = base_tag(t.tag)
        if tag in {"VV", "VA"}:
            forms.add(t.form + "다")
        elif tag in {"NNG", "NNP", "XR", "MAG"}:
            forms.add(t.form)
            if i + 1 < len(tokens):
                after, next_tag = tokens[i + 1], base_tag(tokens[i + 1].tag)
                joined = after.start == t.start + t.len
                if next_tag in {"XSA", "XSV"} or (joined and next_tag in {"VV", "VA"}):
                    forms.add(t.form + after.form + "다")
    return forms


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


def _fits_grown_up(entry: dict, for_slang: bool) -> bool:
    if entry["kind"] == "idiom" or entry.get("insert_as"):  # insert_as: a noun entry that goes in as "녹초가 되다"
        return True
    if entry["kind"] != "word":
        return False
    # Slang often names a thing, so a noun such as 압권 or 일품 can replace it.
    return entry["headword"].endswith("다") or (for_slang and entry.get("pos") == "명사")


def check_option(entry: dict, level: str, phrase: str, draft: str, findings: dict) -> str | None:
    """Why this option is not allowed, or None."""
    # A repeated noun (친구) is detected but cannot be swapped for a verb, so it never makes a phrase.
    eligible = {**findings, "items": [i for i in findings["items"] if not (
        i["type"] == "repetition" and _is_plain_noun(i["expression"]))]}
    if not eligible["items"]:
        return "No expression was detected, so there is no phrase to replace."
    words = overused_in_phrase(phrase, draft, eligible)
    if not words:
        return ("'replaces' must be a phrase copied from the writing that contains an "
                "overused word together with the words it belongs to.")
    if not entry["examples"]:
        return "The dictionary has no example for this expression."
    if set(entry["variants"]) & _words_in(phrase):
        return "That word is already in the phrase."
    if level not in HIGHER:
        return None
    forms = set(entry["variants"])
    if forms & INTENSIFIERS:
        return "A plain intensifier is allowed only at 일상."
    for word in words:
        if forms & NEAR_SYNONYMS.get(word, set()):
            return "A near-synonym of the same word is not allowed above 일상."
    kinds = {i["expression"]: i["type"] for i in eligible["items"]}
    names_a_thing = any(is_slang(w) or kinds.get(w) == "loanword" for w in words)  # a noun may replace it
    if level == "어른스럽게" and not _fits_grown_up(entry, names_a_thing):
        return "어른스럽게 needs a verb or adjective (a word ending in 다), or an everyday idiom."
    if level == "멋드러지게" and entry["kind"] not in {"idiom", "proverb"}:
        return "멋드러지게 needs an idiom or proverb."
    return None


def usable_levels(entry: dict, for_slang: bool = False) -> list:
    """The levels an entry can be offered at, whatever the phrase."""
    if not entry["examples"]:
        return []
    levels = ["일상"]
    if not set(entry["variants"]) & INTENSIFIERS:
        if _fits_grown_up(entry, for_slang):
            levels.append("어른스럽게")
        if entry["kind"] in {"idiom", "proverb"}:
            levels.append("멋드러지게")
    return levels


def _belongs_to(previous: str) -> bool:
    """The word before an expression belongs to it only as its object (밤을) or a modifier
    (진짜). A subject, a time or a place (기간에, 시험은) does not."""
    tokens = tokenize(previous)
    if not tokens:
        return False
    return base_tag(tokens[-1].tag) == "JKO" or (len(tokens) == 1 and base_tag(tokens[0].tag) == "MAG")


def _phrase_around(draft: str, start: int, word: str, loanword: bool = False) -> str:
    """The words in the same sentence that the expression at `start` belongs to."""
    words = []  # (start, end) of each space-separated word in the sentence
    for sentence in re.finditer(r"[^.!?\n,]+", draft):
        if sentence.start() <= start < sentence.end():
            words = [(sentence.start() + m.start(), sentence.start() + m.end())
                     for m in re.finditer(r"\S+", sentence.group())]
    index = next((i for i, (s, e) in enumerate(words) if s <= start < e), None)
    if index is None:
        return ""
    first = last = index
    if word in MODIFIERS:
        while last + 1 < len(words) and last - index < 2:
            last += 1
            tags = {base_tag(t.tag) for t in tokenize(draft[words[last][0] : words[last][1]])}
            if tags & {"VA", "VV", "XSA", "XSV", "VCP"}:
                break
    elif loanword:  # the loanword is only a part of a word (디깅, 딥하): it runs on to the next word
        last = min(index + 1, len(words) - 1)
    elif word in FUNCTION_WORDS and word != "것 같다":
        last = min(index + 1, len(words) - 1)
    else:  # the expression is the predicate or a noun
        if index > 0 and _belongs_to(draft[words[index - 1][0] : words[index - 1][1]]):
            first = index - 1
        if word == "것 같다":
            last = min(index + 1, len(words) - 1)
    return draft[words[first][0] : words[last][1]]


def _is_plain_noun(word: str) -> bool:
    """A repeated noun (친구) cannot be swapped for a verb or adjective, so it gets no phrase."""
    tags = {base_tag(t.tag) for t in tokenize(word)}
    return bool(tags) and tags <= {"NNG", "NNP"}


def target_phrases(draft: str, findings: dict) -> list:
    """Up to three phrases worth a better expression: slang first, then intensifiers."""
    ranked = []
    for item in findings["items"]:
        word = item["expression"]
        if word in FUNCTION_WORDS or (item["type"] == "repetition" and _is_plain_noun(word)):
            continue
        rank = 0 if is_slang(word) or item["type"] == "loanword" else 1 if item["type"] == "slang" else 2
        start = item["positions"][0][0]
        ranked.append((rank, start, word, item["type"] == "loanword"))
    targets = []
    for _, start, word, loanword in sorted(ranked):
        phrase = _phrase_around(draft, start, word, loanword)
        if phrase and all(phrase != t["phrase"] for t in targets):
            targets.append({"word": word, "phrase": phrase, **({"kind": "loanword"} if loanword else {})})
    return targets[:MAX_TARGETS]


def hint_text(word: str) -> str:
    if word == "것 같다":
        return GUESS_QUESTION
    if is_slang(word):
        if word in NOT_NOUNS:
            return "어떤 점이 그랬어요?"
        return "어떤 점이 그렇게 느껴졌어요?"  # plain words: a question never quotes slang back
    return f"일상: ‘{word}’ 빼도 뜻이 통하는지 읽어 보세요."


def drop_options(phrases: list, draft: str, findings: dict) -> list:
    """Hints made by code: a question for slang that got no expression, the intensifiers
    to try leaving out, and each 것 같다 to think about.

    `phrases` are the ones with suggestions. Other such words get the hint on their own phrase.
    """
    drops, covered = [], set()
    for phrase in phrases:
        for word in overused_in_phrase(phrase, draft, findings):
            covered.add(word)
            drop = {"word": word, "phrase": phrase}
            if word in HINTED and drop not in drops:
                drops.append(drop)
    for item in findings["items"]:
        word = item["expression"]
        if (word in HINTED or is_slang(word)) and word not in covered:
            phrase = _phrase_around(draft, item["positions"][0][0], word)
            drops.append({"word": word, "phrase": phrase})
    # Within a phrase, the slang comes before the intensifier.
    return sorted(drops, key=lambda d: (draft.find(d["phrase"]), not is_slang(d["word"])))
