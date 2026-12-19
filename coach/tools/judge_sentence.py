"""Are the changed sentences natural? Code finds the changes and the expressions used."""
from coach.agent import prompts
from coach.agent.guard import (check_alternative, check_example, check_message, check_part, check_question,
                               slang_in)
from coach.agent.loop import new_click, parse_calls
from coach.agent.model import ModelError
from coach.metrics.changes import changed_sentences
from coach.metrics.overused import find_overused
from coach.metrics.morph import base_tag, tokenize

SCHEMA = {"type": "function", "function": {
    "name": "report_judgements",
    "description": "고친 문장이 각각 자연스러운지 판정한다. 고친 문장은 쓰지 않는다.",
    "parameters": {"type": "object", "properties": {
        "results": {"type": "array", "items": {"type": "object", "properties": {
            "number": {"type": "integer"},
            "natural": {"type": "boolean"},
            "reason": {"type": "string"},
            "strength": {"type": "string", "description": "이 문장에서 잘한 점 하나 (쉬운 말, 한 문장)"},
            "to_work_on": {"type": "string", "description": "더 다듬을 점 하나 (쉬운 말, 한 문장)"},
            "question": {"type": "string", "description": "어색할 때, 다시 생각하게 하는 질문 하나. "
                         "유행어는 그대로 쓰지 말고 쉬운 말로 풀어서 묻는다."},
            "part": {"type": "string", "description": "어색할 때, 걸리는 부분을 고친 문장에서 그대로 옮긴 세 어절 이하"},
            "alternatives": {"type": "array", "description": "어색할 때, 그 부분만 다르게 쓰는 틀 2~3개",
                             "items": {"type": "object", "properties": {
                                 "pattern": {"type": "string",
                                             "description": "글쓴이의 낱말은 …로 비워 둔 짧은 틀 (예: 느끼는 건 … 때문이다)"},
                                 "when": {"type": "string", "description": "언제 쓰는지 (예: 이유를 말할 때)"},
                             }, "required": ["pattern", "when"]}},
            "example": {"type": "string",
                        "description": "어색할 때, 글쓴이가 요청해야만 보여 주는 완성된 예시 문장 하나"},
        }, "required": ["number", "natural", "reason", "strength", "to_work_on"]}},
    }, "required": ["results"]},
}}
MAX_ALTERNATIVES = 3
FALLBACK_QUESTION = "소리 내어 읽었을 때 어느 부분이 걸리나요?"
UNCHANGED = "아직 고친 곳이 없어요."
STRICT = (
    "엄격하게 판정한다. 의심되면 natural=false로 한다. 다음 중 하나라도 있으면 natural=false: "
    "주어와 서술어의 호응이 어긋남, 조사·어미가 어색함, 같은 뜻이 겹침, 앞뒤 연결이 어색함, "
    "쓴 표현의 뜻과 문장이 맞지 않음.\n"
    "모든 문장에 strength(잘한 점 하나)와 to_work_on(더 다듬을 점 하나)을 쉬운 말로 한 문장씩 쓴다. "
    "'코드가 찾은 남은 표현'이 있으면 to_work_on에서 그것을 다룬다. "
    "두 칸에도 고친 문장이나 대신 쓴 말은 쓰지 않는다.\n"
)
TEACHING = (
    "어색한 문장(natural=false)에는 다음을 채운다.\n"
    "- part: 걸리는 부분. 고친 문장에서 세 어절 이하를 한 글자도 바꾸지 말고 그대로 옮긴다.\n"
    "- reason: 무엇이 왜 어색한지 쉬운 말로 설명한다 (예: 주어와 끝맺음이 맞지 않는다). "
    "고친 문장이나 대신 쓴 말은 쓰지 않는다. 틀과 예시는 reason이 아니라 각자의 칸에만 쓴다.\n"
    "- alternatives: 그 부분만 다르게 쓰는 틀 2~3개. 각각 pattern(글쓴이의 낱말은 …로 비워 둔 짧은 틀, "
    "예: 느끼는 건 … 때문이다)과 when(언제 쓰는지, 예: 이유를 말할 때). 문장 전체를 쓰지 않는다.\n"
    "- example: 완성된 예시 문장 하나(한 문장). 글쓴이가 버튼을 눌러야만 보이고, 글쓴이의 글에 "
    "저절로 들어가지 않는다. 이 항목에 한해 '예시 문장도 만들지 않는다'는 규칙의 예외다.\n"
    "- question: 다시 생각하게 하는 질문 하나. 글에 유행어나 속된 말(개꿀, 레전드 …)이 있어도 질문에 그대로 쓰지 않고 "
    "쉬운 말로 풀어서 묻는다 (예: “어떤 점이 개꿀이었어요?” 대신 “떡볶이의 어떤 점이 그렇게 좋았어요?”).\n"
    "자연스러운 문장은 part, alternatives, example을 비운다."
)
ONLY_DELETED = "지운 곳만 있어서 판정할 문장이 없어요."


