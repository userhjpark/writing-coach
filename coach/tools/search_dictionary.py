from coach.dictionary.client import KINDS, DictionaryClient, DictionaryError

SCHEMA = {"type": "function", "function": {
    "name": "search_dictionary",
    "description": "우리말샘에서 낱말, 관용구, 속담의 뜻과 예문을 찾는다.",
    "parameters": {"type": "object", "properties": {
        "query": {"type": "string"},
        "kind": {"type": "string", "enum": list(KINDS)},
        "reason": {"type": "string"},
    }, "required": ["query", "kind", "reason"]},
}}


def search_dictionary(client: DictionaryClient, query: str, kind: str = "word") -> dict:
    """Never raises: problems come back in 'error' so the agent can react."""
    query = (query or "").strip()
    if not query or kind not in KINDS:
        return {"results": [], "error": f"Need a query and a kind in {', '.join(KINDS)}."}
    try:
        return {"results": client.search(query, kind), "error": None}
    except DictionaryError as error:
        return {"results": [], "error": str(error)}
    except (KeyError, TypeError, AttributeError):
        return {"results": [], "error": "The dictionary response had an unexpected shape."}
