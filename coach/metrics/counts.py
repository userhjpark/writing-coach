"""How many times each flagged expression occurs in the draft and in its rewrite (code only).

Counts are per text: the positions in that text, not the period total."""


def compare_counts(before: dict, after: dict) -> list:
    """[{"expression", "before", "after"}] for every expression found in either text."""
    now = {i["expression"]: len(i["positions"]) for i in after["items"]}
    rows = [{"expression": i["expression"], "before": len(i["positions"]), "after": now.pop(i["expression"], 0)}
            for i in before["items"]]
    return rows + [{"expression": name, "before": 0, "after": count} for name, count in now.items()]
