"""Thin wrapper around kiwipiepy.

Detection runs on the original text: in a 12/11 check, spacing correction barely changed the
morphemes of unspaced chat-style text, and using the original keeps positions exact.
"""
from functools import lru_cache

from kiwipiepy import Kiwi


@lru_cache(maxsize=1)
def kiwi() -> Kiwi:
    return Kiwi()


def tokenize(text: str) -> list:
    return kiwi().tokenize(text) if text.strip() else []


def base_tag(tag: str) -> str:
    """VA-I -> VA, VV-R -> VV."""
    return tag.split("-")[0]

