"""Eojeol counting uses kiwipiepy and agrees with whitespace splitting on plain text."""
from coach.text_stats import count_eojeol


def test_counts_eojeol_in_one_sentence():
    assert count_eojeol("오늘 진짜 너무 피곤했다.") == 4


def test_counts_eojeol_across_sentences_and_lines():
    text = "오늘 진짜 너무 피곤했다. 진짜 아무것도 하기 싫었다.\n내일은 괜찮겠지."
    assert count_eojeol(text) == 10


def test_empty_text_has_no_eojeol():
    assert count_eojeol("") == 0
    assert count_eojeol("   \n ") == 0
