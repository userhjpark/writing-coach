"""Text counts computed with code (kiwipiepy), never by the model."""
from coach.metrics.morph import tokenize


def count_eojeol(text: str) -> int:
    """Count eojeol (space-separated words) using kiwipiepy's tokens.

    kiwipiepy's word_position restarts in each sentence, so an eojeol is a
    unique (sentence, word) pair.
    """
    return len({(t.sent_position, t.word_position) for t in tokenize(text)})
