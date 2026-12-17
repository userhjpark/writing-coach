"""R3 items: 30 made-up situations with real dictionary entries, and no judgments in them."""
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
ITEMS = ROOT / "data" / "eval" / "r3_items.json"
CACHE = ROOT / "cache"
FIELDS = {"id", "level", "situation", "sentence", "expression", "target_code", "meaning", "example"}
LEVELS = {"일상", "어른스럽게", "멋드러지게"}
JUDGMENT_WORDS = {"verdict", "answer", "label", "expected", "judgment", "judgement", "gold", "correct", "ok"}


@pytest.fixture(scope="module")
def items():
    return json.loads(ITEMS.read_text(encoding="utf-8"))["items"]


def test_thirty_items_ten_per_level(items):
    assert len(items) == 30
    assert Counter(i["level"] for i in items) == {level: 10 for level in LEVELS}


def test_ids_are_unique_and_levels_are_mixed(items):
    assert len({i["id"] for i in items}) == 30
    first_ten = {i["level"] for i in items[:10]}
    assert len(first_ten) > 1  # not sorted by level, so the order does not give the level away


def test_each_item_has_only_the_planned_fields_and_no_judgment(items):
    for item in items:
        assert set(item) == FIELDS, item["id"]
        assert not JUDGMENT_WORDS & set(item)
        assert all(isinstance(item[k], str) and item[k].strip() for k in FIELDS)


def test_sentences_are_short(items):
    assert all(len(i["sentence"]) <= 90 for i in items)


@pytest.mark.skipif(not CACHE.exists(), reason="cache/ is not committed")
def test_meaning_and_example_are_the_dictionary_originals(items):
    from make_r3_items import dictionary_entry

    for item in items:
        entry = dictionary_entry(item["target_code"], CACHE)
        assert item["meaning"] == entry["definition"], item["id"]
        assert item["example"] == entry["example"], item["id"]
        assert "{" not in item["example"]  # shown form, braces removed
