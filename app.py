"""Writing coach web page. Run with: streamlit run app.py

Privacy: on the deployed page a draft lives only in this browser session. It is written to
disk only on a local run with SAVE_RECORDS=1.
"""
import html

import streamlit as st

from coach.agent.levels import hint_text
from coach.agent.loop import question_stage, suggestion_stage
from coach.dictionary.parse import display_example, examples_for_display
from coach.metrics.laughter import LaughterRule
from coach.metrics.morph import sentence_containing
from coach.metrics.overused import find_overused
from coach.services import build_services
from coach.tools.judge_sentence import judge_sentence
from coach.tools.pick_prompt import pick_prompt

LEVELS = ["일상", "어른스럽게", "멋드러지게"]

st.set_page_config(page_title="글쓰기 표현 코치", page_icon="✍️")
state = st.session_state
if "services" not in state:
    state["services"] = build_services()
if "laughter" not in state:
    state["laughter"] = LaughterRule()
services = state["services"]
store, log = services.store, services.log


def highlight(text, items):
    spans = sorted((s, e, i["type"]) for i in items for s, e in i["positions"])
    out, last = [], 0
    for start, end, kind in spans:
        if start < last:
            continue
        color = "#ffe08a" if kind == "slang" else "#bfe3ff"
        out.append(html.escape(text[last:start]))
        out.append(f'<mark style="background:{color}">{html.escape(text[start:end])}</mark>')
        last = end
    out.append(html.escape(text[last:]))
    return f'<div style="white-space:pre-wrap">{"".join(out)}</div>'


def save(**fields):
    result = store.update(state.get("record_id"), **fields)
    if result["saved"]:
        log.add("save_record", "saved", result["reason"])


st.title("글쓰기 표현 코치")
if store.enabled:
    st.caption("쓴 글은 이 컴퓨터의 records/ 폴더에 저장되고, 코치를 위해 AI 모델에 전송됩니다.")
elif services.model:
    st.caption("쓴 글은 저장되지 않지만, 코치를 위해 AI 모델에 전송됩니다.")
else:
    st.caption("쓴 글은 이 브라우저 세션 안에서만 쓰이고 서버에 저장되지 않습니다. 창을 닫으면 사라집니다.")
if services.notice:
    st.warning(services.notice)

st.subheader("글감")
if st.button("글감 뽑기", key="pick"):
    state["prompt"] = pick_prompt(store.entries())
    log.add("pick_prompt", "picked" if state["prompt"]["text"] else "no prompt",
            state["prompt"]["reason"])
picked = state.get("prompt")
if picked:
    if picked["error"]:
        st.warning(picked["error"])
    else:
        st.info(picked["text"])
        st.caption(picked["reason"])
own = st.text_input("직접 글감 입력 (선택)", key="own_prompt")

draft = st.text_area("하고 싶은 말을 써 보세요", height=200, max_chars=2000, key="draft_input")

if st.button("코치에게 보내기", key="send"):
    if not draft.strip():
        st.warning("먼저 글을 써 주세요.")
    else:
        if draft != state.get("draft"):  # a new draft: save it before any suggestion
            for key in ("question", "suggested", "judgement", "record_id", "prefilled"):
                state.pop(key, None)
            from_file = picked if picked and not own.strip() and not picked["error"] else None
            saved = store.save_draft(
                draft,
                prompt_id=from_file["id"] if from_file else None,
                category=from_file["category"] if from_file else None,
                prompt_text=own.strip() or (from_file["text"] if from_file else None),
            )
            state["record_id"] = saved["id"]
            log.add("save_record", "saved" if saved["saved"] else "not saved", saved["reason"])
            state["draft"] = draft
        period = store.recent_drafts(exclude=state.get("record_id"))
        state["findings"] = find_overused(draft, period)
        if services.model:
            with st.spinner("질문을 고르는 중..."):
                state["question"] = question_stage(services.model, draft, state["findings"], log)
            if state["question"]["question"]:
                save(question=state["question"]["question"])
        else:
            log.add("find_overused", "detected", state["findings"]["reason"])

