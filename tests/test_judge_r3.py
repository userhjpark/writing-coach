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


def test_one_judge_model_from_another_company_than_the_agent():
    assert MODELS == ("z-ai/glm-5.3:free",)
    assert not any(m.startswith(("nvidia/", "google/")) for m in MODELS)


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
    judge(tmp_path, factory=lambda model: FakeJudge(model, fail={"i05"}))
    asked = []
    judge(tmp_path, factory=lambda model: asked.append(model) or FakeJudge(model))
    assert asked == [MODELS[0]]


def test_runs_one_and_two_use_the_model_of_the_first_run(tmp_path):
    asked = []

    def factory(model):
        asked.append(model)
        return FakeJudge(model)

    judge(tmp_path, factory=factory)
    json_path = tmp_path / "runs" / "run1.json"
    run = json.loads(json_path.read_text(encoding="utf-8"))
    run["model"] = "other/model:free"  # as if run 1 had used another model
    json_path.write_text(json.dumps(run, ensure_ascii=False), encoding="utf-8")
    asked.clear()
    judge(tmp_path, factory=factory, today=TODAY + timedelta(days=1))
    assert asked == ["other/model:free"]
    assert saved(tmp_path / "runs", 2)["model"] == "other/model:free"
    assert "endpoint" not in saved(tmp_path / "runs", 2)  # runs 1 and 2 are the free endpoint, as before


def test_if_the_model_fails_on_the_first_item_the_run_stops_after_one_probe(tmp_path):
    fake = FakeJudge(MODELS[0], fail=IDS)
    with pytest.raises(SystemExit):
        judge(tmp_path, factory=lambda model: fake)
    assert fake.calls == ["i01"]
    path = tmp_path / "runs" / "run1.json"
    assert not path.exists() or json.loads(path.read_text(encoding="utf-8"))["responses"] == {}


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


# --- 12/18: 29 calls were lost to HTTP 429 in one invocation; resume without re-asking -----------

def rate_limited():
    return ModelError("The model returned HTTP 429.", status=429)


def test_three_429s_in_a_row_stop_the_run_and_keep_what_was_saved(tmp_path):
    fake = FakeJudge(MODELS[0], fail=IDS[4:], error=rate_limited())
    shown = []
    runs, _ = judge(tmp_path, factory=lambda model: fake, show=shown.append)
    run = saved(runs, 1)
    assert fake.calls == IDS[:7]  # i05, i06, i07 failed, then nothing more was asked
    assert len(run["responses"]) == 4 and run["complete"] is False
    assert any("429" in line and "3" in line for line in shown)


def test_a_success_between_429s_resets_the_count(tmp_path):
    fake = FakeJudge(MODELS[0], fail={"i05", "i06", "i08", "i09"}, error=rate_limited())
    runs, _ = judge(tmp_path, factory=lambda model: fake)
    assert fake.calls == IDS  # never three in a row
    assert len(saved(runs, 1)["responses"]) == 26


def test_other_errors_do_not_count_as_429s(tmp_path):
    fake = FakeJudge(MODELS[0], fail=set(IDS[4:9]), error=ModelError("The model returned HTTP 500.", status=500))
    runs, _ = judge(tmp_path, factory=lambda model: fake)
    assert fake.calls == IDS and len(saved(runs, 1)["responses"]) == 25


def test_a_run_with_seven_saved_answers_asks_only_the_other_twenty_three(tmp_path):
    first = FakeJudge(MODELS[0], fail=IDS[7:], error=rate_limited())
    runs, _ = judge(tmp_path, factory=lambda model: first, today=date(2026, 12, 18))
    path = runs / "run1.json"
    run = json.loads(path.read_text(encoding="utf-8"))
    keep = {i: run["responses"][i] for i in IDS[:7]}
    run["responses"], run["failures"], run["complete"] = dict(keep), [], False
    path.write_text(json.dumps(run, ensure_ascii=False), encoding="utf-8")

    second = FakeJudge(MODELS[0])
    asked = []
    judge(tmp_path, factory=lambda model: asked.append(model) or second, today=date(2026, 12, 19))
    assert second.calls == IDS[7:] and len(second.calls) == 23  # no probe, no repeats
    assert asked == [MODELS[0]]
    done = saved(runs, 1)
    assert done["complete"] is True and len(done["responses"]) == 30
    assert {i: done["responses"][i] for i in IDS[:7]} == keep  # the saved raw answers are untouched


