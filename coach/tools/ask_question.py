from coach.agent.guard import check_question

SCHEMA = {"type": "function", "function": {
    "name": "ask_question",
    "description": "글쓴이에게 생각을 깊게 하는 질문 하나를 보낸다.",
    "parameters": {"type": "object", "properties": {
        "question": {"type": "string", "description": "질문 한 문장. 글에 든 유행어는 그대로 쓰지 말고 쉬운 말로 풀어서 묻는다."},
        "about": {"type": "string", "description": "글에서 질문하는 부분을 그대로 옮긴 것"},
        "reason": {"type": "string", "description": "글쓴이에게 건네는 말. 해요체 한 문장, 50자 이내. "
                   "예: ‘개꿀’이라고 한 이유가 글에 안 보여서 먼저 물어볼게요."},
    }, "required": ["question", "reason"]},
}}


def ask_question(question: str, about: str, reason: str, draft: str, slang=()) -> dict:
    """`slang`: the slang the code found in the writing. A question may not repeat it: it asks in plain words."""
    if not (reason or "").strip():
        return {"ok": False, "error": "A reason is required."}
    problem = check_question(question or "", draft)
    squeezed = "".join((question or "").split())
    if not problem and any("".join(word.split()) in squeezed for word in slang if word.strip()):
        problem = "The question repeats slang from the writing; ask in plain words instead."
    if problem:
        return {"ok": False, "error": problem}
    return {"ok": True, "question": question.strip(),
            "about": about if about and about in draft else ""}
