"""R1 sample runs: only search + suggestion on the 20 sample texts, saved where check_r1.py reads.
A plan (no calls) comes first; a run needs an explicit call budget."""
import json
import sys
from pathlib import Path

from fakes import FakeModel, Response, call

from coach.dictionary.client import DictionaryClient
from coach.r1_samples import distinct_codes, plan, run_samples, sample_posts
from coach.tools.save_record import RecordStore

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_r1  # noqa: E402
import run_r1_samples  # noqa: E402

POSTS = json.loads((Path(__file__).resolve().parent.parent / "data" / "examples" / "posts.json")
                   .read_text(encoding="utf-8"))
TEXT_A = "점심에 간 식당은 음식이 너무 맛있어서 놀랐다. 저녁 공연은 진짜 좋았다!"
TEXT_B = "오늘 시험은 진짜 어려워서 너무 힘들었다."
WORDS = {"훌륭하다": "1", "감미롭다": "2", "버겁다": "3", "벅차다": "4"}


def get(url, params, timeout):
    q = params["q"]
    if url.endswith("/search"):
        items = [{"word": q, "sense": [{"target_code": WORDS[q]}]}] if q in WORDS else []
        return Response({"channel": {"item": items}})
    return Response({"channel": {"item": {"senseInfo": {
        "definition": f"뜻 {q}", "example_info": [{"example": f"{q}의 예문이다."}]}}}})


def searches(*words):
    return {"role": "assistant", "content": None, "tool_calls": [
        call("search_dictionary", query=w, kind="word", reason="확인")["tool_calls"][0] for w in words]}


def suggest(*pairs):
    return call("suggest_expressions", reason="맞다", suggestions=[
        {"target_code": WORDS[w], "level": "어른스럽게", "replaces": p} for w, p in pairs])


SAMPLES = [{"id": "x1", "text": TEXT_A, "others": []}, {"id": "x2", "text": TEXT_B, "others": []}]


def go(tmp_path, model, samples=SAMPLES, **kwargs):
    store = RecordStore(tmp_path / "r1", enabled=True)
    lines = []
    kwargs.setdefault("max_calls", 10)
    result = run_samples(samples, model, DictionaryClient("k", get=get), store, taken={},
                         have=set(), show=lines.append, **kwargs)
    return result, store, lines


def test_the_samples_are_the_twenty_posts_with_their_own_bundle_as_the_period():
    samples = sample_posts(POSTS)
    assert len(samples) == 20
    assert all(len(s["others"]) == 4 and s["text"] not in s["others"] for s in samples)


def test_the_plan_needs_no_model_and_shows_calls_and_expressions():
    result = plan(sample_posts(POSTS), have=5, needed=30, budgets=[27, 20])
    assert result["need"] == 25
    rows = result["rows"]
    assert rows and all(r["phrases"] >= 1 for r in rows)  # a text without phrases costs no call
    assert [r["phrases"] for r in rows] == sorted((r["phrases"] for r in rows), reverse=True)
    assert all(r["calls_min"] == 2 and r["calls_max"] == 3 for r in rows)
    assert all(r["expressions_min"] <= r["expressions_expected"] <= r["expressions_max"] for r in rows)
    assert len(result["days"]) == 2 and result["days"][0]["budget"] == 27
    assert "calls_expected" in result and "expressions_expected" in result


def test_the_plan_says_so_when_the_budget_may_not_reach_the_goal():
    result = plan(sample_posts(POSTS), have=5, needed=30, budgets=[2])
    assert result["reaches_goal"] is False


def test_a_run_saves_each_text_apart_from_my_own_entries(tmp_path):
    model = FakeModel(searches("훌륭하다", "감미롭다"),
                      suggest(("훌륭하다", "진짜 좋았다"), ("감미롭다", "너무 맛있어서")))
    result, store, _ = go(tmp_path, model, samples=SAMPLES[:1])
    (entry,) = store.entries()
    assert entry["draft"] == TEXT_A and entry["prompt_id"] == "r1:x1" and entry["category"] == "r1_sample"
    assert {s["headword"] for s in entry["suggestions"]} == {"훌륭하다", "감미롭다"}
    assert result["calls"] == 2 and result["distinct"] == 2


