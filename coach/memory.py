"""My lists (PLAN.md, memory): expressions I don't want, and expressions I learned.

Saved to records/memory.json only on a local run with saving on. Otherwise the lists live in
this object, so they last for the session and nothing is written to the server.
"""
import json
from pathlib import Path

from coach.dictionary.headword import display_headword, variants

DEFAULT_DONT_WANT = ["파김치가 되다", "가슴에 멍이 들다"]
MAX_LENGTH = 40


def _clean(text: str) -> str:
    return " ".join(str(text or "").split())


def _forms(expression: str) -> set:
    return {display_headword(expression), *variants(expression)}


class MemoryStore:
    def __init__(self, path: Path | None = None, enabled: bool = False):
        self._path = Path(path) if path else None
        self.enabled = bool(enabled and path)
        self._lists = {"dont_want": list(DEFAULT_DONT_WANT), "learned": [], "loanwords": []}
        if self.enabled and self._path.exists():
            try:
                saved = json.loads(self._path.read_text(encoding="utf-8"))
                self._lists = {key: [_clean(x) for x in saved.get(key, []) if _clean(x)]
                               for key in self._lists}
            except (OSError, ValueError, AttributeError, TypeError):
                pass  # a damaged file: start from the defaults, and do not overwrite it yet

    def _save(self):
        if self.enabled:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(self._lists, ensure_ascii=False, indent=2) + "\n",
                                  encoding="utf-8")

    def _add(self, key: str, expression: str) -> bool:
        item = _clean(expression)
        if not item or len(item) > MAX_LENGTH or item in self._lists[key]:
            return False
        self._lists[key].append(item)
        self._save()
        return True

    def _remove(self, key: str, expression: str) -> bool:
        item = _clean(expression)
        if item not in self._lists[key]:
            return False
        self._lists[key].remove(item)
        self._save()
        return True

    def dont_want(self) -> list:
        return list(self._lists["dont_want"])

    def learned(self) -> list:
        return list(self._lists["learned"])

    def loanwords(self) -> list:
        return list(self._lists["loanwords"])

    def add_loanword(self, word: str) -> bool:
        return self._add("loanwords", word)

    def remove_loanword(self, word: str) -> bool:
        return self._remove("loanwords", word)

    def add_dont_want(self, expression: str) -> bool:
        return self._add("dont_want", expression)

    def remove_dont_want(self, expression: str) -> bool:
        return self._remove("dont_want", expression)

    def add_learned(self, expression: str) -> bool:
        return self._add("learned", expression)

    def remove_learned(self, expression: str) -> bool:
        return self._remove("learned", expression)

    def learn(self, expressions) -> None:
        for expression in expressions:
            self._add("learned", expression)

    def blocked_forms(self) -> set:
        """Every spelling of every expression on the don't-want list."""
        return {form for item in self._lists["dont_want"] for form in _forms(item)}

    def is_blocked(self, forms) -> bool:
        return bool(self.blocked_forms() & set(forms))
