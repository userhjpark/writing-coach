"""My habits over time, computed by code from the saved drafts (never by the model)."""
from collections import Counter

from coach.metrics.overused import find_overused


def _found(entries: list) -> list:
    return [(e["created"][:10], find_overused(e["draft"])) for e in entries]


def habit_rows(entries: list) -> list:
    """One row per day: drafts, eojeol, slang/repeats, and slang/repeats per 100 eojeol."""
    days = {}
    for date, found in _found(entries):
        row = days.setdefault(date, {"date": date, "drafts": 0, "eojeol": 0, "flagged": 0})
        row["drafts"] += 1
        row["eojeol"] += found["eojeol_count"]
        row["flagged"] += sum(len(i["positions"]) for i in found["items"])
    rows = [days[date] for date in sorted(days)]
    for row in rows:
        row["per_100"] = round(100 * row["flagged"] / row["eojeol"], 2) if row["eojeol"] else 0
    return rows


def habit_totals(entries: list) -> list:
    """[(expression, count)] over all drafts, most frequent first."""
    totals = Counter()
    for _, found in _found(entries):
        for item in found["items"]:
            totals[item["expression"]] += len(item["positions"])
    return sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