def _lemmas(text: str) -> list:
    return [t.form for t in tokenize(text)
            if base_tag(t.tag)[:1] in {"N", "V", "M"} or base_tag(t.tag) == "XR"]


def expression_used(revised: str, entry: dict) -> bool:
    """True if some form of the headword appears, in order, with at most 3 words in between."""
    words = _lemmas(revised)
    for form in entry["variants"]:
        needed = _lemmas(form if form.endswith("다") else form + ".")
        if not needed:
            continue
        for start, word in enumerate(words):
            if word != needed[0]:
                continue
            position = start
            for target in needed[1:]:
                window = words[position + 1 : position + 5]
                if target not in window:
                    break
                position += 1 + window.index(target)
            else:
                return True
    return False


NOT_JUDGED = ("코치가 이 문장의 판정을 보내오지 않았어요. 글을 한 글자 고친 뒤 ‘판정 받기’를 다시 누르면 다시 받아요.")


def _not_judged(item: dict) -> dict:
    return {**item, "natural": None, "reason": NOT_JUDGED, "question": "",
            "strength": "", "to_work_on": "", "part": "", "alternatives": [], "example": "",
            "example_opened": False}


def _checked(item: dict, answer: dict, written: str, allowed: tuple, log) -> dict:
    """One sentence's judgement, with any wording written for the user removed."""
    if not isinstance(answer.get("natural"), bool) or not str(answer.get("reason") or "").strip():
        log.add("judge_sentence", "rejected", "A judgement came without a verdict or a reason.")
        return _not_judged(item)
    reason = str(answer["reason"]).strip()
    if check_message(reason, written, allowed):
        log.add("judge_sentence", "rejected", "The explanation wrote wording for the user.")
        reason = "(설명에 대신 쓴 문장이 있어 보여 주지 않아요.)"
    question = ""
    if not answer["natural"]:
        question = str(answer.get("question") or "").strip()
        if check_question(question, written):
            question = FALLBACK_QUESTION
        elif slang_in(question, item.get("leftover", [])):  # never quote slang back, on any card
            log.add("judge_sentence", "question replaced",
                    "The question repeats slang from the writing; ask in plain words instead.")
            question = FALLBACK_QUESTION
    advice = {}
    for field in ("strength", "to_work_on"):
        text = str(answer.get(field) or "").strip()
        if text and check_message(text, written, allowed):
            log.add("judge_sentence", f"{field} dropped", "The text writes wording for the user.")
            text = ""
        advice[field] = text
    if not advice["to_work_on"] and item["leftover"]:
        names = ", ".join(f"‘{name}’" for name in item["leftover"])
        advice["to_work_on"] = f"아직 남은 {names}을(를) 다른 말로 바꾸거나 빼 볼 수 있어요."
    part, alternatives, example = "", [], ""
    if not answer["natural"]:
        part, alternatives, example = _teaching(item, answer, written, log)
    log.add("judge_sentence", "natural" if answer["natural"] else "awkward", reason,
            used=item["used"])
    return {**item, "natural": answer["natural"], "reason": reason, "question": question,
            **advice, "part": part, "alternatives": alternatives, "example": example,
            "example_opened": False}


