"""Fake HTTP for the dictionary, answering from saved fixtures."""
import json
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class Response:
    def __init__(self, body, status_code=200):
        self.status_code = status_code
        self.text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)

    def json(self):
        return json.loads(self.text)


class FakeDictionaryHTTP:
    SEARCHES = {
        "발이 넓다": "search_balineolda.json",
        "장날": "search_ganeunnaljangnal.json",
        "눈엣가시": "search_nuneotgasi.json",
    }

    def __init__(self):
        self.calls = []

    def __call__(self, url, params, timeout):
        self.calls.append((url, dict(params)))
        q = params["q"]
        if url.endswith("/search"):
            name = self.SEARCHES.get(q)
            return Response(fixture(name) if name else {"channel": {"total": 0}})
        path = FIXTURES / f"view_{q}.json"
        return Response(fixture(path.name) if path.exists() else {"channel": {"total": "0"}})