if state.get("draft"):
    text, findings = state["draft"], state["findings"]
    st.subheader("내 글")
    st.html(highlight(text, findings["items"]))
    st.markdown(f"어절 수: {findings['eojeol_count']} (kiwipiepy)")
    if findings["items"]:
        for item in findings["items"]:
            label = "유행어·말버릇" if item["type"] == "slang" else "반복"
            st.markdown(f"- **{item['expression']}** · {label} · {item['count']}번")
    else:
        st.success("유행어나 반복 표현을 찾지 못했어요.")

    situation = st.radio("어떤 상황의 글인가요?", LEVELS, index=None, horizontal=True, key="level")
    marks = state["laughter"].decide(text, situation)
    if marks["question"]:
        st.info(marks["question"])
        if marks["action"] == "ask_keep_or_describe" and st.button("그대로 둘게요", key="keep"):
            state["laughter"].keep()
            log.add("laughter", "keep", "The user chose to keep the marks.")
            st.rerun()

question = state.get("question")
if state.get("draft") and question:
    st.subheader("코치의 질문")
    if question["error"]:
        st.error(question["error"])
    st.info(question["question"])
    answer = st.text_area("내 대답", key="answer_input", max_chars=500)
    if st.button("표현 추천 받기", key="suggest"):
        state.pop("judgement", None)
        state.pop("prefilled", None)
        with st.spinner("사전에서 찾는 중..."):
            state["suggested"] = suggestion_stage(
                services.model, services.dictionary, state["draft"], state["findings"],
                answer, log, state.setdefault("taken", {}))
        save(answer=answer, suggestions=state["suggested"]["suggestions"])

suggested = state.get("suggested")
if suggested:
    st.subheader("써 볼 만한 표현")
    if suggested["error"]:
        st.error(suggested["error"])
    elif not suggested["suggestions"] and not suggested["drops"]:
        st.info("이번에는 알맞은 표현을 찾지 못했어요.")
    entries, drops = suggested["suggestions"], suggested["drops"]
    phrases = dict.fromkeys([e["replaces"] for e in entries] + [d["phrase"] for d in drops])
    for phrase in sorted(phrases, key=state["draft"].find):
        options = [e for e in entries if e["replaces"] == phrase]
        with st.container(border=True):  # one box per phrase
            st.caption(f"내 글: {phrase}" + (" → 이렇게 바꿔본다면?" if options else ""))
            for drop in drops:
                if drop["phrase"] == phrase:
                    st.caption(hint_text(drop["word"]))
            for entry in options:
                st.markdown(f"### {entry['headword']} :gray[· {entry['level']}]")
                st.text(f"뜻: {entry['definition']}")
                for example in examples_for_display(entry["examples"])[:2]:
                    st.text(f"예문: {display_example(example)}")
    if suggested["suggestions"]:
        st.caption("뜻과 예문: 국립국어원 우리말샘")

        st.subheader("직접 고쳐 써 보기")
        by_name = {f"{e['headword']} ({e['target_code']})": e for e in suggested["suggestions"]}
        chosen = by_name[st.selectbox("써 볼 표현", list(by_name), key="chosen")]
        # Start from the user's own sentence, unchanged; they do the editing.
        mine = sentence_containing(state["draft"], chosen["replaces"])
        if state.get("prefilled") != mine or "revised_input" not in state:
            state["revised_input"] = state["prefilled"] = mine
            state.pop("judgement", None)
        revised = st.text_area("고쳐 쓴 문장", key="revised_input", max_chars=2000)
        if st.button("판정 받기", key="judge"):
            if not revised.strip():
                st.warning("먼저 문장을 써 주세요.")
            else:
                with st.spinner("읽어 보는 중..."):
                    state["judgement"] = judge_sentence(
                        services.model, state["draft"], revised, chosen, log)
                if not (state["judgement"]["error"] or state["judgement"].get("unchanged")):
                    save(revised=revised, judgement=state["judgement"])

judgement = state.get("judgement")
if judgement:
    if judgement["error"]:
        st.error(judgement["error"])
    elif judgement.get("unchanged"):
        st.info(judgement["reason"])
    else:
        if judgement["natural"]:
            st.success("자연스러워요.")
        else:
            st.warning("조금 어색해요. 다시 써 볼까요?")
        st.text(judgement["reason"])
        if judgement["question"]:
            st.info(judgement["question"])
        if judgement["expression_used"] is False:
            st.caption("고른 표현은 문장에서 찾지 못했어요.")

if services.model and hasattr(services.model, "remaining_today"):
    st.caption(f"오늘 남은 모델 호출: {services.model.remaining_today()}번")
with st.expander("코치의 판단 기록"):
    for entry in reversed(log.entries):
        st.text(f"{entry['step']} · {entry['decision']}: {entry['reason']}")
        if entry.get("blocked_text"):
            st.text(f"    막힌 질문: {entry['blocked_text']}")
