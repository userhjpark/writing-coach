"""How many times each flagged expression occurs before and after a rewrite (code only)."""


def compare_counts(before: dict, after: dict) -> list:
    """[{"expression", "before", "after"}] for every expression found in either text."""
    now = {i["expression"]: i["count"] for i in after["items"]}
    rows = [{"expression": i["expression"], "before": i["count"], "after": now.pop(i["expression"], 0)}
            for i in before["items"]]
    return rows + [{"expression": name, "before": 0, "after": count} for name, count in now.items()]
