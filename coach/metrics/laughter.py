"""The ㅋㅋ / ㅠㅠ rule (PLAN.md). Kept apart from the slang list and from R4 counts."""
import re

MARKS = re.compile(r"ㅋ{2,}|[ㅠㅜ]{2,}")


class LaughterRule:
    """One instance per session: remembers a 'keep them' answer."""

    def __init__(self):
        self.kept = False

    def keep(self):
        self.kept = True

    def decide(self, text: str, level: str | None) -> dict:
        match = MARKS.search(text)
        if not match:
            return {"action": "none", "question": None, "reason": "No ㅋㅋ or ㅠㅠ in the text."}
        if self.kept:
            return {"action": "leave", "question": None,
                    "reason": "The user chose to keep these marks earlier in this session."}
        if level is None:
            return {"action": "ask_situation", "question": "이 글은 어떤 상황에서 쓰는 글인가요?",
                    "reason": "The situation is unknown, so ask before deciding about the marks."}
        if level == "일상":
            return {"action": "leave", "question": None,
                    "reason": "Casual writing: the marks fit."}
        mark = match.group()
        subject = "뭐가 웃겼는지" if mark.startswith("ㅋ") else "어떤 마음이었는지"
        return {"action": "ask_keep_or_describe",
                "question": f"이 {mark}는 그대로 둘까요, 아니면 {subject} 한 줄로 써 볼까요?",
                "reason": f"The text aims to be {level}, so ask whether to keep {mark}."}
