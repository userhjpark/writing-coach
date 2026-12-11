from coach.dictionary.client import KINDS, DictionaryClient, DictionaryError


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
