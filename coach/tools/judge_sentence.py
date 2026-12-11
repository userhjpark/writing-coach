"""Are the changed sentences natural? Code finds the changes and the expressions used."""
from coach.agent import prompts
from coach.agent.guard import check_message, check_question
from coach.agent.loop import new_click, parse_calls
from coach.agent.model import ModelError
from coach.metrics.changes import changed_sentences
from coach.metrics.morph import base_tag, tokenize

SCHEMA = {"type": "function", "function": {
    "name": "report_judgements",
    "description": "고친 문장이 각각 자연스러운지 판정한다. 고친 문장은 쓰지 않는다.",
    "parameters": {"type": "object", "properties": {
        "results": {"type": "array", "items": {"type": "object", "properties": {
            "number": {"type": "integer"},
            "natural": {"type": "boolean"},
            "reason": {"type": "string"},
            "question": {"type": "string", "description": "어색할 때, 다시 생각하게 하는 질문 하나"},
        }, "required": ["number", "natural", "reason"]}},
    }, "required": ["results"]},
}}
FALLBACK_QUESTION = "소리 내어 읽었을 때 어느 부분이 걸리나요?"
UNCHANGED = "아직 고친 곳이 없어요."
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


def _not_judged(item: dict) -> dict:
    return {**item, "natural": None, "reason": "이 문장은 판정을 받지 못했어요.", "question": ""}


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
    log.add("judge_sentence", "natural" if answer["natural"] else "awkward", reason,
            used=item["used"])
    return {**item, "natural": answer["natural"], "reason": reason, "question": question}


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
    listing = "\n".join(
        f"{number}. 원래: {item['original'] or '(새 문장)'}\n   고친 문장: {item['sentence']}\n"
        f"   쓴 표현: " + (", ".join(
            f"{name} ({entries[name]['definition']})" for name in item["used"]) or "없음")
        for number, item in enumerate(changed, 1))
    messages = [
        {"role": "system", "content": prompts.RULES +
         "\n지금 할 일: 번호가 붙은 고친 문장이 각각 자연스러운지 판정한다. "
         "report_judgements를 한 번 호출해 모든 번호에 답한다."},
        {"role": "user", "content": prompts.wrap("changed", listing)},
    ]
    new_click(model)
    try:
        calls = parse_calls(model.complete(messages, [SCHEMA]))
    except ModelError as error:
        log.add("judge_sentence", "failed", str(error))
        return {**result, "error": str(error)}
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
