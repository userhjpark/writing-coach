"""How often the coach's hidden example sentences were offered and opened, from the decision log."""


def example_use(entries: list) -> dict:
    counts = {"offered": 0, "opened": 0}
    for entry in entries:
        if entry.get("step") == "show_example" and entry.get("decision") in counts:
            counts[entry["decision"]] += 1
    return counts
