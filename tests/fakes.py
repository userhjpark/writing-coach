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


def call(name, **arguments):
    """One assistant message that calls one tool."""
    return {"role": "assistant", "content": None, "tool_calls": [
        {"id": f"call_{name}", "type": "function",
         "function": {"name": name, "arguments": json.dumps(arguments, ensure_ascii=False)}}]}


class FakeModel:
    """Replays scripted messages and remembers what it was sent."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []

    def complete(self, messages, tools):
        self.requests.append({"messages": json.loads(json.dumps(messages)),
                              "tools": [t["function"]["name"] for t in tools]})
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply
