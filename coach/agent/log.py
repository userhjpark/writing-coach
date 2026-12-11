"""Every decision, by the code or the model, is recorded with its reason."""
import json
from datetime import datetime
from pathlib import Path


class DecisionLog:
    def __init__(self, path: Path | None = None):
        self.path = path  # None: kept in memory only
        self.entries = []

    def add(self, step: str, decision: str, reason: str, **detail):
        if not (reason or "").strip():
            raise ValueError(f"A reason is required for '{step}: {decision}'.")
        entry = {"time": datetime.now().isoformat(timespec="seconds"), "step": step,
                 "decision": decision, "reason": reason.strip(), **detail}
        self.entries.append(entry)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as file:
                file.write(json.dumps(entry, ensure_ascii=False) + "\n")
