"""넣어 보기: what the rewrite box gets when I try a suggested expression.

Only the predicate (the last word of the phrase) is replaced by [expression]. The object and the
adverbs in front of it stay, because the suggestion is for the predicate. The one exception is an
overused intensifier (진짜, 너무 ...): it is the reason the phrase was flagged, so it may be dropped.

The word is looked up by its stem in whatever text is in the box now, in any conjugation (피곤했다, 피곤해서,
피곤한 ...), because I may have rewritten around it. It is replaced with the suggestion in the same tense and
ending: 피곤했다 -> [기진맥진했다], 피곤해서 -> [기진맥진해서]. A suggestion that is not a verb or adjective
(a proverb, for example) goes in as it is. If the word is really gone there is nothing to replace.
"""
import re
from dataclasses import dataclass

from coach.agent.levels import DROPPABLE, INTENSIFIERS, MODIFIERS
from coach.metrics.morph import base_tag, kiwi, tokenize

INTENSIFYING = DROPPABLE | INTENSIFIERS | MODIFIERS


def droppable_words(findings: dict) -> set:
    """Intensifiers that are flagged as overused in this draft."""
    return {item["expression"] for item in findings["items"]} & INTENSIFYING


def replace_predicate(phrase: str, headword: str, droppable: set) -> tuple:
    """(the text that stands in for `phrase`, the [headword] token inside it)."""
    words = phrase.split(" ")
    kept = [word for word in words[:-1] if word not in (droppable & INTENSIFYING)]
    token = f"[{headword}]"
    return " ".join([*kept, token]), token


ENDINGS = {"EP", "EF", "EC", "ETN", "ETM"}
SUFFIXES = {"XSA", "XSV", "VCP", "VCN"}  # 피곤+하, 기진맥진+하, 하루+이
PREDICATES = {"VV", "VA", "VX"}


@dataclass(frozen=True)
class Insertion:
    text: str       # the new text for the box
    original: str   # my words that were replaced (to put back)
    standing: str   # what stands there now
    token: str      # the [bracketed] suggestion inside `standing`


def _cls(tag: str) -> str:
    """The same word is a common noun (NNG) in one sentence and a proper noun (NNP) in another: one class."""
    tag = base_tag(tag)
    return "N" if tag in {"NNG", "NNP", "NNB", "NR"} else tag


def _split(tokens: list):
    """(stem key, ending tokens) of a word that is a verb or adjective, else None."""
    i = len(tokens)
    while i and base_tag(tokens[i - 1].tag) in ENDINGS:
        i -= 1
    if i == 0 or i == len(tokens):
        return None
    last = base_tag(tokens[i - 1].tag)
    stem = tokens[i - 2:i] if last in SUFFIXES and i >= 2 else tokens[i - 1:i] if last in PREDICATES else None
    if not stem:
        return None
    return tuple((t.form, _cls(t.tag)) for t in stem), tokens[i:]


NOUNS = {"NNG", "NNP", "NNB", "NR", "XR"}


def _inflect(headword: str, endings: list, copula: bool = False):
    """The headword with my word's endings, or None if it cannot be joined.
    A verb or adjective takes them directly (기진맥진하다 + 었다 -> 기진맥진했다); a noun takes the copula first
    (압권 + 었다 -> 압권이었다, 최고 -> 최고였다). A 되다 idiom is written out (녹초가 되다 + 었다 -> 녹초가 되었다)."""
    head = tokenize(headword)
    ends = [(t.form, t.tag) for t in endings]
    if len(head) >= 2 and head[-1].form == "다" and base_tag(head[-1].tag) == "EF":
        base = [(t.form, t.tag) for t in head[:-1]]
        if base_tag(base[-1][1]) not in PREDICATES | SUFFIXES:
            return None
    elif head and all(base_tag(t.tag) in NOUNS for t in head):  # a noun: it needs the copula 이다
        base = [(headword, "NNG"), ("이", "VCP")]  # the whole headword is one noun (녹초, not 녹 + 초)
    else:
        return None
    try:
        joined = kiwi().join(base + ends)
    except Exception:  # an odd ending: fall back to the dictionary form
        return None
    if base[-1][0] == "되" and base[-1][1].startswith("V"):  # 됐다 -> 되었다, 돼서 -> 되어서
        joined = joined.replace("됐", "되었").replace("돼", "되어")
    return joined


def _occurrences(text: str, key: tuple) -> list:
    """[(start, end, ending tokens)] for every word in `text` whose stem is `key`, in any conjugation."""
    tokens, found = tokenize(text), []
    for i in range(len(tokens) - len(key) + 1):
        if tuple((t.form, _cls(t.tag)) for t in tokens[i:i + len(key)]) != key:
            continue
        start = tokens[i].start
        if start and text[start - 1].isalnum():  # in the middle of another word
            continue
        j = i + len(key)
        while j < len(tokens) and base_tag(tokens[j].tag) in ENDINGS:
            j += 1
        if j == i + len(key):
            continue
        end = max(t.start + t.len for t in tokens[i:j])
        found.append((start, end, tokens[i + len(key):j]))
    return found


def insert_headword(text: str, phrase: str, headword: str, droppable: set, near: int = 0):
    """Put [headword] in `text` for the predicate of `phrase`. An Insertion, or None if the word is gone."""
    words = phrase.split(" ")
    parsed = _split(tokenize(words[-1]))

    def token_for(endings):
        inflected = _inflect(headword, endings) if endings else None
        return f"[{inflected or headword}]"

    if phrase in text:  # my phrase is still whole: the old way, an overused intensifier in front may go
        token = token_for(parsed[1] if parsed else None)
        kept = [w for w in words[:-1] if w not in (droppable & INTENSIFYING)]
        standing = " ".join([*kept, token])
        return Insertion(text.replace(phrase, standing, 1), phrase, standing, token)
    if parsed:  # I rewrote around it: find just the word, in any conjugation
        found = _occurrences(text, parsed[0])
        if not found:
            return None
        start, end, endings = min(found, key=lambda f: abs(f[0] - near))
    else:  # not a verb or adjective: look for the word as it is
        spots = [m.start() for m in re.finditer(re.escape(words[-1]), text)] if words[-1] else []
        if not spots:
            return None
        start = min(spots, key=lambda x: abs(x - near))
        end, endings = start + len(words[-1]), None
    token = token_for(endings)
    return Insertion(text[:start] + token + text[end:], text[start:end], token, token)


def not_found_text(phrase: str) -> str:
    """Kind words for the toast when the word being replaced is no longer in my text."""
    return f"고쳐 쓴 글에서 ‘{phrase.split(' ')[-1]}’에 해당하는 말을 찾지 못했어요. 이미 다른 말로 바꿨나 봐요."
