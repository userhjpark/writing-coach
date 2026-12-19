"""Tool-calling loop (week 5 style), at most three rounds per stage.

Only the tools listed for a stage can run. Free text from the model is never shown.
"""
import json

from coach.agent import prompts
from coach.note import friendly_note
from coach.agent.guard import check_message, check_proposal
from coach.agent.levels import (HIGHER, SLANG_MEANINGS, check_option, drop_options, is_slang,
                                target_phrases, usable_levels)
from coach.agent.model import ModelError
from coach.memory import MemoryStore
from coach.metrics.overused import listed_expressions
from coach.tools import ask_question, search_dictionary

MAX_ROUNDS = 3
LEVEL_NAMES = ["일상", "어른스럽게", "멋드러지게"]
MAX_QUERY = 30
NO_PICK = "이번엔 추천을 고르지 못했어요. 아래 직접 고쳐 쓰기는 그대로 쓸 수 있어요. 대답을 조금 바꿔서 다시 눌러 보세요."
FALLBACK_QUESTION = "이 글에서 가장 전하고 싶은 마음은 무엇인가요?"
CHOOSE_NOW = ("검색은 끝났습니다. 지금까지의 검색 결과에서 골라 suggest_expressions를 호출하세요. "
              "search_dictionary는 더 이상 쓸 수 없습니다.")

SUGGEST_SCHEMA = {"type": "function", "function": {
    "name": "suggest_expressions",
    "description": "사전에서 확인한 표현을 제안하고 끝낸다.",
    "parameters": {"type": "object", "properties": {
        "suggestions": {"type": "array", "items": {"type": "object", "properties": {
            "target_code": {"type": "string"},
            "level": {"type": "string", "enum": LEVEL_NAMES},
            "replaces": {"type": "string",
                         "description": "바꿀 구절을 글에서 그대로 옮긴 것 (예: 진짜 피곤했다)"},
        }, "required": ["target_code", "level", "replaces"]}},
        "reason": {"type": "string"},
    }, "required": ["suggestions", "reason"]},
}}


PROPOSAL_SCHEMA = {"type": "array", "items": {"type": "object", "properties": {
    "replaces": {"type": "string", "description": "바꿀 구절을 글에서 그대로 옮긴 것"},
    "expression": {"type": "string", "description": "사전에 없는 문학적 표현 조각 (문장 아님, 네 어절 이하)"},
    "reason": {"type": "string", "description": "왜 그 이미지가 어울리는지 한 문장"},
}, "required": ["replaces", "expression", "reason"]}}
MAX_PROPOSALS_PER_PHRASE = 2


def suggest_schema(literary: bool) -> dict:
    """suggest_expressions; at 문학처럼 it also accepts the agent's own fragments."""
    if not literary:
        return SUGGEST_SCHEMA
    schema = json.loads(json.dumps(SUGGEST_SCHEMA))
    schema["function"]["parameters"]["properties"]["own_proposals"] = PROPOSAL_SCHEMA
    return schema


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


def new_click(model):
    """Each stage is one button press, which has its own call limit."""
    getattr(model, "new_click", lambda: None)()


def _run(model, messages, schemas_for_round, handle, step, log, closing=lambda: "") -> dict | None:
    """Call the model until `handle` returns a final result. None if it never does."""
    for number in range(1, MAX_ROUNDS + 1):
        schemas = schemas_for_round(number)
        allowed = {s["function"]["name"] for s in schemas}
        if (allowed == {"suggest_expressions"}
                and not str(messages[-1].get("content")).startswith(CHOOSE_NOW)):
            messages.append({"role": "user", "content": CHOOSE_NOW + closing()})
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


def _found_line(findings: dict) -> str:
    items = findings["items"]
    if not items:
        return "코드가 찾은 유행어·반복 표현: 없음"
    return "코드가 찾은 유행어·반복 표현: " + ", ".join(
        f"{i['expression']}({i['count']}번)" for i in items)


def _loanword_note(target: dict, by_word: dict) -> str:
    """For a loanword (디깅): look for the same meaning in Korean, 다듬은 말 first when the list has one."""
    if target.get("kind") != "loanword":
        return ""
    item = by_word.get(target["word"], {})
    note = " → 외래어. 같은 뜻의 우리말을 검색"
    if item.get("means"):
        note += f" (예: {item['means']})"
    if item.get("refined"):
        note += f". 국립국어원 다듬은 말이 있으면 먼저 검색: {', '.join(item['refined'])}"
    return note


