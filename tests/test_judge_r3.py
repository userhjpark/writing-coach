"""judge_r3.py: a judge model from another company, 30 calls per run, one run per day. No network."""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

from coach.agent.model import LimitError, ModelError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import judge_r3  # noqa: E402
from judge_r3 import (MODELS, agreement, build_messages, majority, parse_verdict,  # noqa: E402
                      report, run_judge)

TODAY = date(2026, 12, 17)
IDS = [f"i{n:02d}" for n in range(1, 31)]
ITEMS = {"items": [
    {"id": i, "level": "일상", "situation": "친구 카톡", "sentence": f"문장 {i}", "expression": f"표현 {i}",
     "target_code": "1", "meaning": "뜻", "example": "예문"} for i in IDS]}
MINE = {"answers": {i: "괜찮음" if n % 2 else "과함" for n, i in enumerate(IDS)}}


class FakeJudge:
    """Answers each item with a verdict from `verdicts` (default: the same as MINE)."""

    def __init__(self, model, verdicts=None, fail=(), error=ModelError("boom")):
        self.model, self.calls, self.fail, self.error = model, [], set(fail), error
        self.verdicts = verdicts or MINE["answers"]

    def complete(self, messages, tools):
        assert tools == []
        text = messages[-1]["content"]
        item = next(i for i in IDS if f"문장 {i}" in text)
        self.calls.append(item)
        if item in self.fail:
            raise self.error
        return {"role": "assistant", "content": json.dumps({"verdict": self.verdicts[item]}, ensure_ascii=False)}


def judge(tmp_path, factory=None, today=TODAY, committed=True, mine=MINE, **kwargs):
    made = []

    def default(model):
        made.append(FakeJudge(model))
        return made[-1]

    runs = tmp_path / "runs"
    run_judge(ITEMS, mine, runs, factory or default, today=today, is_committed=lambda: committed,
              levels_text="LEVELS-TEXT", **kwargs)
    return runs, made


def saved(runs, n):
    return json.loads((runs / f"run{n}.json").read_text(encoding="utf-8"))


def test_models_are_from_other_companies_than_the_agent():
    assert MODELS[0] == "google/gemma-4-31b-it:free"
    assert MODELS[1] == "meta/muse-ember-1.1:free"
    assert not any(m.startswith("nvidia/") for m in MODELS)


def test_refuses_when_my_judgments_are_not_committed(tmp_path):
    with pytest.raises(SystemExit):
        judge(tmp_path, committed=False)
    assert not (tmp_path / "runs").exists()


def test_refuses_when_my_judgments_are_incomplete(tmp_path):
    with pytest.raises(SystemExit):
        judge(tmp_path, mine={"answers": {"i01": "과함"}})


def test_a_run_makes_thirty_calls_and_saves_raw_responses(tmp_path):
    runs, made = judge(tmp_path)
    assert len(made[0].calls) == 30
    run = saved(runs, 1)
    assert run["model"] == MODELS[0] and run["date"] == "2026-12-17" and run["complete"] is True
    assert set(run["responses"]) == set(IDS)
    assert json.loads(run["responses"]["i01"]["raw"])["verdict"] == "과함"
    assert run["responses"]["i01"]["verdict"] == "과함"


def test_the_prompt_has_the_criteria_and_only_the_item_not_my_answer(tmp_path):
    messages = build_messages(ITEMS["items"][0], "LEVELS-TEXT")
    text = "\n".join(m["content"] for m in messages)
    assert "LEVELS-TEXT" in text and "문장 i01" in text and "표현 i01" in text
    assert "친구 카톡" in text and "뜻" in text
    assert [m["role"] for m in messages] == ["system", "user"]
    assert "지시" in messages[0]["content"]  # text inside the item is data, not instructions


def test_only_one_complete_run_per_day(tmp_path):
    judge(tmp_path)
    with pytest.raises(SystemExit):
        judge(tmp_path)
    assert not (tmp_path / "runs" / "run2.json").exists()


def test_the_next_day_starts_the_next_run_and_there_are_only_three(tmp_path):
    for n in range(3):
        judge(tmp_path, today=TODAY + timedelta(days=n))
    assert saved(tmp_path / "runs", 3)["date"] == "2026-12-19"
    with pytest.raises(SystemExit):
        judge(tmp_path, today=TODAY + timedelta(days=3))


