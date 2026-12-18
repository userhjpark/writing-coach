"""이대로 완료하기: the finished text is saved as mine, and the expressions I used are found by code."""
from pathlib import Path

from coach.tools.judge_sentence import expression_used


def save_finished_text(folder, date: str, text: str):
    """Write my finished text to <folder>/<date>.md (the date of the draft). An existing file is
    never overwritten: the next one is <date>-2.md. No folder (saving is off) writes nothing."""
    if folder is None:
        return None
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    path, number = folder / f"{date}.md", 2
    while path.exists():
        path, number = folder / f"{date}-{number}.md", number + 1
    path.write_text(text, encoding="utf-8")
    return path


def expressions_used(revised: str, entries: list) -> list:
    """The suggested dictionary expressions that really appear in the finished text."""
    return [entry for entry in entries if expression_used(revised, entry)]
