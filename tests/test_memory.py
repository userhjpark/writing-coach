"""My lists: expressions I don't want and expressions I learned. Saved only on a local run."""
import json

from coach.memory import DEFAULT_DONT_WANT, MemoryStore


def store(tmp_path, enabled=True):
    return MemoryStore(tmp_path / "memory.json", enabled=enabled)


def test_the_dont_want_list_starts_with_the_two_expressions_i_disliked():
    assert DEFAULT_DONT_WANT == ["파김치가 되다", "가슴에 멍이 들다"]
    assert store(None, enabled=False).dont_want() == DEFAULT_DONT_WANT


def test_add_and_remove_items_in_both_lists(tmp_path):
    m = store(tmp_path)
    assert m.add_dont_want("  눈엣가시 ") is True
    assert m.dont_want()[-1] == "눈엣가시"
    assert m.remove_dont_want("눈엣가시") is True and "눈엣가시" not in m.dont_want()
    assert m.add_learned("발이 넓다") is True and m.learned() == ["발이 넓다"]
    assert m.remove_learned("발이 넓다") is True and m.learned() == []


def test_empty_duplicate_and_overlong_items_are_ignored(tmp_path):
    m = store(tmp_path)
    assert m.add_dont_want("   ") is False
    assert m.add_dont_want("파김치가 되다") is False  # already there
    assert m.add_dont_want("가" * 100) is False
    assert m.dont_want() == DEFAULT_DONT_WANT
    assert m.remove_dont_want("없는 표현") is False


def test_inner_spaces_are_normalised(tmp_path):
    m = store(tmp_path)
    m.add_dont_want("발이    넓다")
    assert "발이 넓다" in m.dont_want()


def test_changes_are_saved_and_survive_a_restart_only_when_enabled(tmp_path):
    m = store(tmp_path)
    m.add_dont_want("눈엣가시")
    m.remove_dont_want("파김치가 되다")
    again = store(tmp_path)
    assert again.dont_want() == ["가슴에 멍이 들다", "눈엣가시"]  # the defaults do not come back


def test_nothing_is_written_when_saving_is_off(tmp_path):
    m = store(tmp_path, enabled=False)
    m.add_dont_want("눈엣가시")
    m.learn(["발이 넓다"])
    assert not (tmp_path / "memory.json").exists()
    assert "눈엣가시" in m.dont_want() and m.learned() == ["발이 넓다"]  # kept for this session


def test_a_damaged_file_does_not_crash_and_is_not_overwritten_until_a_change(tmp_path):
    (tmp_path / "memory.json").write_text("{not json", encoding="utf-8")
    m = store(tmp_path)
    assert m.dont_want() == DEFAULT_DONT_WANT
    assert (tmp_path / "memory.json").read_text(encoding="utf-8") == "{not json"


def test_learn_adds_new_expressions_once_in_order(tmp_path):
    m = store(tmp_path)
    m.learn(["발이 넓다", "흡족하다"])
    m.learn(["흡족하다", "녹초"])
    assert m.learned() == ["발이 넓다", "흡족하다", "녹초"]
    saved = json.loads((tmp_path / "memory.json").read_text(encoding="utf-8"))
    assert saved["learned"] == ["발이 넓다", "흡족하다", "녹초"]


def test_blocked_matches_every_form_of_a_headword(tmp_path):
    m = store(tmp_path)
    assert m.is_blocked(["파김치가 되다", "파김치 되다"])  # dictionary form 파김치(가) 되다
    assert m.is_blocked(["가슴에 멍이 들다", "가슴에 멍이 지다"])
    assert not m.is_blocked(["녹초"])
    m.add_dont_want("가슴에 멍이 들다[지다]")  # typed with the dictionary's own notation
    assert m.is_blocked(["가슴에 멍이 지다"])


def test_a_listed_item_typed_with_optional_part_matches_the_plain_form(tmp_path):
    m = store(tmp_path)
    m.add_dont_want("발(이) 넓다")
    assert m.is_blocked(["발이 넓다"]) and m.is_blocked(["발 넓다"])
