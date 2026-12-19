"""OpenRouter client: an allowlist of models, call limits, one retry. No network."""
import json

import pytest
import requests
from fakes import Response

from coach.agent.model import (ALLOWED_MODELS, COACH_MODELS, DAILY_LIMIT, JUDGE_MODEL, LimitError,
                               ModelClient, ModelError)

KEY = "SECRET-OR-KEY"
OK = {"choices": [{"message": {"role": "assistant", "content": "hi"}}]}


class Post:
    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def __call__(self, url, headers, json, timeout):
        self.calls += 1
        outcome = self.outcomes.pop(0) if self.outcomes else Response(OK)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def client(post, tmp_path=None, **kwargs):
    kwargs.setdefault("sleep", lambda s: None)
    path = tmp_path / "usage.json" if tmp_path else None
    return ModelClient(KEY, "vendor/model:free", usage_path=path, post=post, **kwargs)


def test_a_model_that_is_not_on_the_allowlist_is_refused_before_any_request():
    post = Post()
    for name in ("vendor/model", "other/model:free", "openai/gpt-4o-mini", ""):
        with pytest.raises(ValueError) as error:
            ModelClient(KEY, name, post=post)
        assert "allow" in str(error.value).lower()
    assert post.calls == 0


def test_the_free_judge_and_the_coach_model_are_allowed():
    assert JUDGE_MODEL == "z-ai/glm-5.3:free" and JUDGE_MODEL in ALLOWED_MODELS
    assert COACH_MODELS and set(COACH_MODELS) <= ALLOWED_MODELS
    for name in (JUDGE_MODEL, *COACH_MODELS):
        assert ModelClient(KEY, name, post=Post()).model == name


def test_the_allowlist_is_exactly_the_judge_plus_the_coach_models():
    from coach.agent import model as model_module
    # the judge: the free endpoint (runs 1 and 2) and the paid endpoint of the same model (run 3, 12/19)
    assert model_module.REAL_ALLOWED == {JUDGE_MODEL, JUDGE_MODEL.removesuffix(":free"), *COACH_MODELS}


def test_the_coach_and_the_judge_are_from_different_companies():
    assert JUDGE_MODEL.split("/")[0] not in {m.split("/")[0] for m in COACH_MODELS}


def test_returns_the_message():
    assert client(Post()).complete([], [])["content"] == "hi"


@pytest.mark.parametrize("first", [
    requests.ConnectionError("x"), Response({}, 429), Response({}, 503),
])
def test_retries_once_on_temporary_failures(first):
    post = Post(first)
    assert client(post).complete([], [])
    assert post.calls == 2


def test_gives_up_after_one_retry_without_leaking_the_key():
    post = Post(Response({}, 500), Response({}, 500))
    with pytest.raises(ModelError) as error:
        client(post).complete([], [])
    assert post.calls == 2 and KEY not in str(error.value)


@pytest.mark.parametrize("response", [Response({}, 401), Response({}, 400), Response({"x": 1})])
def test_other_errors_stop_at_once(response):
    post = Post(response)
    with pytest.raises(ModelError):
        client(post).complete([], [])
    assert post.calls == 1


def test_thirty_calls_per_session():  # 12/20: was 10; a recorded demo must not hit it
    c = client(Post())
    for _ in range(30):
        c.complete([], [])
    with pytest.raises(LimitError):
        c.complete([], [])


def test_the_daily_cap_is_300_across_sessions_counting_failures(tmp_path):
    assert DAILY_LIMIT == 300  # a safety cap; OpenRouter's own free limit is 1000 a day
    post = Post()
    for _ in range(DAILY_LIMIT // 10):
        c = client(post, tmp_path)
        for _ in range(10):
            c.complete([], [])
    with pytest.raises(LimitError):
        client(post, tmp_path).complete([], [])
    assert post.calls == DAILY_LIMIT
    assert client(post, tmp_path).remaining_today() == 0


def test_requests_are_at_least_three_seconds_apart():
    waits = []
    c = client(Post(), sleep=waits.append, clock=lambda: 100.0)
    c.complete([], [])
    c.complete([], [])
    assert waits == [3.0]


def test_session_limit_can_be_raised_for_a_judge_run():
    c = client(Post(), session_limit=30)
    for _ in range(30):
        c.complete([], [])
    with pytest.raises(LimitError):
        c.complete([], [])


def test_no_tools_key_is_sent_when_there_are_no_tools():
    sent = []

    def post(url, headers, json, timeout):
        sent.append(json)
        return Response(OK)

    client(post).complete([{"role": "user", "content": "x"}], [])
    assert "tools" not in sent[0]


def test_a_failed_request_keeps_its_http_status_for_the_caller():
    from fakes import Response
    model = ModelClient("k", "v/m:free", post=lambda *a, **k: Response({}, 429), sleep=lambda s: None)
    with pytest.raises(ModelError) as error:
        model.complete([{"role": "user", "content": "hi"}], [])
    assert error.value.status == 429


# --- the free daily limit is counted per UTC day (OpenRouter), not per local day -----------------

def test_usage_is_counted_per_utc_day(tmp_path, monkeypatch):
    from coach.agent import model as model_module
    monkeypatch.setattr(model_module, "utc_today", lambda: "2026-12-19")
    model = client(Post(), tmp_path)
    model.complete([{"role": "user", "content": "hi"}], [])
    assert json.loads((tmp_path / "usage.json").read_text(encoding="utf-8")) == {"2026-12-19": 1}
    assert model.remaining_today() == DAILY_LIMIT - 1


def test_a_new_utc_day_resets_the_count(tmp_path, monkeypatch):
    from coach.agent import model as model_module
    (tmp_path / "usage.json").write_text(json.dumps({"2026-12-18": DAILY_LIMIT}), encoding="utf-8")
    monkeypatch.setattr(model_module, "utc_today", lambda: "2026-12-18")
    assert client(Post(), tmp_path).remaining_today() == 0
    monkeypatch.setattr(model_module, "utc_today", lambda: "2026-12-19")
    assert client(Post(), tmp_path).remaining_today() == DAILY_LIMIT


def test_utc_today_is_the_utc_date_not_the_local_one():
    from datetime import datetime, timezone
    from coach.agent.model import utc_today
    assert utc_today() == datetime.now(timezone.utc).date().isoformat()


def test_the_reset_note_says_when_the_limit_comes_back_in_korean_time():
    from coach.agent.model import RESET_NOTE
    assert "UTC" in RESET_NOTE and "09:00" in RESET_NOTE


def test_the_coach_is_claude_haiku_and_it_is_the_default():
    from coach.config import DEFAULT_AGENT_MODEL
    assert COACH_MODELS == ("anthropic/claude-haiku-5.5",)
    assert DEFAULT_AGENT_MODEL == "anthropic/claude-haiku-5.5"
