"""Search and view requests. Raw responses are cached so R1 can compare against them."""
import hashlib
from pathlib import Path

import requests

from coach.dictionary.headword import display_headword, variants
from coach.dictionary.parse import parse_search, parse_view

BASE = "https://opendict.korean.go.kr/api"
KINDS = ("word", "idiom", "proverb")
MAX_SENSES = 4  # view requests per search


class DictionaryError(RuntimeError):
    """The message is safe to show: it never contains the request URL or the key."""


class DictionaryClient:
    def __init__(self, key: str, cache_dir: Path | None = None, get=requests.get):
        self._key = key
        self._cache_dir = cache_dir
        self._get = get

    def _request(self, endpoint: str, params: dict, cache_name: str) -> dict:
        try:
            response = self._get(
                f"{BASE}/{endpoint}",
                params={"key": self._key, "req_type": "json", **params},
                timeout=10,
            )
        except requests.RequestException as error:
            raise DictionaryError(f"Could not reach the dictionary ({type(error).__name__}).") from None
        if response.status_code != 200:
            raise DictionaryError(f"The dictionary returned HTTP {response.status_code}.")
        try:
            body = response.json()
        except ValueError:
            raise DictionaryError("The dictionary did not return JSON.") from None
        if "error" in body:
            code = str(body["error"].get("error_code", "?"))
            raise DictionaryError(f"The dictionary reported error code {code}.")
        if self._cache_dir:
            self._cache_dir.mkdir(parents=True, exist_ok=True)
            (self._cache_dir / cache_name).write_text(response.text, encoding="utf-8")
        return body

    def search(self, query: str, kind: str) -> list:
        digest = hashlib.sha256(query.encode()).hexdigest()[:12]
        body = self._request(
            "search",
            {"q": query, "advanced": "y", "type1": kind,
             "method": "exact" if kind == "word" else "include"},
            f"search_{kind}_{digest}.json",
        )
        results = []
        for raw, code in parse_search(body)[:MAX_SENSES]:
            view = parse_view(
                self._request("view", {"method": "target_code", "q": code}, f"view_{code}.json")
            )
            if view is None:
                continue
            results.append({
                "target_code": code,
                "kind": kind,
                "headword_raw": raw,
                "headword": display_headword(raw),
                "variants": variants(raw),
                **view,
                "example_note": None if view["examples"] else "예문 없음",
            })
        return results
