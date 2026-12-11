"""Tool-calling loop (week 5 style), at most three rounds per stage.

Only the tools listed for a stage can run. Free text from the model is never shown.
"""
import json

from coach.agent import prompts
from coach.agent.guard import check_message
from coach.agent.model import ModelError
from coach.metrics.overused import listed_expressions
from coach.tools import ask_question, search_dictionary

MAX_ROUNDS = 3
LEVEL_NAMES = ["일상", "어른스럽게", "멋드러지게"]
MAX_QUERY = 30

SUGGEST_SCHEMA = {"type": "function", "function": {
    "name": "suggest_expressions",
    "description": "사전에서 확인한 표현을 제안하고 끝낸다.",
    "parameters": {"type": "object", "properties": {
        "suggestions": {"type": "array", "items": {"type": "object", "properties": {
            "target_code": {"type": "string"},
            "level": {"type": "string", "enum": LEVEL_NAMES},
            "replaces": {"type": "string", "description": "글에서 바꿀 부분을 그대로 옮긴 것"},
        }, "required": ["target_code", "level"]}},
        "reason": {"type": "string"},
    }, "required": ["suggestions", "reason"]},
}}


def safe_reason(reason: str, draft: str) -> str:
    """The model's reason is shown in the log, so it is checked like any other model text."""
    reason = str(reason or "").strip()
    if not reason:
        return "(no reason given)"
    return "(reason withheld by the guard)" if check_message(reason, draft) else reason


def parse_calls(message: dict) -> list:
    """[(id, name, arguments dict or None)]"""
    calls = []
    for item in message.get("tool_calls") or []:
        try:
            arguments = json.loads(item["function"]["arguments"] or "{}")
            name = item["function"]["name"]
        except (KeyError, TypeError, ValueError):
            arguments, name = None, "?"
        calls.append((item.get("id", "?"), name,
                      arguments if isinstance(arguments, dict) else None))
    return calls


def _run(model, messages, schemas_for_round, handle, step, log) -> dict | None:
    """Call the model until `handle` returns a final result. None if it never does."""
    for number in range(1, MAX_ROUNDS + 1):
        schemas = schemas_for_round(number)
        allowed = {s["function"]["name"] for s in schemas}
        message = model.complete(messages, schemas)
        calls = parse_calls(message)
        if not calls:
            log.add(step, "rejected", "The model replied with text instead of a tool call; "
                                      "the text was discarded.")
            messages.append({"role": "user", "content": "도구를 호출해서 답해 주세요."})
            continue
        messages.append({"role": "assistant", "content": "", "tool_calls": message["tool_calls"]})
        final = None
        for call_id, name, arguments in calls:
            if name not in allowed or arguments is None:
                log.add(step, "rejected", "The model called a tool that is not allowed at this "
                                          "step, or sent unreadable arguments.")
                output = {"error": f"Only these tools are available: {', '.join(sorted(allowed))}"}
            else:
                output, result = handle(name, arguments)
                final = final or result
            messages.append({"role": "tool", "tool_call_id": call_id,
                             "content": json.dumps(output, ensure_ascii=False)})
        if final is not None:
            return final
    return None


def question_stage(model, draft: str, findings: dict, log) -> dict:
    log.add("find_overused", "detected", findings["reason"])
    messages = [
        {"role": "system", "content": prompts.QUESTION},
        {"role": "user", "content": prompts.wrap("writing", draft)},
    ]

    def handle(name, args):
        result = ask_question.ask_question(
            str(args.get("question", "")), str(args.get("about", "")),
            str(args.get("reason", "")), draft)
        if not result["ok"]:
            log.add("ask_question", "rejected", result["error"])
            return result, None
        log.add("ask_question", "asked", safe_reason(args["reason"], draft))
        return result, result

    try:
        result = _run(model, messages, lambda n: [ask_question.SCHEMA], handle,
                      "ask_question", log)
    except ModelError as error:
        log.add("ask_question", "failed", str(error))
        return {"question": None, "about": "", "error": str(error)}
    if result is None:
        error = "코치가 쓸 만한 질문을 만들지 못했어요."
        log.add("ask_question", "gave up", "No acceptable question within three rounds.")
        return {"question": None, "about": "", "error": error}
    return {"question": result["question"], "about": result["about"], "error": None}


def suggestion_stage(model, dictionary, draft: str, findings: dict, answer: str, log) -> dict:
    expressions = [i["expression"] for i in findings["items"]]
    messages = [
        {"role": "system", "content": prompts.suggestion()},
        {"role": "user", "content": "\n".join([
            prompts.wrap("writing", draft),
            prompts.wrap("answer", answer),
            "코드가 찾은 유행어·반복 표현: " + (", ".join(expressions) or "없음"),
        ])},
    ]
    found = {}  # target_code -> dictionary entry; only these can be suggested
    overused = listed_expressions() | set(expressions)

    def handle(name, args):
        reason = safe_reason(args.get("reason"), draft)
        if not str(args.get("reason") or "").strip():
            log.add(name, "rejected", "The call had no reason.")
            return {"error": "A reason is required."}, None
        if name == "search_dictionary":
            query = str(args.get("query", ""))
            if len(query) > MAX_QUERY:
                log.add(name, "rejected", "The query was a sentence, not an expression.")
                return {"error": "Search for a word or a short expression."}, None
            output = search_dictionary.search_dictionary(
                dictionary, query, str(args.get("kind", "word")))
            usable = [r for r in output["results"] if not overused & set(r["variants"])]
            found.update({r["target_code"]: r for r in usable})
            log.add(name, "searched", reason, query=query,
                    results=len(usable), error=output["error"])
            slim = [{k: r[k] for k in ("target_code", "headword", "definition", "examples")}
                    for r in usable]
            reply = {"results": slim, "error": output["error"]}
            if len(usable) < len(output["results"]):
                log.add(name, "rejected", "A result was an overused word itself, "
                                          "so it cannot be its own replacement.")
                reply["note"] = "글에서 너무 많이 쓴 말은 제안할 수 없어요. 대신할 다른 말을 검색하세요."
            return reply, None

        wanted = args.get("suggestions")
        wanted = wanted if isinstance(wanted, list) else []
        chosen = {}
        for item in wanted:
            if not isinstance(item, dict):
                continue
            code, level = str(item.get("target_code")), item.get("level")
            if code not in found or level not in LEVEL_NAMES:
                log.add(name, "rejected", "A suggestion was not among the dictionary results, "
                                          "or had an unknown level.")
                continue
            replaces = str(item.get("replaces") or "")
            chosen[code] = {**found[code], "level": level,
                            "replaces": replaces if replaces in draft else ""}
        if wanted and not chosen:
            return {"error": "Use only target_code values from search results."}, None
        log.add(name, "suggested", reason, target_codes=list(chosen))
        return {"ok": True}, {"suggestions": list(chosen.values())}

    def schemas(number):
        if number == MAX_ROUNDS:
            return [SUGGEST_SCHEMA]
        return [search_dictionary.SCHEMA, SUGGEST_SCHEMA]

    try:
        result = _run(model, messages, schemas, handle, "suggest_expressions", log)
    except ModelError as error:
        log.add("suggest_expressions", "failed", str(error))
        return {"suggestions": [], "error": str(error)}
    if result is None:
        log.add("suggest_expressions", "gave up", "No valid suggestion within three rounds.")
        return {"suggestions": [], "error": "사전에서 확인된 표현을 고르지 못했어요."}
    return {**result, "error": None}
