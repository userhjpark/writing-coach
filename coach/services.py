"""What the page needs. The model runs only locally, so visitors of the deployed app
cannot use up the daily quota, and nothing they write is saved or sent anywhere."""
from dataclasses import dataclass, field
from pathlib import Path

from coach import config
from coach.agent.log import DecisionLog
from coach.agent.model import ModelClient
from coach.dictionary.client import DictionaryClient
from coach.memory import MemoryStore
from coach.tools.save_record import RecordStore

RECORDS = config.ROOT / "records"
CACHE = config.ROOT / "cache"


@dataclass
class Services:
    model: object | None
    dictionary: DictionaryClient | None
    store: RecordStore
    log: DecisionLog
    notice: str = ""
    memory: MemoryStore = field(default_factory=MemoryStore)  # session only unless saving is on
    rewrites_dir: Path | None = None  # where 이대로 완료하기 saves my finished text; None writes nothing


def _detection_only(notice: str) -> Services:
    return Services(None, None, RecordStore(RECORDS, enabled=False), DecisionLog(), notice)


def build_services(settings=None) -> Services:
    if settings is None:
        try:
            settings = config.load_settings()
        except config.ConfigError as error:
            return _detection_only(f"지금은 유행어와 반복 표현 찾기만 돼요. ({error})")
    if settings.source != "env":
        return _detection_only("공개 페이지에서는 유행어와 반복 표현 찾기만 돼요.")
    save = settings.save_records
    try:
        model = ModelClient(settings.openrouter_api_key, settings.agent_model,
                            usage_path=RECORDS / "usage.json")
    except ValueError as error:
        return _detection_only(str(error))
    return Services(
        model=model,
        dictionary=DictionaryClient(settings.opendict_key, cache_dir=CACHE),
        store=RecordStore(RECORDS, enabled=save),
        log=DecisionLog(RECORDS / "decisions.jsonl" if save else None),
        memory=MemoryStore(RECORDS / "memory.json", enabled=save),
        rewrites_dir=config.ROOT / "my_writing" / "rewrites" if save else None,
        notice="" if save else "저장이 꺼져 있어요. .env에 SAVE_RECORDS=1을 넣고 다시 실행하세요.",
    )
