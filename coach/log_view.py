"""How the decision log is shown on the page ("코치의 판단 기록"): natural Korean sentences.

The log itself (log.entries and records/decisions.jsonl) stays English. `describe(entry)` only changes the
line that is displayed. A reason is looked up in three places, in this order:
1. REASONS: the fixed English reasons the code writes, each with its Korean sentence;
2. PATTERNS: English reasons built from numbers or names (counts, HTTP statuses, error names);
3. TEMPLATES: reasons the model wrote in Korean, kept word for word inside a sentence about the step.
A reason that is in none of them is shown in English as it is. Nothing here can raise: a damaged entry is shown
as plainly as possible.
"""
import re

from coach.korean import obj
from coach.situation import ui_text

HANGUL = re.compile(r"[가-힣]")
# What the code writes in place of a reason it cannot show (loop.safe_reason).
WITHHELD = "(reason withheld by the guard)"
NO_REASON = "(no reason given)"
PLACEHOLDERS = {
    WITHHELD: "이유에 내가 쓸 문장을 대신 만들어 주는 말이 들어 있어서, 이유는 가려 뒀어요.",
    NO_REASON: "코치가 이유를 적지 않았어요.",
}

REASONS = {
    # the loop's own checks
    "The question repeats slang from the writing; ask in plain words instead.":
        "질문이 글에 있는 유행어를 그대로 따라 써서 받아들이지 않았어요. 쉬운 말로 풀어서 물어야 해요.",
    "The model replied with text instead of a tool call; the text was discarded.":
        "모델이 도구를 부르지 않고 글로만 답해서, 그 글은 버렸어요.",
    "The model called a tool that is not allowed at this step, or sent unreadable arguments.":
        "모델이 이 단계에서 쓸 수 없는 도구를 불렀거나 읽을 수 없는 값을 보내서, 받아들이지 않았어요.",
    "No acceptable question from the model, so a fixed question without quotes is asked.":
        "모델이 쓸 만한 질문을 내지 못해서, 내 글을 따오지 않은 정해진 질문을 했어요.",
    "The model gave no usable question, so a fixed one is asked.":
        "모델이 쓸 만한 질문을 주지 않아서, 정해 둔 질문으로 먼저 물어봤어요.",
    "Nothing was detected, so there is no phrase to improve.":
        "찾아낸 표현이 없어서, 고칠 구절도 없었어요.",
    "Only function words or repeated nouns were found, so there is no phrase to replace.":
        "조사 같은 말이나 되풀이된 명사만 찾아냈어서, 바꿀 구절이 없었어요.",
    "A phrase had only a 일상 option, which is not shown alone.":
        "어떤 구절은 일상 수준 표현만 있어서, 혼자서는 보여 주지 않고 뺐어요.",
    "No 멋드러지게 option followed, so the earlier choices are shown.":
        "멋드러지게 수준 표현이 더 나오지 않아서, 먼저 고른 표현을 그대로 보여 줬어요.",
    "The model's choice had no option that can be shown: it was empty, or every phrase had only a 일상 option.":
        "모델이 고른 것 중에 보여 줄 수 있는 표현이 없었어요. 비어 있었거나, 모든 구절에 일상 수준 표현만 있었어요.",
    "The call had no reason.": "호출에 이유가 없어서 받아들이지 않았어요.",
    "A reason is required.": "이유가 꼭 있어야 해서, 이유 없는 호출은 받아들이지 않았어요.",
    "The query was an overused word itself, not the meaning of its phrase.":
        "검색어가 너무 많이 쓴 그 말 자체여서 받아들이지 않았어요. 구절의 뜻을 검색해야 해요.",
    "The query was a sentence, not an expression.": "검색어가 표현이 아니라 문장이어서 받아들이지 않았어요.",
    "A result was on the user's don't-want list, so it is not offered.":
        "검색 결과 중에 ‘원하지 않는 표현’ 목록에 있는 것이 있어서, 그것은 제안하지 않았어요.",
    "A result was an overused word itself, so it cannot be its own replacement.":
        "검색 결과 중에 너무 많이 쓴 말 자체가 있었는데, 자기 자신을 대신할 수는 없어서 뺐어요.",
    "Not among the dictionary results, or an unknown level.":
        "사전 검색 결과에 없는 표현이거나 알 수 없는 수준이라서 받아들이지 않았어요.",
    "This expression was already suggested for another phrase.":
        "이 표현은 이미 다른 구절에 제안했어서 받아들이지 않았어요.",
    "No valid 어른스럽게 or 멋드러지게 option for any phrase.":
        "어떤 구절에도 쓸 수 있는 어른스럽게나 멋드러지게 표현이 없어서 받아들이지 않았어요.",
    "A phrase has no 멋드러지게 option, but the dictionary results include idioms or proverbs.":
        "어떤 구절에 멋드러지게 표현이 없는데 사전 결과에 관용구나 속담이 있어서, 한 번 더 골라 달라고 했어요.",
    "'replaces' is not one of the marked phrases.": "제안이 표시된 구절이 아닌 곳을 가리켜서 받아들이지 않았어요.",
    "The proposal has no reason.": "제안에 이유가 없어서 받아들이지 않았어요.",
    "The proposal is on the user's don't-want list.": "제안한 표현이 ‘원하지 않는 표현’ 목록에 있어서 받아들이지 않았어요.",
    "Only two proposals are kept for one phrase.": "한 구절에는 제안을 둘까지만 남기기로 해서, 나머지는 받아들이지 않았어요.",
    # the level checks
    "No expression was detected, so there is no phrase to replace.": "찾아낸 표현이 없어서, 바꿀 구절이 없었어요.",
    "'replaces' must be a phrase copied from the writing that contains an overused word together with the words it belongs to.":
        "바꿀 구절은 내 글에서 그대로 가져온, 많이 쓴 말과 그 말에 붙은 말을 함께 담은 구절이어야 해서 받아들이지 않았어요.",
    "The dictionary has no example for this expression.": "사전에 이 표현의 예문이 없어서 받아들이지 않았어요.",
    "That word is already in the phrase.": "그 말이 이미 그 구절에 들어 있어서 받아들이지 않았어요.",
    "A plain intensifier is allowed only at 일상.": "평범한 강조 표현은 일상 수준에서만 쓸 수 있어서 받아들이지 않았어요.",
    "A near-synonym of the same word is not allowed above 일상.":
        "같은 말의 비슷한말은 일상보다 높은 수준에서는 쓸 수 없어서 받아들이지 않았어요.",
    "어른스럽게 needs a verb or adjective (a word ending in 다), or an everyday idiom.":
        "어른스럽게 수준에는 동사나 형용사(다로 끝나는 말)나 일상적인 관용구가 필요해서 받아들이지 않았어요.",
    "멋드러지게 needs an idiom or proverb.": "멋드러지게 수준에는 관용구나 속담이 필요해서 받아들이지 않았어요.",
    # the guard: questions, feedback text, hints, examples, proposals
    "The text is too long for feedback.": "글이 피드백으로 쓰기에는 너무 길어서 받아들이지 않았어요.",
    "The text offers wording for the user.": "글이 내가 쓸 문장을 대신 만들어 주고 있어서 받아들이지 않았어요.",
    "It must be exactly one question ending in '?'.": "물음표로 끝나는 질문 하나여야 해서 받아들이지 않았어요.",
    "The question is too long.": "질문이 너무 길어서 받아들이지 않았어요.",
    "The text quotes a sentence the user did not write.": "글이 내가 쓰지 않은 문장을 따와서 받아들이지 않았어요.",
    "The text rephrases the user's sentence.": "글이 내 문장을 다르게 고쳐 쓰고 있어서 받아들이지 않았어요.",
    "No part was given.": "걸리는 부분이 주어지지 않아서 받아들이지 않았어요.",
    "The part is longer than three words.": "걸리는 부분이 세 어절보다 길어서 받아들이지 않았어요.",
    "The part is not in the sentence.": "걸리는 부분이 그 문장에 없어서 받아들이지 않았어요.",
    "The alternative is not a pattern with a 'when'.": "대안이 ‘언제 쓰는지’가 붙은 틀이 아니어서 받아들이지 않았어요.",
    "An alternative needs a pattern and when to use it.": "대안에는 틀과 언제 쓰는지가 모두 필요해서 받아들이지 않았어요.",
    "The alternative is too long to be a frame.": "대안이 틀이라고 하기에는 너무 길어서 받아들이지 않았어요.",
    "The pattern has no … where the user's words go, so it may be a whole sentence.":
        "틀에 내 말이 들어갈 …가 없어서, 문장 전체일 수 있어 받아들이지 않았어요.",
    "The pattern copies too many of the user's own words.": "틀이 내 글의 말을 너무 많이 따와서 받아들이지 않았어요.",
    "The 'when' text writes wording for the user.": "‘언제 쓰는지’ 설명이 내가 쓸 문장을 대신 만들어 주고 있어서 받아들이지 않았어요.",
    "No example was given.": "예시 문장이 주어지지 않아서 받아들이지 않았어요.",
    "The example is too long.": "예시 문장이 너무 길어서 받아들이지 않았어요.",
    "The example must be one statement.": "예시 문장은 서술하는 문장 하나여야 해서 받아들이지 않았어요.",
    "The example is the user's own sentence.": "예시 문장이 내 문장 그대로여서 받아들이지 않았어요.",
    "No expression was given.": "표현이 주어지지 않아서 받아들이지 않았어요.",
    "The proposal is too long to be a fragment.": "제안이 조각이라고 하기에는 너무 길어서 받아들이지 않았어요.",
    "The proposal is a sentence, not a fragment.": "제안이 조각이 아니라 문장이어서 받아들이지 않았어요.",
    "The proposal contains the user's phrase.": "제안에 내 구절이 그대로 들어 있어서 받아들이지 않았어요.",
    "The proposal offers wording for the user.": "제안이 내가 쓸 문장을 대신 만들어 주고 있어서 받아들이지 않았어요.",
    "The proposal copies too many of the user's own words.": "제안이 내 글의 말을 너무 많이 따와서 받아들이지 않았어요.",
    # judging
    "A judgement came without a verdict or a reason.": "판정에 결과나 이유가 빠져 있어서 받아들이지 않았어요.",
    "The explanation wrote wording for the user.": "설명이 내가 쓸 문장을 대신 만들어 주고 있어서 받아들이지 않았어요.",
    "The text writes wording for the user.": "글이 내가 쓸 문장을 대신 만들어 주고 있어서 지웠어요.",
    "A coach example was made in the same call and is kept hidden until the user asks for it.":
        "예시 문장을 같은 호출에서 함께 만들어 두고, 보여 달라고 할 때까지 감춰 뒀어요.",
    "No sentence was edited or added, so the model was not asked.": "고치거나 더한 문장이 없어서 모델에 묻지 않았어요.",
    "The model did not return any judgement.": "모델이 판정을 하나도 돌려주지 않았어요.",
    # the page
    "The user finished their rewrite.": "고쳐 쓴 글을 완료했어요.",
    "The user put their own answer into the rewrite, word for word.": "내 대답을 한 글자도 바꾸지 않고 고쳐 쓴 글에 넣었어요.",
    "The user took their answer out of the rewrite again.": "넣었던 내 대답을 고쳐 쓴 글에서 다시 뺐어요.",
    "The user chose to keep the marks.": "ㅋㅋ나 ㅠㅠ 같은 표시를 그대로 두기로 했어요.",
    "The user asked to see the coach's example sentence.": "예시 문장을 보고 싶다고 해서 보여 줬어요.",
    "A word looks like a chat spelling of slang, so the user is asked before anything is decided.":
        "채팅에서 쓰는 소리 나는 대로 적은 말처럼 보이는 단어가 있어서, 아무것도 정하기 전에 먼저 물어봤어요.",
    # saving, prompts, the model and the dictionary
    "Saving is off (it needs a local run with SAVE_RECORDS=1).":
        "저장이 꺼져 있어서 글을 저장하지 않았어요. 내 컴퓨터에서 SAVE_RECORDS=1로 실행해야 저장돼요.",
    "Saved the draft before any suggestion (R4 and R5 use drafts).": "제안을 받기 전에 초고를 먼저 저장했어요.",
    "No saved draft to add to.": "덧붙일 저장된 초고가 없었어요.",
    "Added to the saved record.": "저장된 기록에 덧붙였어요.",
    "The prompt file is missing, unreadable, or empty.": "글감 파일이 없거나 읽을 수 없거나 비어 있어서, 글감을 고르지 못했어요.",
    "The model's response had an unexpected shape.": "모델의 답을 읽을 수 없었어요.",
    "The call counter file is damaged; not calling the model.": "호출 기록 파일이 망가져서 한도를 확인할 수 없어, 모델을 부르지 않았어요.",
    "The dictionary did not return JSON.": "사전이 JSON이 아닌 답을 돌려줬어요.",
    "The dictionary response had an unexpected shape.": "사전의 답을 읽을 수 없었어요.",
}

