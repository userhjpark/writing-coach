"""Text counts computed with code (kiwipiepy), never by the model."""
from functools import lru_cache

from kiwipiepy import Kiwi


@lru_cache(maxsize=1)
def _kiwi() -> Kiwi:
    return Kiwi()


def count_eojeol(text: str) -> int:
    """Count eojeol (space-separated words) using kiwipiepy's tokens.

    kiwipiepy's word_position restarts in each sentence, so an eojeol is a
    unique (sentence, word) pair.
    """
    if not text.strip():
        return 0
    tokens = _kiwi().tokenize(text)
    return len({(t.sent_position, t.word_position) for t in tokens})