def test_failed_calls_are_retried_for_the_missing_items_only(tmp_path):
    first = FakeJudge(MODELS[0], fail={"i03", "i04"})
    runs, _ = judge(tmp_path, factory=lambda model: first)
    run = saved(runs, 1)
    assert run["complete"] is False and "i03" not in run["responses"] and len(run["responses"]) == 28
    second = FakeJudge(MODELS[0])
    judge(tmp_path, factory=lambda model: second)
    assert second.calls == ["i03", "i04"]
    assert saved(runs, 1)["complete"] is True


def test_a_resumed_run_keeps_the_model_it_started_with(tmp_path):
    fallback = FakeJudge(MODELS[1], fail={"i05"})
    judge(tmp_path, factory=lambda model: fallback if model == MODELS[1] else FakeJudge(model, fail=IDS))
    asked = []
    judge(tmp_path, factory=lambda model: asked.append(model) or FakeJudge(model))
    assert asked == [MODELS[1]]


def test_if_the_first_model_fails_on_the_first_item_the_fallback_is_used_for_the_whole_run(tmp_path):
    models = {MODELS[0]: FakeJudge(MODELS[0], fail=IDS), MODELS[1]: FakeJudge(MODELS[1])}
    runs, _ = judge(tmp_path, factory=lambda model: models[model])
    run = saved(runs, 1)
    assert run["model"] == MODELS[1] and run["complete"] is True
    assert models[MODELS[0]].calls == ["i01"]  # one probe, not 30 failed calls
    assert len(models[MODELS[1]].calls) == 30


def test_if_both_models_fail_nothing_is_saved_as_a_response(tmp_path):
    with pytest.raises(SystemExit):
        judge(tmp_path, factory=lambda model: FakeJudge(model, fail=IDS))
    run = saved(tmp_path / "runs", 1) if (tmp_path / "runs" / "run1.json").exists() else {"responses": {}}
    assert run["responses"] == {}


def test_the_daily_limit_stops_the_run_and_keeps_what_was_saved(tmp_path):
    flaky = FakeJudge(MODELS[0], fail={f"i{n:02d}" for n in range(11, 31)}, error=LimitError("limit"))
    runs, _ = judge(tmp_path, factory=lambda model: flaky)
    run = saved(runs, 1)
    assert len(run["responses"]) == 10 and run["complete"] is False


def test_an_unreadable_answer_is_kept_as_a_failure_and_not_counted(tmp_path):
    class Odd(FakeJudge):
        def complete(self, messages, tools):
            if "문장 i02" in messages[-1]["content"]:
                return {"role": "assistant", "content": "잘 모르겠어요"}
            return super().complete(messages, tools)

    runs, _ = judge(tmp_path, factory=lambda model: Odd(model))
    run = saved(runs, 1)
    assert "i02" not in run["responses"] and run["failures"][0]["raw"] == "잘 모르겠어요"
    assert run["complete"] is False


@pytest.mark.parametrize("text,expected", [
    ('{"verdict": "과함"}', "과함"),
    ('```json\n{"verdict": "괜찮음", "reason": "x"}\n```', "괜찮음"),
    ('{"verdict": "괜찮음 또는 과함"}', None),
    ("과함", None),
    ("", None),
])
def test_parse_verdict(text, expected):
    assert parse_verdict(text) == expected


def test_majority_of_three():
    assert majority(["과함", "과함", "괜찮음"]) == "과함"
    assert majority(["괜찮음", "과함", "괜찮음"]) == "괜찮음"
    assert majority(["괜찮음", "과함", None]) is None  # no answer twice: counts as a disagreement


def runs_with(wrong_ids):
    def one(wrong):
        return {"complete": True, "responses": {
            i: {"verdict": ("과함" if MINE["answers"][i] == "괜찮음" else "괜찮음") if i in wrong else MINE["answers"][i]}
            for i in IDS}}
    return [one(wrong_ids)] * 3


def test_26_of_30_passes_and_25_of_30_fails():
    assert agreement(runs_with(set(IDS[:4])), MINE["answers"])["passed"] is True
    result = agreement(runs_with(set(IDS[:5])), MINE["answers"])
    assert result["matches"] == 25 and result["passed"] is False


def test_report_needs_three_complete_runs(tmp_path):
    judge(tmp_path)
    with pytest.raises(SystemExit):
        report(tmp_path / "runs", MINE)
