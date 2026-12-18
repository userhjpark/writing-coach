"""OpenRouter requests, limited to free models and to the free quota."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

URL = "https://openrouter.ai/api/v1/chat/completions"
SESSION_LIMIT = 10
DAILY_LIMIT = 50
CLICK_LIMIT = 3  # one button press, retries included
SPACING = 3.0


# OpenRouter counts the free-model daily limit per UTC day ("allowed per UTC day" in its docs),
# so the call counter does too. In Korea that day starts at 09:00.
RESET_NOTE = "무료 호출 한도는 UTC 하루 단위예요. 한국 시간 오전 09:00(UTC 00:00)에 다시 채워져요."


def utc_today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


class ModelError(RuntimeError):
    """The message is safe to show: it never contains the key. `status` is the HTTP status, if any."""

    def __init__(self, message: str = "", status: int | None = None):
        super().__init__(message)
        self.status = status


class LimitError(ModelError):
    pass


class ModelClient:
    def __init__(self, key: str, model: str, usage_path: Path | None = None, post=requests.post,
                 sleep=time.sleep, clock=time.monotonic, session_limit: int = SESSION_LIMIT):
        if not model.endswith(":free"):
            raise ValueError(f"Only free models are allowed (id ending in ':free'), not '{model}'.")
        self._key = key
        self.model = model
        self._usage_path = usage_path
        self._memory_usage = {}
        self._post, self._sleep, self._clock = post, sleep, clock
        self._last = None
        self.session_limit = session_limit
        self.session_calls = 0
        self._click_calls = None

    def new_click(self):
        """Start counting the requests made for one button press."""
        self._click_calls = 0

    def _usage(self) -> dict:
        if self._usage_path and self._usage_path.exists():
            try:
                return json.loads(self._usage_path.read_text(encoding="utf-8"))
            except ValueError:
                raise LimitError("The call counter file is damaged; not calling the model.") from None
        return self._memory_usage

    def remaining_today(self) -> int:
        return max(0, DAILY_LIMIT - self._usage().get(utc_today(), 0))

    def _count(self):
        """Count before sending: failed requests use up the quota too."""
        if self._click_calls is not None and self._click_calls >= CLICK_LIMIT:
            raise LimitError(f"Stopped after {CLICK_LIMIT} model calls for one click.")
        if self.session_calls >= self.session_limit:
            raise LimitError(f"This session reached its limit of {self.session_limit} model calls.")
        if self.remaining_today() == 0:
            raise LimitError(f"Today's limit of {DAILY_LIMIT} model calls is used up.")
        self.session_calls += 1
        if self._click_calls is not None:
            self._click_calls += 1
        usage = self._usage()
        today = utc_today()
        usage[today] = usage.get(today, 0) + 1
        if self._usage_path:
            self._usage_path.parent.mkdir(parents=True, exist_ok=True)
            self._usage_path.write_text(json.dumps(usage), encoding="utf-8")

    def complete(self, messages: list, tools: list) -> dict:
        """Return the assistant message. Retries once on connection errors, 429, and 5xx."""
        for attempt in (1, 2):
            status = None
            self._count()
            if self._last is not None:
                wait = SPACING - (self._clock() - self._last)
                if wait > 0:
                    self._sleep(wait)
            self._last = self._clock()
            try:
                response = self._post(
                    URL,
                    headers={"Authorization": f"Bearer {self._key}"},
                    json={"model": self.model, "messages": messages, **({"tools": tools} if tools else {})},
                    timeout=60,
                )
            except (requests.ConnectionError, requests.Timeout) as error:
                problem = f"Could not reach the model ({type(error).__name__})."
            except requests.RequestException as error:
                raise ModelError(f"The model request failed ({type(error).__name__}).") from None
            else:
                if response.status_code == 200:
                    try:
                        return response.json()["choices"][0]["message"]
                    except (ValueError, KeyError, IndexError, TypeError):
                        raise ModelError("The model's response had an unexpected shape.") from None
                status = response.status_code
                problem = f"The model returned HTTP {status}."
                if status != 429 and status < 500:
                    raise ModelError(problem, status)
            if attempt == 2:
                raise ModelError(problem, status)
