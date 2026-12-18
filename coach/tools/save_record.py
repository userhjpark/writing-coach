"""Save writing under records/ (local only). The first draft is never overwritten."""
import json
import re
import secrets
from datetime import datetime, timedelta
from pathlib import Path

ID = re.compile(r"\d{8}-\d{6}-[0-9a-f]{4}")
UPDATABLE = {"question", "answer", "revised", "suggestions", "judgement", "counts", "ai_proposals",
             "finished", "overrode_judge"}
SUGGESTION_FIELDS = ("target_code", "headword", "headword_raw", "definition", "examples",
                     "level", "replaces")


class RecordStore:
    def __init__(self, root: Path, enabled: bool):
        self._folder = Path(root) / "entries"
        self.enabled = enabled

    def _write(self, record: dict):
        self._folder.mkdir(parents=True, exist_ok=True)
        (self._folder / f"{record['id']}.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

    def save_draft(self, draft: str, prompt_id=None, category=None, prompt_text=None) -> dict:
        if not self.enabled:
            return {"saved": False, "id": None,
                    "reason": "Saving is off (it needs a local run with SAVE_RECORDS=1)."}
        now = datetime.now()
        record = {"id": f"{now:%Y%m%d-%H%M%S}-{secrets.token_hex(2)}",
                  "created": now.isoformat(timespec="seconds"), "prompt_id": prompt_id,
                  "category": category, "prompt_text": prompt_text, "draft": draft}
        self._write(record)
        return {"saved": True, "id": record["id"],
                "reason": "Saved the draft before any suggestion (R4 and R5 use drafts)."}

    def load(self, record_id: str) -> dict | None:
        if not self.enabled or not record_id or not ID.fullmatch(record_id):
            return None
        path = self._folder / f"{record_id}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def update(self, record_id: str, **fields) -> dict:
        record = self.load(record_id)
        if record is None:
            return {"saved": False, "id": None, "reason": "No saved draft to add to."}
        for key in UPDATABLE & set(fields):
            value = fields[key]
            if key == "suggestions":  # meanings and examples exactly as the dictionary gave them
                value = [{f: s.get(f) for f in SUGGESTION_FIELDS} for s in value]
            record[key] = value
        self._write(record)
        return {"saved": True, "id": record_id, "reason": "Added to the saved record."}

    def entries(self) -> list:
        if not self.enabled or not self._folder.exists():
            return []
        return [json.loads(p.read_text(encoding="utf-8"))
                for p in sorted(self._folder.glob("*.json"))]

    def recent_drafts(self, days: int = 7, exclude: str | None = None) -> list:
        """Drafts from the last `days` days, today included: the period for repetition."""
        first = (datetime.now() - timedelta(days=days - 1)).date().isoformat()
        return [r["draft"] for r in self.entries()
                if r["created"][:10] >= first and r["id"] != exclude]
