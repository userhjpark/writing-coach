"""What the write page shows about counts: this draft first, the week in brackets.

find_overused (the R2/R4 detector) is not changed: it counts a word across the draft and the
period, which is right for those measurements. The page filters its result for display.
"""
MAX_REPEATS = 5
MIN_REPEAT = 3  # a repeat on the page is a word used this many times in THIS draft


def for_page(findings: dict) -> dict:
    """Slang as found; repeats only if used 3+ times in this draft, at most 5 (most used first)."""
    slang = [i for i in findings["items"] if i["type"] == "slang"]
    repeats = [i for i in findings["items"]
               if i["type"] != "slang" and len(i["positions"]) >= MIN_REPEAT]
    repeats = sorted(repeats, key=lambda i: (-len(i["positions"]), i["positions"][0]))[:MAX_REPEATS]
    items = sorted(slang + repeats, key=lambda i: i["positions"][0])
    return {**findings, "items": items}


def count_label(item: dict, has_period: bool) -> str:
    """'이 글 1번 (이번 주 3번)': the period total follows only when there are other drafts."""
    here = f"이 글 {len(item['positions'])}번"
    return f"{here} (이번 주 {item['count']}번)" if has_period else here
