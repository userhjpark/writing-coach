"""Is the rewrite natural? Whether the expression was used is checked by code."""
from coach.agent import prompts
from coach.agent.guard import check_message, check_question
from coach.agent.loop import new_click, parse_calls
from coach.agent.model import ModelError
from coach.metrics.morph import base_tag, sentence_containing, tokenize

SCHEMA = {"type": "function", "function": {
    "name": "report_judgement",
    "description": "고쳐 쓴 문장이 자연스러운지 판정한다. 고친 문장은 쓰지 않는다.",
    "parameters": {"type": "object", "properties": {
        "natural": {"type": "boolean"},
        "reason": {"type": "string"},
        "question": {"type": "string", "description": "어색할 때, 다시 생각하게 하는 질문 하나"},
    }, "required": ["natural", "reason"]},
}}
FALLBACK_QUESTION = "소리 내어 읽었을 때 어느 부분이 걸리나요?"
UNCHANGED = "아직 고른 표현을 쓰지 않았어요."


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


def judge_sentence(model, original: str, revised: str, entry: dict | None, log) -> dict:
    used = expression_used(revised, entry) if entry else None
    result = {"natural": None, "expression_used": used, "reason": "", "question": "", "error": None}
    mine = sentence_containing(original, entry.get("replaces", "")) if entry else ""
    if mine and revised.split() == mine.split():
        log.add("judge_sentence", "unchanged",
                "The sentence is the same as in the draft, so the model was not asked.")
        return {**result, "reason": UNCHANGED, "unchanged": True}
    about = f"넣으려는 표현: {entry['headword']} ({entry['definition']})\n" if entry else ""
    messages = [
        {"role": "system", "content": prompts.RULES +
         "\n지금 할 일: <revised> 글이 자연스러운지 판정한다. report_judgement를 호출한다."},
        {"role": "user", "content": about + prompts.wrap("writing", original) + "\n"
                                    + prompts.wrap("revised", revised)},
    ]
    new_click(model)
    try:
        calls = parse_calls(model.complete(messages, [SCHEMA]))
    except ModelError as error:
        log.add("judge_sentence", "failed", str(error))
        return {**result, "error": str(error)}
    args = next((a for _, name, a in calls if name == "report_judgement" and a), None)
    if not args or not isinstance(args.get("natural"), bool) or not str(args.get("reason", "")).strip():
        log.add("judge_sentence", "rejected", "The model did not return a judgement with a reason.")
        return {**result, "error": "판정을 받지 못했어요. 다시 시도해 주세요."}

    written = original + "\n" + revised
    allowed = (entry["headword"],) if entry else ()
    reason = str(args["reason"]).strip()
    if check_message(reason, written, allowed):
        log.add("judge_sentence", "rejected", "The explanation wrote wording for the user.")
        reason = "(설명에 대신 쓴 문장이 있어 보여 주지 않아요.)"
    question = ""
    if not args["natural"]:
        question = str(args.get("question") or "").strip()
        if check_question(question, written):
            question = FALLBACK_QUESTION
    log.add("judge_sentence", "natural" if args["natural"] else "awkward", reason,
            expression_used=used)
    return {**result, "natural": args["natural"], "reason": reason, "question": question}