def question_stage(model, draft: str, findings: dict, log) -> dict:
    """The coach always asks one deepening question; the model cannot skip it or pass.

    Only ask_question is offered, so the question is never skipped because the draft looks
    concrete. The choice and its reason go to the log.
    """
    log.add("find_overused", "detected", findings["reason"])
    new_click(model)
    messages = [
        {"role": "system", "content": prompts.QUESTION},
        {"role": "user", "content": prompts.wrap("writing", draft) + "\n" + _found_line(findings)},
    ]

    def handle(name, args):
        slang = [i["expression"] for i in findings["items"] if is_slang(i["expression"])]
        result = ask_question.ask_question(
            str(args.get("question", "")), str(args.get("about", "")),
            str(args.get("reason", "")), draft, slang)
        if not result["ok"]:
            log.add("ask_question", "rejected", result["error"],
                    blocked_text=str(args.get("question", ""))[:200])
            return result, None
        reason = safe_reason(args["reason"], draft)
        # the log keeps the model's full reason; the page shows a short, friendly note made from it
        note = friendly_note("" if reason.startswith("(") else reason, result["about"], draft)
        log.add("ask_question", "asked", reason)
        log.add("choose_action", "ask", reason, note=note)
        return result, {**result, "action": "ask"}

    error = None
    try:
        result = _run(model, messages, lambda n: [ask_question.SCHEMA], handle, "ask_question", log)
    except ModelError as problem:
        log.add("ask_question", "failed", str(problem))
        result, error = None, problem.user_message
    if result is None:
        log.add("ask_question", "fallback",
                "No acceptable question from the model, so a fixed question without quotes is asked.")
        log.add("choose_action", "ask", "The model gave no usable question, so a fixed one is asked.")
        return {"action": "ask", "question": FALLBACK_QUESTION, "about": "", "error": error}
    return {"action": "ask", "question": result["question"], "about": result["about"],
            "error": None}