def test_the_run_date_is_the_utc_date_like_the_quota(tmp_path, monkeypatch):
    monkeypatch.setattr(judge_r3, "utc_today", lambda: "2026-12-19")
    runs = tmp_path / "runs"
    judge_r3.run_judge(ITEMS, MINE, runs, lambda model: FakeJudge(model), is_committed=lambda: True,
                       levels_text="L")
    assert saved(runs, 1)["date"] == "2026-12-19"


def test_the_one_run_a_day_rule_counts_the_day_a_run_was_finished_not_started(tmp_path):
    # run 1 started on 12/18 with a few answers, and is finished on 12/19 (UTC)
    first = FakeJudge(MODELS[0], fail=IDS[7:], error=rate_limited())
    runs, _ = judge(tmp_path, factory=lambda model: first, today=date(2026, 12, 18))
    assert "completed" not in saved(runs, 1)
    judge(tmp_path, factory=lambda model: FakeJudge(MODELS[0]), today=date(2026, 12, 19))
    done = saved(runs, 1)
    assert done["complete"] is True and done["date"] == "2026-12-18" and done["completed"] == "2026-12-19"
    with pytest.raises(SystemExit):  # run 2 may not start on the day run 1 was finished
        judge(tmp_path, today=date(2026, 12, 19))
    judge(tmp_path, today=date(2026, 12, 20))
    assert saved(runs, 2)["complete"] is True


def test_the_judge_model_comes_from_the_one_place_that_names_the_allowed_models():
    from coach.agent.model import JUDGE_MODEL
    assert MODELS == (JUDGE_MODEL,)


# --- 12/19: run 3 only. 1000 calls a day now, so wait and retry on HTTP 429 instead of stopping --

class Flaky:
    """Fails with HTTP 429 the first `times[item]` times an item is asked, then answers."""

    def __init__(self, times=None, always=(), model=MODELS[0], error=None):
        self.model, self.calls, self.times, self.always = model, [], dict(times or {}), set(always)
        self.error = error or rate_limited()
        self.verdicts = MINE["answers"]

    def complete(self, messages, tools):
        text = messages[-1]["content"]
        item = next(i for i in IDS if f"문장 {i}" in text)
        self.calls.append(item)
        if item in self.always or self.times.get(item, 0) > 0:
            self.times[item] = self.times.get(item, 0) - 1
            raise self.error
        return {"role": "assistant", "content": json.dumps({"verdict": self.verdicts[item]}, ensure_ascii=False)}


def runs_one_and_two_done(tmp_path):
    judge(tmp_path, today=date(2026, 12, 17))
    judge(tmp_path, today=date(2026, 12, 18))


def run3(tmp_path, fake, sleeps, shown=None):
    runs_one_and_two_done(tmp_path)
    return judge(tmp_path, factory=lambda model: fake, today=date(2026, 12, 19), sleep=sleeps.append,
                 show=(shown.append if shown is not None else print))


def test_run_3_waits_and_retries_the_same_item_on_429(tmp_path):
    fake, sleeps = Flaky({"i05": 3}), []
    runs, _ = run3(tmp_path, fake, sleeps)
    assert sleeps == [60, 120, 240]
    assert fake.calls.count("i05") == 4 and len(fake.calls) == 33
    assert saved(runs, 3)["complete"] is True and len(saved(runs, 3)["responses"]) == 30