def test_the_run_stops_before_a_text_that_could_pass_the_call_budget(tmp_path):
    model = FakeModel(searches("훌륭하다"), suggest(("훌륭하다", "진짜 좋았다")))
    result, store, lines = go(tmp_path, model, max_calls=4)  # a text may cost up to 3 calls
    assert len(store.entries()) == 1 and result["calls"] == 2
    assert any("budget" in line for line in lines)


def test_the_run_stops_when_the_goal_is_reached(tmp_path):
    model = FakeModel(searches("훌륭하다"), suggest(("훌륭하다", "진짜 좋았다")))
    result, store, _ = go(tmp_path, model, target=1)
    assert len(store.entries()) == 1 and result["distinct"] == 1


def test_a_text_that_was_done_is_not_run_again(tmp_path):
    model = FakeModel(searches("훌륭하다"), suggest(("훌륭하다", "진짜 좋았다")))
    _, store, _ = go(tmp_path, model, samples=SAMPLES[:1])
    again = FakeModel()
    result, _, _ = go(tmp_path, again, samples=SAMPLES[:1])
    assert again.requests == [] and result["calls"] == 0


def test_an_expression_is_never_suggested_twice_across_texts(tmp_path):
    first = [searches("훌륭하다"), suggest(("훌륭하다", "진짜 좋았다"))]
    second = [searches("훌륭하다", "버겁다"), suggest(("훌륭하다", "진짜 어려워서"), ("버겁다", "너무 힘들었다"))]
    result, store, _ = go(tmp_path, FakeModel(*first, *second))
    codes = [s["target_code"] for e in store.entries() for s in e["suggestions"]]
    assert sorted(codes) == ["1", "3"]
    assert result["distinct"] == 2


def test_two_texts_in_a_row_that_fail_with_429_stop_the_run(tmp_path):
    from coach.agent.model import ModelError
    limited = ModelError("The model returned HTTP 429.", status=429)
    model = FakeModel(*[limited] * 8)
    samples = SAMPLES + [{"id": "x3", "text": TEXT_A + " 또.", "others": []}]
    result, _, lines = go(tmp_path, model, samples=samples)
    assert len(model.requests) <= 4 and any("429" in line for line in lines)


def test_check_r1_reads_my_entries_and_the_sample_entries(tmp_path):
    mine = RecordStore(tmp_path, enabled=True)
    rid = mine.save_draft("내 글")["id"]
    suggestion = {"target_code": "1", "headword": "훌륭하다", "headword_raw": "훌륭하다",
                  "definition": "d", "examples": ["e"], "level": "어른스럽게", "replaces": "x"}
    mine.update(rid, suggestions=[suggestion])
    samples = RecordStore(tmp_path / "r1", enabled=True)
    sid = samples.save_draft("샘플")["id"]
    samples.update(sid, suggestions=[{**suggestion, "target_code": "2"}])
    drafts = [e["draft"] for e in check_r1.collect(tmp_path)]
    assert sorted(drafts) == ["내 글", "샘플"]
    assert distinct_codes(check_r1.collect(tmp_path)) == {"1", "2"}


def test_the_command_only_shows_the_plan_unless_told_to_run(tmp_path):
    lines = []
    run_r1_samples.main(["--records", str(tmp_path)], out=lines.append)
    text = "\n".join(lines)
    assert "calls" in text and "expressions" in text and "Nothing was run" in text


def test_a_run_needs_an_explicit_call_budget(tmp_path):
    import pytest
    with pytest.raises(SystemExit):
        run_r1_samples.main(["--records", str(tmp_path), "--run"], out=lambda line: None)
