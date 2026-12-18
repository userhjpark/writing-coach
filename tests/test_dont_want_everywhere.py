"""R3'': the coach never suggests an expression on my don't-want list, whoever calls it.

Found 12/18: scripts/smoke.py called the suggestion stage without the list, and the model suggested
파김치가 되다. The app passed the list; the scripts did not. The list is now the default."""
import json
import sys
from pathlib import Path

from fakes import FakeModel, Response, call

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_dont_want import main as scan_main, scan  # noqa: E402

from coach.agent.log import DecisionLog
from coach.agent.loop import suggestion_stage
from coach.dictionary.client import DictionaryClient
from coach.memory import DEFAULT_DONT_WANT, MemoryStore
from coach.metrics.overused import find_overused

DRAFT = "어제 밤새 과제를 해서 진짜 피곤했다. 근데 발표가 잘 끝나서 너무 좋았다."
CODES = {"파김치가 되다": "7", "기진맥진하다": "8"}


def get(url, params, timeout):
    word = params["q"]
    if url.endswith("/search"):
        items = [{"word": word, "sense": [{"target_code": CODES[word]}]}] if word in CODES else []
        return Response({"channel": {"item": items}})
    return Response({"channel": {"item": {"senseInfo": {
        "definition": "몹시 지쳐서 기운이 없다.", "example_info": [{"example": "지어낸 예문이다."}]}}}})


def search(word):
    return call("search_dictionary", query=word, kind="word", reason="확인")


def pick(code, level="어른스럽게"):
    return call("suggest_expressions", reason="맞다", suggestions=[
        {"target_code": code, "level": level, "replaces": "진짜 피곤했다"}])


def run(model, **kwargs):
    return suggestion_stage(model, DictionaryClient("k", get=get), DRAFT, find_overused(DRAFT),
                            "", DecisionLog(), **kwargs)


def test_the_two_starting_expressions_are_blocked_when_the_caller_passes_nothing():
    assert "파김치가 되다" in DEFAULT_DONT_WANT
    model = FakeModel(search("파김치가 되다"), pick("7", "멋드러지게"), pick("7", "멋드러지게"),
                      pick("7", "멋드러지게"))
    result = run(model)  # no `blocked`: this is how smoke.py and run_r1_samples.py call it
    assert all(s["headword"] != "파김치가 되다" for s in result["suggestions"])
    shown = "\n".join(str(m["content"]) for r in model.requests for m in r["messages"] if m["role"] == "tool")
    assert "파김치가 되다" not in shown  # the model never even sees it


def test_other_expressions_are_still_offered_by_default():
    result = run(FakeModel(search("파김치가 되다"), search("기진맥진하다"), pick("8")))
    assert [s["headword"] for s in result["suggestions"]] == ["기진맥진하다"]


def test_the_callers_own_list_replaces_the_default_one():
    model = FakeModel(search("파김치가 되다"), pick("7", "멋드러지게"))
    result = run(model, blocked={"기진맥진하다"})  # a list that does not contain it: it may be offered
    assert [s["headword"] for s in result["suggestions"]] == ["파김치가 되다"]


def test_the_r1_sample_runner_does_not_bypass_the_list():
    source = (Path(__file__).resolve().parent.parent / "coach" / "r1_samples.py").read_text(encoding="utf-8")
    assert "suggestion_stage(" in source and "blocked" in source


def write_entry(folder, name, headwords):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps({"suggestions": [
        {"headword": h, "headword_raw": h, "level": "어른스럽게", "replaces": "x"} for h in headwords]},
        ensure_ascii=False), encoding="utf-8")


def test_the_scan_counts_suggestions_on_the_list_in_both_record_folders(tmp_path):
    write_entry(tmp_path / "entries", "a.json", ["기진맥진하다", "파김치가 되다"])
    write_entry(tmp_path / "r1" / "entries", "b.json", ["가슴에 멍이 들다", "녹초"])
    result = scan(tmp_path, MemoryStore().blocked_forms())
    assert result["entries"] == 2 and result["suggestions"] == 4
    assert sorted(result["found"]) == ["가슴에 멍이 들다", "파김치가 되다"]


def test_the_scan_passes_with_zero_and_reads_my_list_from_memory_json(tmp_path, capsys):
    write_entry(tmp_path / "entries", "a.json", ["기진맥진하다", "눈엣가시"])
    (tmp_path / "memory.json").write_text(json.dumps({"dont_want": ["눈엣가시"], "learned": []},
                                                     ensure_ascii=False), encoding="utf-8")
    scan_main(["--records", str(tmp_path)])
    out = capsys.readouterr().out
    assert "R3″: FAIL" in out and "눈엣가시" in out  # my own list was used, not only the defaults
    write_entry(tmp_path / "entries", "a.json", ["기진맥진하다"])
    scan_main(["--records", str(tmp_path)])
    assert "R3″: PASS" in capsys.readouterr().out


def test_the_scan_prints_expressions_and_counts_but_never_my_sentences(tmp_path, capsys):
    folder = tmp_path / "entries"
    folder.mkdir()
    (folder / "a.json").write_text(json.dumps({"draft": "비밀스러운문장", "suggestions": [
        {"headword": "녹초", "headword_raw": "녹초", "replaces": "비밀스러운문장"}]},
        ensure_ascii=False), encoding="utf-8")
    scan_main(["--records", str(tmp_path)])
    assert "비밀스러운문장" not in capsys.readouterr().out