def test_the_wait_doubles_up_to_ten_minutes_and_stays_there(tmp_path):
    fake, sleeps = Flaky({"i05": 7}), []
    run3(tmp_path, fake, sleeps)
    assert sleeps == [60, 120, 240, 480, 600, 600, 600]


def test_the_wait_starts_at_sixty_again_for_the_next_item(tmp_path):
    fake, sleeps = Flaky({"i05": 3, "i09": 2}), []
    run3(tmp_path, fake, sleeps)
    assert sleeps == [60, 120, 240, 60, 120]


def test_run_3_ignores_the_old_three_in_a_row_stop(tmp_path):
    fake, sleeps = Flaky({"i05": 5}), []
    runs, _ = run3(tmp_path, fake, sleeps)
    assert saved(runs, 3)["complete"] is True


def test_run_3_stops_after_forty_429s_in_total_and_keeps_what_was_saved(tmp_path):
    fake, sleeps, shown = Flaky(always=IDS[4:]), [], []
    runs, _ = run3(tmp_path, fake, sleeps, shown)
    run = saved(runs, 3)
    assert len(fake.calls) == 4 + 40 and len(run["responses"]) == 4 and run["complete"] is False
    assert len(sleeps) == 39  # no wait after the last one
    assert any("40" in line and "429" in line for line in shown)


def test_the_forty_counts_all_429s_not_only_those_in_a_row(tmp_path):
    fake, sleeps = Flaky({i: 3 for i in IDS[:14]}), []  # 3 per item: the 40th falls on the 14th item
    runs, _ = run3(tmp_path, fake, sleeps)
    run = saved(runs, 3)
    assert len(fake.calls) == 13 * 4 + 1 and len(run["responses"]) == 13 and run["complete"] is False


def test_forty_429s_on_the_first_item_save_nothing(tmp_path):
    fake, sleeps = Flaky(always=IDS), []
    runs_one_and_two_done(tmp_path)
    with pytest.raises(SystemExit):
        judge(tmp_path, factory=lambda model: fake, today=date(2026, 12, 19), sleep=sleeps.append)
    assert len(fake.calls) == 40 and not (tmp_path / "runs" / "run3.json").exists()


def test_a_run_3_that_was_saved_halfway_resumes_with_the_wait(tmp_path):
    runs_one_and_two_done(tmp_path)
    judge(tmp_path, factory=lambda model: Flaky(always=IDS[10:]), today=date(2026, 12, 19), sleep=lambda s: None,
          show=lambda line: None)
    assert len(saved(tmp_path / "runs", 3)["responses"]) == 10
    fake, sleeps = Flaky({"i11": 2}), []
    judge(tmp_path, factory=lambda model: fake, today=date(2026, 12, 20), sleep=sleeps.append)
    assert sleeps == [60, 120] and fake.calls[:3] == ["i11"] * 3 and len(fake.calls) == 22


def test_other_errors_in_run_3_do_not_wait_and_do_not_count(tmp_path):
    fake = Flaky(always=IDS[4:50], error=ModelError("The model returned HTTP 500.", status=500))
    sleeps = []
    run3(tmp_path, fake, sleeps)
    assert sleeps == [] and fake.calls == IDS


def test_runs_1_and_2_keep_the_three_in_a_row_stop_and_never_wait(tmp_path):
    fake, sleeps = FakeJudge(MODELS[0], fail=IDS[4:], error=rate_limited()), []
    runs, _ = judge(tmp_path, factory=lambda model: fake, sleep=sleeps.append)
    assert fake.calls == IDS[:7] and sleeps == []


def test_the_judge_client_may_make_enough_calls_for_forty_429s():
    # each failed answer can use two requests (the client retries once), plus the 30 answers
    assert judge_r3.SESSION_LIMIT >= judge_r3.CALLS_PER_RUN + 2 * judge_r3.MAX_429
    assert judge_r3.MAX_429 == 40 and judge_r3.BACKOFF_START == 60 and judge_r3.BACKOFF_MAX == 600
    from coach.agent.model import DAILY_LIMIT
    assert judge_r3.SESSION_LIMIT < DAILY_LIMIT


