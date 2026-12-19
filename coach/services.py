"""What the page needs.

Locally (keys in .env): the coach with a 300-call daily safety cap; saving only with SAVE_RECORDS=1.
Public page (Streamlit secrets): the full coach too, but with its own cap of 60 model calls per UTC day shared by
every visitor (a counter file of numbers only), and nothing a visitor writes is saved: no records, no decision
log file, no memory file, no dictionary cache."""
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from coach import config
from coach.agent.log import DecisionLog
from coach.agent.model import PUBLIC_DAILY_LIMIT, PUBLIC_SESSION_LIMIT, ModelClient
from coach.dictionary.client import DictionaryClient
from coach.memory import MemoryStore
from coach.tools.save_record import RecordStore

RECORDS = config.ROOT / "records"
CACHE = config.ROOT / "cache"
# The public page's shared counter: numbers only, in the system temp folder (always writable, never in the repo).
PUBLIC_USAGE = Path(tempfile.gettempdir()) / "writing_coach_public_usage.json"


@dataclass
class Services:
    model: object | None
    dictionary: DictionaryClient | None
    store: RecordStore
    log: DecisionLog
    notice: str = ""
    memory: MemoryStore = field(default_factory=MemoryStore)  # session only unless saving is on
    rewrites_dir: Path | None = None  # where 이대로 완료하기 saves my finished text; None writes nothing
    hosted: bool = False  # the public page: no model, no dictionary, nothing saved


def _detection_only(notice: str, hosted: bool = False) -> Services:
    return Services(None, None, RecordStore(RECORDS, enabled=False), DecisionLog(), notice, hosted=hosted)


def build_services(settings=None) -> Services:
    if settings is None:
        try:
            settings = config.load_settings()
        except config.ConfigError as error:
            names = ", ".join(error.missing)
            return _detection_only("지금은 유행어와 반복 표현 찾기만 돼요. 코치를 켜는 데 필요한 키를 찾지 못했어요."
                                   + (f" 없는 키: {names}." if names else "")
                                   + " .env나 앱의 Secrets에 넣고 다시 실행해 주세요.")
    if settings.source != "env":  # the public page: the coach, capped, and nothing a visitor writes is saved
        try:
            model = ModelClient(settings.openrouter_api_key, settings.agent_model, usage_path=PUBLIC_USAGE,
                                daily_limit=PUBLIC_DAILY_LIMIT, session_limit=PUBLIC_SESSION_LIMIT, public=True)
        except ValueError:  # the model name is not on the allowlist
            return _detection_only("지금은 유행어와 반복 표현 찾기만 돼요. 설정한 모델은 이 앱에서 쓸 수 없는 모델이에요.",
                                   hosted=True)
        return Services(model=model, dictionary=DictionaryClient(settings.opendict_key, cache_dir=None),
                        store=RecordStore(RECORDS, enabled=False), log=DecisionLog(), memory=MemoryStore(),
                        hosted=True)
    save = settings.save_records
    try:
        model = ModelClient(settings.openrouter_api_key, settings.agent_model,
                            usage_path=RECORDS / "usage.json")
    except ValueError:  # the model name is not on the allowlist
        return _detection_only("지금은 유행어와 반복 표현 찾기만 돼요. 설정한 모델은 이 앱에서 쓸 수 없는 모델이에요.")
    return Services(
        model=model,
        dictionary=DictionaryClient(settings.opendict_key, cache_dir=CACHE),
        store=RecordStore(RECORDS, enabled=save),
        log=DecisionLog(RECORDS / "decisions.jsonl" if save else None),
        memory=MemoryStore(RECORDS / "memory.json", enabled=save),
        rewrites_dir=config.ROOT / "my_writing" / "rewrites" if save else None,
        notice="" if save else "저장이 꺼져 있어요. .env에 SAVE_RECORDS=1을 넣고 다시 실행하세요.",
    )