# (compiled pattern, template) for reasons built from numbers or names.
PATTERNS = [
    (r"(\d+) expressions matched the slang/habit list; (\d+) words appeared 3 or more times across (\d+) text\(s\)\.",
     "유행어와 반복 표현 목록에서 {0}개를, 글 {2}편에서 3번 이상 나온 말 {1}개를 찾아냈어요."),
    (r"The user finished although (\d+) sentence\(s\) were still judged 어색해요\. The writer decides, so it was allowed\.",
     "어색하다고 판정한 문장이 {0}문장 남아 있었지만, 쓰는 사람이 정하는 거라서 그대로 완료하게 했어요."),
    (r"The model did not choose within (\d+) rounds, although (\d+) dictionary results were found and (\d+) were usable "
     r"at a level above 일상\.",
     "모델이 {0}번을 돌도록 표현을 고르지 못했어요. 사전 결과는 {1}개였고, 그중 일상보다 높은 수준에 쓸 수 있는 것은 {2}개였어요."),
    (r"The model returned HTTP (\d+)\.", "모델이 HTTP {0} 오류를 돌려줬어요."),
    (r"Could not reach the model \((\w+)\)\.", "모델에 연결하지 못했어요({0})."),
    (r"The model request failed \((\w+)\)\.", "모델에 요청을 보내지 못했어요({0})."),
    (r"Stopped after (\d+) model calls for one click\.", "버튼 한 번에 모델을 {0}번 불러서, 한도에 닿아 멈췄어요."),
    (r"This session reached its limit of (\d+) model calls\.", "이번 실행에서 모델을 부를 수 있는 한도({0}번)에 닿았어요."),
    (r"Today's limit of (\d+) model calls is used up\.", "오늘 모델을 부를 수 있는 한도({0}번)를 다 썼어요."),
    (r"Could not reach the dictionary \((\w+)\)\.", "사전에 연결하지 못했어요({0})."),
    (r"The dictionary returned HTTP (\d+)\.", "사전이 HTTP {0} 오류를 돌려줬어요."),
    (r"The dictionary reported error code (\S+?)\.", "사전이 오류 코드 {0}을 알려 줬어요."),
    (r"Need a query, a kind in .*, and by in .*\.", "검색어와 종류와 검색 기준이 모두 필요해서, 검색하지 못했어요."),
]
PATTERNS = [(re.compile(p), t) for p, t in PATTERNS]