# --- 12/19: the free endpoint kept answering HTTP 429, so run 3 uses the paid endpoint of the same model ---

def paid_run3(tmp_path, fake=None):
    runs_one_and_two_done(tmp_path)
    asked = []

    def factory(model):
        asked.append(model)
        return fake or FakeJudge(model)

    runs, _ = judge(tmp_path, factory=factory, today=date(2026, 12, 19), sleep=lambda s: None, show=lambda line: None)
    return runs, asked


def test_the_paid_endpoint_is_the_same_model_without_free_and_is_allowed():
    from coach.agent.model import JUDGE_MODEL, PAID_JUDGE_MODEL, REAL_ALLOWED
    assert PAID_JUDGE_MODEL == "z-ai/glm-5.3" and JUDGE_MODEL == PAID_JUDGE_MODEL + ":free"
    assert PAID_JUDGE_MODEL in REAL_ALLOWED and JUDGE_MODEL in REAL_ALLOWED
    assert judge_r3.MODELS == (JUDGE_MODEL,)  # runs 1 and 2 are untouched


def test_run_3_asks_the_paid_endpoint_and_records_why(tmp_path):
    runs, asked = paid_run3(tmp_path)
    run = saved(runs, 3)
    assert asked == ["z-ai/glm-5.3"] and run["model"] == "z-ai/glm-5.3" and run["complete"] is True
    assert run["endpoint"] == "paid"
    assert "free endpoint" in run["endpoint_note"] and "429" in run["endpoint_note"]
    assert "same model" in run["endpoint_note"] and "runs 1 and 2" in run["endpoint_note"]


def test_runs_one_and_two_stay_on_the_free_endpoint_in_their_files(tmp_path):
    runs, _ = paid_run3(tmp_path)
    assert saved(runs, 1)["model"] == saved(runs, 2)["model"] == MODELS[0]
    assert "endpoint" not in saved(runs, 1) and "endpoint" not in saved(runs, 2)


def test_run_3_keeps_the_prompt_the_items_and_the_settings(tmp_path):
    seen = []

    class Spy(FakeJudge):
        def complete(self, messages, tools):
            seen.append(messages)
            return super().complete(messages, tools)

    judge(tmp_path / "first", factory=lambda model: Spy(model))  # a run on the free endpoint
    runs_one_and_two_done(tmp_path / "second")
    seen.clear()
    judge(tmp_path / "second", factory=lambda model: Spy(model), today=date(2026, 12, 19))
    assert len(seen) == 30
    again = list(seen)
    seen.clear()
    judge(tmp_path / "third", factory=lambda model: Spy(model))
    assert again == seen  # the same 30 messages as a free run: same prompt, items and levels text


def test_a_run_3_saved_halfway_resumes_on_the_paid_endpoint_it_started_with(tmp_path):
    runs_one_and_two_done(tmp_path)
    judge(tmp_path, factory=lambda model: FakeJudge(model, fail=set(IDS[10:])), today=date(2026, 12, 19),
          sleep=lambda s: None, show=lambda line: None)
    asked = []
    judge(tmp_path, factory=lambda model: asked.append(model) or FakeJudge(model), today=date(2026, 12, 20),
          sleep=lambda s: None)
    assert asked == ["z-ai/glm-5.3"] and saved(tmp_path / "runs", 3)["endpoint"] == "paid"


def test_the_report_lists_each_run_and_its_endpoint(tmp_path):
    runs, _ = paid_run3(tmp_path)
    result = report(runs, MINE)
    assert result["models"] == [MODELS[0], MODELS[0], "z-ai/glm-5.3"]
    assert result["endpoints"] == ["free", "free", "paid"]
    assert result["per_run"] == [{"matches": 30, "total": 30, "percent": 100.0, "passed": True}] * 3
    assert result["matches"] == 30 and result["passed"] is True
