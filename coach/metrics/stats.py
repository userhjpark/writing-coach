"""R4 numbers, computed by code only: slang and repeats per 100 eojeol, and the share of
different words. Both periods are cut to the same length before counting (REQUIREMENTS.md R4)."""
import re

from coach.metrics.laughter import MARKS
from coach.metrics.morph import base_tag, tokenize
from coach.metrics.overused import COUNTED_TAGS, find_overused
from coach.text_stats import count_eojeol


class StatsError(Exception):
    """A period cannot be compared. The message never contains any writing."""


def strip_laughter(text: str) -> str:
    """ㅋㅋ and ㅠㅠ are not counted in R4, and not in the eojeol count either."""
    return MARKS.sub("", text)


def vocabulary(text: str) -> list:
    """Base forms of nouns, verbs, adjectives, and adverbs, in order."""
    words = []
    for t in tokenize(text):
        tag = base_tag(t.tag)
        if tag in COUNTED_TAGS:
            words.append(t.form + "다" if tag in {"VV", "VA"} else t.form)
    return words


def truncate_to_eojeol(text: str, n: int) -> str:
    """The start of `text` that holds exactly n eojeol (the whole text if it is shorter)."""
    seen, end = [], 0
    for t in tokenize(text):
        key = (t.sent_position, t.word_position)
        if key not in seen:
            if len(seen) == n:
                return text[:end]
            seen.append(key)
        end = t.start + t.len
    return text


def flagged_count(text: str) -> int:
    """Slang and habit hits plus every occurrence of a word used 3+ times in this text."""
    return sum(len(item["positions"]) for item in find_overused(text)["items"])


def flagged_expressions(text: str) -> dict:
    """How many times each flagged expression occurs (slang/habit as listed, repeats by base form)."""
    return {item["expression"]: len(item["positions"]) for item in find_overused(text)["items"]}


def compare_periods(first_texts: list, last_texts: list, min_texts: int = 3) -> dict:
    if len(first_texts) < min_texts or len(last_texts) < min_texts:
        raise StatsError(f"Each period needs at least {min_texts} texts "
                         f"(first week: {len(first_texts)}, last week: {len(last_texts)}).")
    first = "\n".join(strip_laughter(t) for t in first_texts)
    last = "\n".join(strip_laughter(t) for t in last_texts)

    n = min(count_eojeol(first), count_eojeol(last))
    cut_first, cut_last = truncate_to_eojeol(first, n), truncate_to_eojeol(last, n)
    vocab_first, vocab_last = vocabulary(first), vocabulary(last)
    v = min(len(vocab_first), len(vocab_last))

    def numbers(texts, cut, vocab):
        eojeol, flagged = count_eojeol(cut), flagged_count(cut)
        words = vocab[:v]
        return {"texts": len(texts), "eojeol": eojeol, "flagged": flagged,
                "per_100": 100 * flagged / eojeol if eojeol else 0.0,
                "vocab_tokens": len(words), "distinct": len(set(words)),
                "ratio": len(set(words)) / len(words) if words else 0.0}

    a, b = numbers(first_texts, cut_first, vocab_first), numbers(last_texts, cut_last, vocab_last)
    per_100_improved, ratio_improved = b["per_100"] < a["per_100"], b["ratio"] > a["ratio"]
    details = {"first": flagged_expressions(cut_first), "last": flagged_expressions(cut_last)}
    return {"first": a, "last": b, "details": details, "per_100_improved": per_100_improved,
            "ratio_improved": ratio_improved, "passed": per_100_improved and ratio_improved}
