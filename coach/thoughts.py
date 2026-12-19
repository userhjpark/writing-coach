"""'코치의 생각': the reasons the model gave for its steps, in Korean, for the page.

The full decision log stays as it is. Only steps where the model chose something are shown,
and only if the reason is Korean text the guard let through; code-written reasons are English
and stay in the log.
"""
import re

MAX_LENGTH = 150
HANGUL = re.compile(r"[가-힣]")
FIRST_ACTION = {"ask": "먼저 질문하기로 했어요"}


def _line(entry: dict) -> str | None:
    step, decision = entry["step"], entry["decision"]
    if step == "choose_action" and decision in FIRST_ACTION:
        return FIRST_ACTION[decision]
    if step == "search_dictionary" and decision == "searched":
        return f"사전에서 ‘{entry.get('query', '')}’ 찾기"
    if step == "suggest_expressions" and decision == "suggested":
        return "표현 고르기"
    if step == "suggest_expressions" and decision == "ai proposal":
        return "AI 제안(사전에 없는 표현)을 낸 이유"
    if step == "judge_sentence" and decision == "natural":
        return "자연스럽다고 본 이유"
    if step == "judge_sentence" and decision == "awkward":
        return "어색하다고 본 이유"
    return None


def first_decision(entries: list):
    """The first thought if it is the choice to ask first, else None (it is shown above the question)."""
    lines = coach_thoughts(entries)
    return lines[0] if lines and lines[0]["label"] == FIRST_ACTION["ask"] else None


def coach_thoughts(entries: list) -> list:
    """[{'label', 'reason'}] in the order things happened."""
    lines = []
    for entry in entries:
        label = _line(entry)
        reason = str(entry.get("note") or entry.get("reason") or "").strip()  # the friendly note, if there is one
        if label is None or not HANGUL.search(reason) or reason.startswith("("):
            continue
        lines.append({"label": label, "reason": reason[:MAX_LENGTH]})
    return lines
