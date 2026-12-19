"""OpenRouter requests: only allowlisted models, and a local daily safety cap."""
import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

URL = "https://openrouter.ai/api/v1/chat/completions"
SESSION_LIMIT = 30  # was 10; 30 so a recorded demo cannot hit it (the daily cap below is the real guard)
DAILY_LIMIT = 300  # a local safety cap (OpenRouter's own limit is 1000 free-model calls a UTC day)
PUBLIC_DAILY_LIMIT = 150  # the public Streamlit Cloud page: one cap shared by every visitor (60 until 12/20)
PUBLIC_SESSION_LIMIT = 30  # per visit to the public page: one full run (send, question, suggestions, judge, re-judge) fits
CLICK_LIMIT = 3  # one button press, retries included
SPACING = 3.0


# OpenRouter counts the free-model daily limit per UTC day ("allowed per UTC day" in its docs),
# so the call counter does too. In Korea that day starts at 09:00.
RESET_NOTE = ("코치는 유료 모델이라, 비용이 갑자기 늘지 않도록 이 앱이 하루에 부르는 횟수를 정해 뒀어요. "
              "하루는 UTC 기준이라 한국 시간 오전 09:00(UTC 00:00)에 다시 채워져요.")

PUBLIC_NOTE = (f"이 공개 페이지는 모든 방문자가 하루 {PUBLIC_DAILY_LIMIT}번을 함께 써요. "
               "한국 시간 오전 9시에 다시 채워져요.")
_USAGE_LOCK = threading.Lock()  # visitors are threads of one process: the check and the count must be one step

# The only models this project may call: the free R3 judge, and the coach. The judge is from a
# different company than the coach. Changing either is a decision, so it is changed here only.
JUDGE_MODEL = "z-ai/glm-5.3:free"
COACH_MODELS = ("anthropic/claude-haiku-5.5",)  # paid, chosen 12/18
# 12/19: the free endpoint kept answering HTTP 429 for R3 run 3, so that run uses the paid endpoint of the
# same model (same weights, same name without ":free"). Runs 1 and 2 used the free endpoint.
PAID_JUDGE_MODEL = JUDGE_MODEL.removesuffix(":free")
REAL_ALLOWED = frozenset({JUDGE_MODEL, PAID_JUDGE_MODEL, *COACH_MODELS})
ALLOWED_MODELS = REAL_ALLOWED  # looked up at call time, so tests can add made-up ids


def utc_today() -> str:
    return datetime.now(timezone.utc).date().isoformat()


class ModelError(RuntimeError):
    """The message is safe to show: it never contains the key. `status` is the HTTP status, if any.

    `str(error)` is English, for logs and scripts. `user_message` is the Korean sentence the app shows."""

    def __init__(self, message: str = "", status: int | None = None, ko: str | None = None):
        super().__init__(message)
        self.status = status
        self._ko = ko

    @property
    def user_message(self) -> str:
        if self._ko:
            return self._ko
        if self.status == 429:
            return "모델이 요청을 너무 많이 받았다고 해요(HTTP 429). 잠시 뒤에 다시 눌러 주세요."
        if self.status:
            return f"모델이 HTTP {self.status} 오류를 돌려줬어요. 잠시 뒤에 다시 눌러 주세요."
        return "모델과 이야기하다가 문제가 생겼어요. 잠시 뒤에 다시 눌러 주세요."


class LimitError(ModelError):
    pass


class ModelClient:
    def __init__(self, key: str, model: str, usage_path: Path | None = None, post=requests.post,
                 sleep=time.sleep, clock=time.monotonic, session_limit: int = SESSION_LIMIT,
                 daily_limit: int = DAILY_LIMIT, public: bool = False):
        if model not in ALLOWED_MODELS:
            raise ValueError(f"'{model}' is not on the model allowlist ({', '.join(sorted(ALLOWED_MODELS))}).")
        self._key = key
        self.model = model
        self._usage_path = usage_path
        self._memory_usage = {}
        self._post, self._sleep, self._clock = post, sleep, clock
        self._last = None
        self.session_limit = session_limit
        self.daily_limit = daily_limit
        self.public = public  # the public page: its own cap, its own wording
        self.reset_note = PUBLIC_NOTE if public else RESET_NOTE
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
                raise LimitError("The call counter file is damaged; not calling the model.",
                             ko="호출 기록 파일이 망가져서 한도를 확인할 수 없어, 모델을 부르지 않았어요. records/usage.json을 확인해 주세요.") from None
        return self._memory_usage

    def remaining_today(self) -> int:
        return max(0, self.daily_limit - self._usage().get(utc_today(), 0))

    def _count(self):
        """Count before sending: failed requests use up the quota too."""
        with _USAGE_LOCK:
            self._count_locked()

    def _count_locked(self):
        if self._click_calls is not None and self._click_calls >= CLICK_LIMIT:
            raise LimitError(f"Stopped after {CLICK_LIMIT} model calls for one click.",
                             ko=f"버튼 한 번에 모델을 부를 수 있는 한도({CLICK_LIMIT}번)에 닿아서 멈췄어요. 잠시 뒤에 다시 눌러 주세요.")
        if self.session_calls >= self.session_limit:
            ko = ("이번 방문에서 코치를 부를 수 있는 횟수를 다 썼어요. 새로고침하면 다시 쓸 수 있어요." if self.public else
                  f"이번 실행에서 코치를 부를 수 있는 횟수({self.session_limit}번)를 다 썼어요. 새로고침하거나 앱을 다시 실행하면 다시 쓸 수 있어요.")
            raise LimitError(f"This session reached its limit of {self.session_limit} model calls.", ko=ko)
        if self.remaining_today() == 0:
            if self.public:
                ko = (f"오늘 이 공개 페이지에서 코치를 부를 수 있는 횟수({self.daily_limit}번)를 모두 썼어요. "
                      "한국 시간 오전 9시가 되면 다시 채워져요. 그동안에도 유행어와 반복 표현 찾기는 쓸 수 있어요.")
            else:
                ko = f"오늘은 모델을 {self.daily_limit}번까지만 부를 수 있는데, 그 한도를 다 썼어요. " + RESET_NOTE
            raise LimitError(f"Today's limit of {self.daily_limit} model calls is used up.", ko=ko)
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
            status = ko = None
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
                ko = "모델에 연결하지 못했어요. 인터넷 연결을 확인하고 다시 눌러 주세요."
            except requests.RequestException as error:
                raise ModelError(f"The model request failed ({type(error).__name__}).",
                                 ko="모델에 요청을 보내지 못했어요. 잠시 뒤에 다시 눌러 주세요.") from None
            else:
                if response.status_code == 200:
                    try:
                        return response.json()["choices"][0]["message"]
                    except (ValueError, KeyError, IndexError, TypeError):
                        raise ModelError("The model's response had an unexpected shape.",
                                         ko="모델의 답을 읽을 수 없었어요. 다시 눌러 주세요.") from None
                status = response.status_code
                problem = f"The model returned HTTP {status}."
                if status != 429 and status < 500:
                    raise ModelError(problem, status)
            if attempt == 2:
                raise ModelError(problem, status, ko)