def _teaching(item: dict, answer: dict, written: str, log) -> tuple:
    """The part, the alternatives, and the hidden example. Each bad piece is dropped alone,
    so the reason is always shown."""
    part = str(answer.get("part") or "").strip()
    if part and (problem := check_part(part, item["sentence"])):
        log.add("judge_sentence", "part dropped", problem)
        part = ""
    alternatives = []
    asked = answer.get("alternatives")
    for alternative in (asked if isinstance(asked, list) else []):
        if problem := check_alternative(alternative, written):
            log.add("judge_sentence", "alternative dropped", problem)
        elif len(alternatives) < MAX_ALTERNATIVES:
            alternatives.append({"pattern": str(alternative["pattern"]).strip(),
                                 "when": str(alternative["when"]).strip()})
    example = str(answer.get("example") or "").strip()
    if example and (problem := check_example(example, item["sentence"])):
        log.add("judge_sentence", "example dropped", problem)
        example = ""
    if example:
        log.add("show_example", "offered", "A coach example was made in the same call and is "
                                           "kept hidden until the user asks for it.")
    return part, alternatives, example


def judge_revision(model, draft: str, revised: str, suggestions: list, log) -> dict:
    """Judge only the sentences the user changed, all in one model call."""
    result = {"revised": revised, "sentences": [], "message": "", "error": None}
    changed = changed_sentences(draft, revised)
    if not changed:
        same = revised.split() == draft.split()
        result["message"] = UNCHANGED if same else ONLY_DELETED
        log.add("judge_sentence", "unchanged" if same else "only deletions",
                "No sentence was edited or added, so the model was not asked.")
        return result

    entries = {e["headword"]: e for e in suggestions}
    for item in changed:
        item["used"] = [name for name, e in entries.items()
                        if expression_used(item["sentence"], e)]
        # Slang still in the changed sentence, found by code (the model is told, and the page shows it).
        item["leftover"] = [i["expression"] for i in find_overused(item["sentence"])["items"]
                            if i["type"] == "slang"]
    listing = "\n".join(
        f"{number}. 원래: {item['original'] or '(새 문장)'}\n   고친 문장: {item['sentence']}\n"
        f"   쓴 표현: " + (", ".join(
            f"{name} ({entries[name]['definition']})" for name in item["used"]) or "없음")
        + (f"\n   코드가 찾은 남은 표현: {', '.join(item['leftover'])}" if item["leftover"] else "")
        for number, item in enumerate(changed, 1))
    messages = [
        {"role": "system", "content": prompts.RULES +
         "\n지금 할 일: 번호가 붙은 고친 문장이 각각 자연스러운지 판정한다. "
         "report_judgements를 한 번 호출해 모든 번호에 답한다.\n" + STRICT + TEACHING},
        {"role": "user", "content": prompts.wrap("changed", listing)},
    ]
    new_click(model)
    try:
        calls = parse_calls(model.complete(messages, [SCHEMA]))
    except ModelError as error:
        log.add("judge_sentence", "failed", str(error))
        return {**result, "error": error.user_message}
    args = next((a for _, name, a in calls if name == "report_judgements" and a), {})
    answers = {a.get("number"): a for a in args.get("results") or [] if isinstance(a, dict)}
    if not any(number in answers for number in range(1, len(changed) + 1)):
        log.add("judge_sentence", "rejected", "The model did not return any judgement.")
        return {**result, "error": "판정을 받지 못했어요. 다시 시도해 주세요."}

    written = draft + "\n" + revised
    allowed = tuple(entries)
    result["sentences"] = [
        _checked(item, answers[n], written, allowed, log) if n in answers else _not_judged(item)
        for n, item in enumerate(changed, 1)]
    return result