def suggestion_stage(model, dictionary, draft: str, findings: dict, answer: str, log,
                     taken: dict | None = None, blocked: set | None = None,
                     situation: str | None = None) -> dict:
    """`taken` (headword -> phrase) lasts a whole session, so no expression is used twice.
    `blocked` holds every spelling of the expressions the user does not want to see. A caller that
    passes nothing gets the default list, so no script can forget it (R3″); a caller's own list,
    even an empty one, replaces the default."""
    literary = situation == "멋드러지게"  # only then may the agent add fragments of its own
    taken = {} if taken is None else taken
    blocked = MemoryStore().blocked_forms() if blocked is None else blocked
    expressions = [i["expression"] for i in findings["items"]]
    targets = target_phrases(draft, findings)
    hints = drop_options([], draft, findings)
    has_slang = any(is_slang(t["word"]) or t.get("kind") == "loanword" for t in targets)
    by_word = {i["expression"]: i for i in findings["items"]}

    def levels_for(entry):
        return usable_levels(entry, has_slang)
    if not targets:
        log.add("suggest_expressions", "skipped",
                "Nothing was detected, so there is no phrase to improve." if not expressions else
                "Only function words or repeated nouns were found, so there is no phrase to replace.")
        return {"suggestions": [], "drops": hints, "proposals": [], "error": None}
    new_click(model)
    messages = [
        {"role": "system", "content": prompts.suggestion(literary)},
        {"role": "user", "content": "\n".join([
            prompts.wrap("writing", draft),
            prompts.wrap("answer", answer),
            "바꿀 구절 (중요한 순서). 괄호 안의 말 자체가 아니라 구절 전체의 뜻을 나타내는 말을 검색한다:",
            prompts.wrap("phrases", "\n".join(
                f"- {t['phrase']} ({t['word']})" + (
                    f" → 유행어의 뜻을 나타내는 말을 검색 (예: {SLANG_MEANINGS[t['word']]})"
                    if t["word"] in SLANG_MEANINGS else "") + _loanword_note(t, by_word)
                for t in targets) or "없음"),
        ])},
    ]
    found = {}  # target_code -> dictionary entry; only these can be suggested
    overused = listed_expressions() | set(expressions)
    rounds = {"now": 0}
    held = {}  # valid options kept while the model is asked for a 멋드러지게 one
    proposals = []  # the agent's own fragments (not from the dictionary), kept apart from suggestions

    def finish(chosen: dict, reason: str) -> dict:
        """Only phrases with an option above 일상 are shown."""
        upgraded = {o["replaces"] for o in chosen.values() if o["level"] in HIGHER}
        if upgraded != {o["replaces"] for o in chosen.values()}:
            log.add("suggest_expressions", "left out",
                    "A phrase had only a 일상 option, which is not shown alone.")
        kept = sorted((o for o in chosen.values() if o["replaces"] in upgraded),
                      key=lambda o: (draft.find(o["replaces"]), LEVEL_NAMES.index(o["level"])))
        log.add("suggest_expressions", "suggested", reason,
                target_codes=[o["target_code"] for o in kept])
        taken.update({o["headword"]: o["replaces"] for o in kept})
        phrases = list(dict.fromkeys(o["replaces"] for o in kept))
        return {"suggestions": kept, "drops": drop_options(phrases, draft, findings),
                "proposals": list(proposals), "error": None}

    def choices() -> str:
        """The only codes that can be submitted, so the model does not make any up."""
        lines = [f"{code} {e['headword']} ({', '.join(levels_for(e))})"
                 for code, e in found.items() if levels_for(e)]
        return "\n고를 수 있는 target_code:\n" + "\n".join(lines) if lines else ""

    def collect_proposals(asked):
        """Keep each valid fragment alone; a bad one is dropped and logged."""
        for item in (asked if isinstance(asked, list) else []):
            item = item if isinstance(item, dict) else {}
            phrase, expression = str(item.get("replaces") or "").strip(), str(item.get("expression") or "").strip()
            why = str(item.get("reason") or "").strip()
            problem = (None if phrase in {t["phrase"] for t in targets}
                       else "'replaces' is not one of the marked phrases.")
            problem = problem or ("The proposal has no reason." if not why else None)
            problem = problem or check_proposal(expression, phrase, draft)
            problem = problem or ("The proposal is on the user's don't-want list." if expression in blocked else None)
            if not problem and any(p["expression"] == expression for p in proposals):
                continue  # the same fragment again
            if not problem and sum(p["replaces"] == phrase for p in proposals) >= MAX_PROPOSALS_PER_PHRASE:
                problem = "Only two proposals are kept for one phrase."
            if problem:
                log.add("suggest_expressions", "ai proposal rejected", problem)
                continue
            reason = safe_reason(why, draft)
            proposals.append({"replaces": phrase, "expression": expression, "reason": reason})
            log.add("suggest_expressions", "ai proposal", reason, expression=expression)

    def handle(name, args):
        reason = safe_reason(args.get("reason"), draft)
        if not str(args.get("reason") or "").strip():
            log.add(name, "rejected", "The call had no reason.")
            return {"error": "A reason is required."}, None
        if name == "search_dictionary":
            query = str(args.get("query", ""))
            if query.strip() in overused:
                log.add(name, "rejected", "The query was an overused word itself, not the "
                                          "meaning of its phrase.")
                return {"error": "그 말 자체는 검색하지 않습니다. 구절의 뜻(예: 피곤하다, 맛있다)을 "
                                 "나타내는 다른 말이나 관용구를 검색하세요."}, None
            if len(query) > MAX_QUERY:
                log.add(name, "rejected", "The query was a sentence, not an expression.")
                return {"error": "Search for a word or a short expression."}, None
            output = search_dictionary.search_dictionary(
                dictionary, query, str(args.get("kind", "word")), str(args.get("by") or "headword"))
            unwanted = [r for r in output["results"]
                        if blocked & {*r["variants"], r["headword"]}]
            if unwanted:
                log.add(name, "rejected", "A result was on the user's don't-want list, so it "
                                          "is not offered.")
            usable = [r for r in output["results"]
                      if not overused & set(r["variants"]) and r not in unwanted]
            found.update({r["target_code"]: r for r in usable})
            log.add(name, "searched", reason, query=query,
                    results=len(usable), error=output["error"])
            slim = [{**{k: r[k] for k in ("target_code", "kind", "headword", "definition",
                                          "examples")},
                     **({"via": r["via"]} if r.get("via") else {}),
                     "usable_for": levels_for(r)}
                    for r in usable]
            reply = {"results": slim, "error": output["error"]}
            if len(usable) < len(output["results"]) - len(unwanted):
                log.add(name, "rejected", "A result was an overused word itself, "
                                          "so it cannot be its own replacement.")
                reply["note"] = "글에서 너무 많이 쓴 말은 제안할 수 없어요. 대신할 다른 말을 검색하세요."
            return reply, None

        if literary:
            collect_proposals(args.get("own_proposals"))
        wanted = args.get("suggestions")
        wanted = wanted if isinstance(wanted, list) else []
        chosen = dict(held)
        for item in wanted:
            if not isinstance(item, dict):
                continue
            code, level = str(item.get("target_code")), item.get("level")
            phrase = str(item.get("replaces") or "").strip()
            if code not in found or level not in LEVEL_NAMES:
                problem = "Not among the dictionary results, or an unknown level."
            else:
                problem = check_option(found[code], level, phrase, draft, findings)
                word = found[code]["headword"]
                owners = {**taken, **{o["headword"]: o["replaces"] for o in chosen.values()}}
                if not problem and owners.get(word, phrase) != phrase:
                    problem = "This expression was already suggested for another phrase."
            if problem:
                log.add(name, "rejected", problem, target_code=code, level=str(level))
                continue
            chosen[(code, phrase)] = {**found[code], "level": level, "replaces": phrase}

        # Phrases without an option above 일상 are left out; the rest are kept as they are.
        upgraded = {o["replaces"] for o in chosen.values() if o["level"] in HIGHER}
        last = rounds["now"] == MAX_ROUNDS
        if wanted and not upgraded:
            log.add(name, "rejected", "No valid 어른스럽게 or 멋드러지게 option for any phrase.")
            return {"error": "No valid 어른스럽게 or 멋드러지게 option. Use only the listed "
                             "target_code values, at a level they are usable for."}, None

        fancy = {o["replaces"] for o in chosen.values() if o["level"] == "멋드러지게"}
        used = {o["target_code"] for o in chosen.values()}
        candidates = [{"target_code": code, "headword": e["headword"], "definition": e["definition"]}
                      for code, e in found.items()
                      if code not in used and "멋드러지게" in levels_for(e)]
        if upgraded - fancy and candidates and not held and not last:
            held.update(chosen)
            log.add(name, "asked again", "A phrase has no 멋드러지게 option, but the dictionary "
                                         "results include idioms or proverbs.")
            return {"note": "지금 고른 것은 저장했습니다. 아래 candidates 중에 구절의 뜻에 맞고 "
                            "흔하지 않거나 문학적인 것이 있으면 멋드러지게로 추가해 "
                            "suggest_expressions를 다시 호출하세요. 맞는 것이 없으면 그대로 호출하세요.",
                    "phrases_without_멋드러지게": sorted(upgraded - fancy),
                    "candidates": candidates}, None
        return {"ok": True}, finish(chosen, reason)

    def schemas(number):
        rounds["now"] = number
        # The model tends to keep searching, so stop once it has something to choose from.
        enough = any(HIGHER & set(levels_for(entry)) for entry in found.values())
        if number == MAX_ROUNDS or enough:
            return [suggest_schema(literary)]
        return [search_dictionary.SCHEMA, suggest_schema(literary)]

    try:
        result = _run(model, messages, schemas, handle, "suggest_expressions", log, choices)
    except ModelError as error:
        log.add("suggest_expressions", "failed", str(error))
        if not held:
            return {"suggestions": [], "drops": hints, "proposals": [], "error": error.user_message}
        result = None
    if result is None and held:
        result = finish(held, "No 멋드러지게 option followed, so the earlier choices are shown.")
    if result is None:
        usable = sum(1 for entry in found.values() if HIGHER & set(levels_for(entry)))
        log.add("suggest_expressions", "gave up",
                f"The model did not choose within {MAX_ROUNDS} rounds, although {len(found)} dictionary "
                f"results were found and {usable} were usable at a level above 일상.")
        return {"suggestions": [], "drops": hints, "proposals": [], "error": NO_PICK}
    if not result["suggestions"] and not result["proposals"]:
        log.add("suggest_expressions", "no suggestions",
                "The model's choice had no option that can be shown: it was empty, or every phrase "
                "had only a 일상 option.")
        return {**result, "error": NO_PICK}
    return result