STEP_NAMES = {
    "find_overused": "유행어와 반복 표현 찾기", "ask_question": "질문하기", "choose_action": "다음 할 일 고르기",
    "search_dictionary": "사전 검색", "suggest_expressions": "표현 제안", "judge_sentence": "문장 판정",
    "save_record": "저장", "pick_prompt": "글감 고르기", "chat_spelling": "채팅 표기 확인",
    "laughter": "ㅋㅋ나 ㅠㅠ 표시", "show_example": "예시 문장", "finish": "완료", "insert_answer": "내 대답 넣기",
}


def _english(entry: dict) -> str:
    return f"{entry.get('step', '')} {entry.get('decision', '')}: {entry.get('reason', '')}"


def _translate(reason: str) -> str | None:
    if reason in REASONS:
        return REASONS[reason]
    for pattern, template in PATTERNS:
        match = pattern.fullmatch(reason)
        if match:
            return template.format(*match.groups())
    return None


def _from_model(step: str, decision: str, reason: str, entry: dict) -> str | None:
    """A reason in Korean (from the model, or written in Korean by the code) inside a sentence about the step."""
    placeholder = PLACEHOLDERS.get(reason.strip())
    if (step, decision) == ("search_dictionary", "searched"):
        query = str(entry.get("query", ""))
        found = entry.get("results")
        count = f" 쓸 만한 결과는 {found}개였어요." if isinstance(found, int) else ""
        error = _translate(str(entry["error"])) or str(entry["error"]) if entry.get("error") else ""
        why = placeholder or f"이유: {reason}"
        return (f"사전에서 ‘{query}’{obj(query)[len(query):]} 찾았어요.{count} {why}"
                + (f" (사전 쪽 문제: {error})" if error else ""))
    if (step, decision) == ("suggest_expressions", "ai proposal"):
        expression = str(entry.get("expression", ""))
        return (f"사전에 없는 표현 ‘{expression}’{obj(expression)[len(expression):]} AI가 제안했어요. "
                + (placeholder or f"이유: {reason}"))
    sentences = {
        ("ask_question", "asked"): "질문을 하나 골랐어요. 이유: ",
        ("choose_action", "ask"): "처음에 질문부터 하기로 정했어요. 이유: ",
        ("suggest_expressions", "suggested"): "표현을 골랐어요. 이유: ",
        ("judge_sentence", "natural"): "이 문장은 자연스럽다고 봤어요. 이유: ",
        ("judge_sentence", "awkward"): "이 문장은 어색하다고 봤어요. 이유: ",
        ("pick_prompt", "picked"): "글감을 골랐어요. ",
    }
    if (step, decision) in sentences:
        if placeholder:  # "이유: " + placeholder would read badly: say the placeholder alone
            return sentences[(step, decision)].split("이유:")[0].rstrip() + " " + placeholder
        return sentences[(step, decision)] + reason
    return None


def _describe(entry: dict) -> str:
    step, decision, reason = str(entry["step"]), str(entry["decision"]), str(entry["reason"])
    if reason.strip() and (HANGUL.search(reason) or reason.strip() in PLACEHOLDERS):
        line = _from_model(step, decision, reason, entry)
        if line:
            return line
    translated = _translate(reason)
    if translated:
        return translated
    if HANGUL.search(reason):
        return f"{STEP_NAMES.get(step, step)}: {reason}"
    return _english(entry)


def describe(entry: dict) -> str:
    """One log entry as the page shows it. Never raises."""
    try:
        return ui_text(_describe(entry))
    except Exception:  # a damaged entry must not break the page
        try:
            return ui_text(_english(entry))
        except Exception:
            return str(entry)
