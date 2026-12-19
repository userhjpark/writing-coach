from coach.agent.guard import check_question

SCHEMA = {"type": "function", "function": {
    "name": "ask_question",
    "description": "글쓴이에게 생각을 깊게 하는 질문 하나를 보낸다.",
    "parameters": {"type": "object", "properties": {
        "question": {"type": "string", "description": "질문 한 문장"},
        "about": {"type": "string", "description": "글에서 질문하는 부분을 그대로 옮긴 것"},
        "reason": {"type": "string", "description": "글쓴이에게 건네는 말. 해요체 한 문장, 50자 이내. "
                   "예: ‘개꿀’이라고 한 이유가 글에 안 보여서 먼저 물어볼게요."},
    }, "required": ["question", "reason"]},
}}


def ask_question(question: str, about: str, reason: str, draft: str) -> dict:
    if not (reason or "").strip():
        return {"ok": False, "error": "A reason is required."}
    problem = check_question(question or "", draft)
    if problem:
        return {"ok": False, "error": problem}
    return {"ok": True, "question": question.strip(),
            "about": about if about and about in draft else ""}
