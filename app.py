"""Writing coach web page. Run with: streamlit run app.py

Privacy: on the deployed page a draft lives only in this browser session. It is written to
disk only on a local run with SAVE_RECORDS=1.
"""

import streamlit as st

from coach.agent.levels import hint_text, is_slang
from coach.agent.loop import question_stage, suggestion_stage
from coach.agent.model import RESET_NOTE
from coach.dictionary.parse import display_example, examples_for_display
from datetime import datetime

from coach.compare_view import change_marks
from coach.finish import expressions_used, save_finished_text
from coach.drops import MARKERS, clean, drop_word, marked_view, restore_word
from coach.highlight import edit_view, highlight
from coach.remaining import line as remaining_line, marks as remaining_marks, mask_inserts
from coach.marginalia import number_phrases
from coach.answer_insert import insert_answer, remove_answer
from coach.insertion import droppable_words, insert_headword, not_found_text
from coach.loanwords import add_loanwords
from coach.log_view import describe
from coach.mascot import show_greeting
from coach.mascot import waiting as coach_waiting
from coach.privacy import privacy_line
from coach.sentence_edit import current_sentence, refresh_positions, replace_sentence
from coach.situation import OVER, order_options, ui_level, ui_text
from coach.page_counts import count_label, for_page
from coach.metrics.chat_spelling import apply_answers, find_spelling_candidates, question as spelling_question
from coach.metrics.counts import compare_counts
from coach.metrics.hints import asides, long_sentences
from coach.metrics.laughter import LaughterRule
from coach.metrics.overused import find_overused
from coach.metrics.spacing import spacing_hints
from coach.services import build_services
from coach.start_line import start_line
from coach.theme import apply_theme
from coach.thoughts import FIRST_ACTION, coach_thoughts, first_decision
from coach.tools.judge_sentence import judge_revision
from coach.tools.pick_prompt import pick_prompt

LEVELS = ["일상", "어른스럽게", "멋드러지게"]
DONE = "보냈어요 ✓"
AI_LABEL = "AI 제안 (사전에 없는 표현)"


def action_button(label, key, current):
    """A button that says 보냈어요 ✓ and is disabled once done, until the text it acted on changes."""
    done = f"done_{key}" in state and state[f"done_{key}"] == current
    return st.button(DONE if done else label, key=key, disabled=done)


def mark_done(key, current):
    """Remember what the action was done for, and draw the page again so the button shows it."""
    state[f"done_{key}"] = current
    st.rerun()

# What the button really does with my answer: it goes to the model with my writing, as background for choosing
# what to look up in the dictionary; the coach does not reply to it, and it is never put into my text.
STEP_ONE, STEP_TWO = "1단계 생각 더하기", "2단계 표현 바꾸기"  # not ① ②: those number the phrases below
OWN_WORDS = "이 말 대신 무엇이 어땠는지 내 말로 풀어 써 보세요."
SUGGEST_CAPTION = "AI가 내 글과 대답을 참고해서 사전에서 바꿔 쓸 표현을 찾아요."

st.set_page_config(page_title="글쓰기 표현 코치")
apply_theme()
state = st.session_state
if "services" not in state:
    state["services"] = build_services()
if "laughter" not in state:
    state["laughter"] = LaughterRule()
services = state["services"]
store, log = services.store, services.log


def toggle_insert(key, phrase, headword):
    """Swap the predicate of my phrase for [headword] in the rewrite box, or put my words back.

    Only the dictionary form goes in: no conjugation, no sentence. The object and adverbs stay;
    only an overused intensifier is dropped.
    """
    text = state.get("revised_input", state["draft"])
    inserted = state.setdefault("inserted", {})  # phrase -> (toggle key, "[headword]", what stands there, my words)
    current = inserted.pop(phrase, None)
    if current:
        other, _, standing, original = current
        text = text.replace(standing, original, 1)  # my own words come back, exactly as they were
        if other != key:
            state[other] = False
    if state[key]:
        found = insert_headword(text, phrase, headword, droppable_words(state["findings"]),
                                max(state["draft"].find(phrase), 0))
        if found:
            text = found.text
            inserted[phrase] = (key, found.token, found.standing, found.original)
        else:
            state[key] = False
            st.toast(not_found_text(phrase))
    state["revised_input"] = text


def toggle_answer():
    """Put my own answer into the rewrite box, word for word, or take it out again. No model is asked."""
    text = state.get("revised_input", state["draft"])
    put = state.pop("answer_put", None)
    if put:
        back = remove_answer(text, put["standing"])
        if back is None:  # I changed the inserted answer myself: leave my text alone
            st.toast("넣었던 대답을 이미 고치셨네요. 글에서 직접 지워 주세요.")
            return
        state["revised_input"] = back
        log.add("insert_answer", "removed", "The user took their answer out of the rewrite again.")
        return
    answer = state.get("answer_input", "").strip()
    if not answer:
        return
    about = (state.get("question") or {}).get("about", "")
    done = insert_answer(text, answer, about, state["draft"])
    state["revised_input"] = done.text
    state["answer_put"] = {"standing": done.standing, "answer": done.answer}
    log.add("insert_answer", "inserted", "The user put their own answer into the rewrite, word for word.")


def remove_inserted():
    """Before new suggestions replace the toggles, put my own words back."""
    for phrase, (key, token, standing, original) in state.pop("inserted", {}).items():
        if "revised_input" in state:
            state["revised_input"] = state["revised_input"].replace(standing, original, 1)
    for key in [k for k in state if str(k).startswith("insert_")]:
        del state[key]


def toggle_drop(word):
    """Leave every standalone `word` out of the rewrite box, or put my words back."""
    text = state.get("revised_input", state["draft"])
    if state[f"drop_{word}"]:
        text, count = drop_word(text, word)
        if not count:
            state[f"drop_{word}"] = False
            st.toast("빼 볼 수 있는 곳이 없어요. 다른 말에 붙어 있거나 글 끝에 있는 것은 건드리지 않아요.")
    else:
        text = restore_word(text, word)
    state["revised_input"] = text
    state["prefilled"] = state["draft"]  # the box now holds my own edit; do not reset it
    state["box_opened"] = True  # and it stays on the page, so my words are still there


def with_loanwords(findings, text):
    """The findings plus the 외래어 found in the text (my own list included); R2/R4 never see them."""
    return add_loanwords(findings, text, services.memory.loanwords())


def finish_now(revised):
    """I decide when I am done, even if the judge still says 어색해요; the override is logged."""
    draft = state["draft"]
    if revised.split() == draft.split():
        st.toast("아직 고친 곳이 없어요.")
        return
    sentences = (state.get("judgement") or {}).get("sentences") or []
    awkward = sum(1 for s in sentences if s["natural"] is False and not s.get("stale"))
    if awkward:
        log.add("finish", "overrode judge", f"The user finished although {awkward} sentence(s) were "
                "still judged 어색해요. The writer decides, so it was allowed.")
    else:
        log.add("finish", "finished", "The user finished their rewrite.")
    record = store.load(state.get("record_id")) or {}
    date = str(record.get("created") or datetime.now().isoformat())[:10]
    counts = compare_counts(state["findings"], counts_after(revised, state.get("period", [])))
    path = save_finished_text(services.rewrites_dir if store.enabled else None, date, revised)
    save(revised=revised, counts=counts, overrode_judge=awkward,
         finished=datetime.now().isoformat(timespec="seconds"))
    entries = (state.get("suggested") or {}).get("suggestions", [])
    state["final"] = {"draft": draft, "revised": revised, "counts": counts, "awkward": awkward,
                      "used": [{"headword": e["headword"], "level": e["level"]}
                               for e in expressions_used(revised, entries)],
                      "path": path.name if path else ""}
    st.rerun()


def counts_after(revised, period):
    """The same detection on the rewrite, with the chat spellings I said yes to."""
    found = find_overused(revised, period)
    yes = {c["written"] for c in state.get("spell_candidates", [])
           if state.get("spelling_answers", {}).get(str(c["start"])) == "yes"}
    candidates = [c for c in find_spelling_candidates(revised) if c["written"] in yes]
    return with_loanwords(for_page(apply_answers(found, candidates, {str(c["start"]): "yes" for c in candidates})),
                          revised)


def answer_spelling(start, answer):
    """My yes/no about a chat spelling. Only the findings change, never my text."""
    state["spelling_answers"][str(start)] = answer
    state["findings"] = with_loanwords(
        for_page(apply_answers(state["base_findings"], state["spell_candidates"],
                               state["spelling_answers"])), state["draft"])


def save(**fields):
    result = store.update(state.get("record_id"), **fields)
    if result["saved"]:
        log.add("save_record", "saved", result["reason"])


if not state.get("started"):  # the start screen: the pencil says 안녕! and one button opens the page
    with st.container(key="title_block"):  # the presentation cover: the big title, the Korean subtitle under it
        st.title("WRITING COACH")
        st.markdown('<div class="nc-subtitle">생각을 깊게 하는 글쓰기 표현 코치</div>', unsafe_allow_html=True)
    with st.container(key="window_start"):  # a refined Windows-7-style window
        show_greeting()
        st.caption(start_line(store.entries()))
        if st.button("오늘의 글 고쳐 보기", key="start_today"):
            state["started"] = True
            st.rerun()
    st.stop()

st.title("글쓰기 표현 코치")
if services.notice:
    st.warning(services.notice)

final = state.get("final")
if final:  # 이대로 완료하기: the final screen replaces the writing page
    st.subheader("글을 완료했어요")
    left_marks, right_marks = change_marks(final["draft"], final["revised"])
    left, right = st.columns(2)
    left.markdown("**내 첫 초고**")
    with left.container(key="sheet_first"):
        st.html(highlight(final["draft"], [{"type": "changed", "positions": left_marks}]))
    right.markdown("**완성한 글**")
    with right.container(key="sheet_final"):
        st.html(highlight(final["revised"], [{"type": "changed", "positions": right_marks}]))
    st.caption("노란 곳이 고친 문장이에요.")
    if final["awkward"]:
        st.warning(f"판정이 어색하다고 했지만 내가 정해서 완료했어요 ({final['awkward']}문장).")
    for row in final["counts"]:
        st.markdown(f"- {row['expression']} {row['before']}번 → {row['after']}번")
    if final["used"]:
        st.markdown("내가 쓴 표현: " + ", ".join(
            f"**{entry['headword']}** ({ui_level(entry['level'])})" for entry in final["used"]))
    else:
        st.caption("코치가 제안한 표현은 쓰지 않았어요.")
    if final["path"]:
        st.caption(f"완성한 글을 저장했어요: my_writing/rewrites/{final['path']}")
    if st.button("새 글 쓰기", key="new_text"):
        for key in [k for k in state if k not in {"services", "laughter", "started"}]:
            del state[key]
        st.rerun()
    st.stop()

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

sent = action_button("코치에게 보내기", "send", draft)
st.caption(privacy_line(bool(services.model), store.enabled, services.hosted))  # directly under the button
if sent:
    if not draft.strip():
        st.warning("먼저 글을 써 주세요.")
    else:
        if draft != state.get("draft"):  # a new draft: save it before any suggestion
            remove_inserted()
            for key in ("question", "suggested", "judgement", "record_id", "prefilled",
                        "spelling_answers", "counts", "box_opened", "done_suggest", "done_judge"):
                state.pop(key, None)
            for key in [k for k in state if str(k).startswith("drop_")]:
                del state[key]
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
        period = state["period"] = store.recent_drafts(exclude=state.get("record_id"))
        state["base_findings"] = find_overused(draft, period)
        state["spell_candidates"] = find_spelling_candidates(draft)
        state.setdefault("spelling_answers", {})
        state["findings"] = with_loanwords(
            for_page(apply_answers(state["base_findings"], state["spell_candidates"],
                                   state["spelling_answers"])), draft)
        waiting = [c for c in state["spell_candidates"] if str(c["start"]) not in state["spelling_answers"]]
        if waiting:  # ask first; the model is not called until I answer
            state.pop("question", None)
            log.add("chat_spelling", "asked", "A word looks like a chat spelling of slang, so the "
                                              "user is asked before anything is decided.")
            st.info("먼저 아래 질문에 답한 다음, 다시 '코치에게 보내기'를 눌러 주세요.")
        elif services.model:
            with coach_waiting():
                state["question"] = question_stage(services.model, draft, state["findings"], log)
            if state["question"]["question"]:
                save(question=state["question"]["question"])
        else:
            log.add("find_overused", "detected", state["findings"]["reason"])
        if not waiting:  # a pending spelling question stays on the page: nothing was sent yet
            mark_done("send", draft)

if state.get("draft"):
    text, findings = state["draft"], state["findings"]
    shown = state.get("suggested") or {"suggestions": [], "drops": [], "proposals": []}
    numbered = number_phrases(text, [e["replaces"] for e in shown["suggestions"]]
                              + [d["phrase"] for d in shown["drops"]]
                              + [p["replaces"] for p in shown.get("proposals", [])])
    with st.container(key="sheet_text"):
        st.html(highlight(text, findings["items"], notes=[(n["end"], n["label"]) for n in numbered]))
        st.caption(f"{findings['eojeol_count']}어절")
    if findings["items"]:
        for item in findings["items"]:
            label = ("외래어" if item["type"] == "loanword" else "반복" if item["type"] != "slang"
                     else "유행어" if is_slang(item["expression"]) else "말버릇")
            line = f"- **{item['expression']}** {label}, {count_label(item, bool(state.get('period')))}"
            if item["expression"] in MARKERS:
                left, right = st.columns([3, 2])
                left.markdown(line)
                right.toggle("빼 보기", key=f"drop_{item['expression']}", on_change=toggle_drop,
                             args=(item["expression"],))
            else:
                st.markdown(line)
    else:
        st.success("유행어나 반복 표현을 찾지 못했어요.")

    for candidate in state.get("spell_candidates", []):
        key = str(candidate["start"])
        if key not in state.get("spelling_answers", {}):
            with st.container(border=True, key=f"sheet_spell_{key}"):
                st.info(spelling_question(candidate))
                st.caption(f"내 글의 '{candidate['written']}'는 바꾸지 않아요.")
                yes, no = st.columns(2)
                yes.button("네", key=f"spell_yes_{key}", on_click=answer_spelling, args=(key, "yes"))
                no.button("아니요", key=f"spell_no_{key}", on_click=answer_spelling, args=(key, "no"))

    for hint in long_sentences(text):
        st.info(hint["message"])
        st.caption(f"‘{hint['sentence'][:30]}…’ 로 시작하는 문장")
    for aside in asides(text):
        st.info(aside["message"])
        st.caption(f"내 글의 {aside['text']}")
    for hint in spacing_hints(text):
        st.info(hint["message"])

    situation = st.radio("어떤 상황의 글인가요?", LEVELS, index=None, horizontal=True, key="level",
                         format_func=ui_level)
    marks = state["laughter"].decide(text, situation)
    if marks["question"]:
        st.info(marks["question"])
        if marks["action"] == "ask_keep_or_describe" and st.button("그대로 둘게요", key="keep"):
            state["laughter"].keep()
            log.add("laughter", "keep", "The user chose to keep the marks.")
            st.rerun()

question = state.get("question")
if state.get("draft") and question and question["action"] == "ask":
    if question["error"]:
        st.error(question["error"])
    with st.container(key="step_think_head"):
        st.subheader(STEP_ONE)
    first = first_decision(log.entries)
    if first:  # the agent's own judgement comes first, in its own sheet
        with st.container(key="sheet_decision"):
            st.markdown(ui_text(first["reason"]))  # one short, friendly sentence
    with st.container(key="sheet_question"):
        st.info(question["question"])
    answer = st.text_area("내 대답", key="answer_input", max_chars=500)
    with st.container(key="step_swap_head"):
        st.subheader(STEP_TWO)
    clicked = action_button("표현 추천 받기", "suggest", answer)
    st.caption(SUGGEST_CAPTION)
    if clicked:
        state.pop("judgement", None)
        remove_inserted()
        with coach_waiting():
            state["suggested"] = suggestion_stage(
                services.model, services.dictionary, state["draft"], state["findings"],
                answer, log, state.setdefault("taken", {}),
                blocked=services.memory.blocked_forms(), situation=state.get("level"))
        save(answer=answer, suggestions=state["suggested"]["suggestions"],
             ai_proposals=state["suggested"].get("proposals", []))
        if not state["suggested"]["error"]:  # a failed pick leaves the button ready to try again
            mark_done("suggest", answer)

suggested = state.get("suggested")
if suggested:
    if suggested["error"]:
        st.error(suggested["error"])
    elif not suggested["suggestions"] and not suggested["drops"] and not suggested.get("proposals"):
        st.info("이번에는 알맞은 표현을 찾지 못했어요.")
    entries, drops = suggested["suggestions"], suggested["drops"]
    ai = suggested.get("proposals", [])
    numbered = number_phrases(state["draft"], [e["replaces"] for e in entries]
                              + [d["phrase"] for d in drops] + [p["replaces"] for p in ai])
    for note in numbered:  # one numbered note per marked phrase, in the order they stand in my text
        phrase = note["phrase"]
        options = [e for e in entries if e["replaces"] == phrase]
        with st.container(border=True, key=f"sheet_note_{note['number']}"):
            st.markdown(f"{note['label']} 내 글: {phrase}" + ("  이렇게 바꿔 본다면?" if options else ""))
            hints = [d for d in drops if d["phrase"] == phrase]
            slang = any(is_slang(w["expression"]) and w["expression"] in phrase
                        for w in state["findings"]["items"]) or any(
                            is_slang(d["word"]) for d in hints)
            if not slang:
                for drop in hints:
                    st.caption(hint_text(drop["word"]))
            for entry, too_high in order_options(options, state.get("level")):
                st.markdown(f"**{entry['headword']}**")
                st.caption(ui_level(entry["level"]))
                if too_high:
                    st.caption(OVER)
                st.text(f"뜻: {entry['definition']}")
                for example in examples_for_display(entry["examples"])[:2]:
                    st.text(f"예문: {display_example(example)}")
                key = f"insert_{entry['target_code']}_{state['draft'].find(phrase)}"
                st.toggle("넣어 보기", key=key, on_change=toggle_insert,
                          args=(key, phrase, entry.get("insert_as") or entry["headword"]))
            for proposal in [p for p in ai if p["replaces"] == phrase]:
                st.markdown(f"**{proposal['expression']}**")
                st.caption(AI_LABEL)
                st.caption("사전에 없는 표현이에요. 뜻과 예문이 없고, 쓸지는 내가 정해요.")
            if slang:  # the slang is dealt with first, then the intensifier
                for drop in hints:
                    st.caption(hint_text(drop["word"]))
                    if not options and is_slang(drop["word"]):  # no dictionary suggestion: say what to do instead
                        st.caption(OWN_WORDS)
    if suggested["suggestions"]:
        st.caption("뜻과 예문: 국립국어원 우리말샘")
    if ai:
        st.caption("‘AI 제안’은 사전에서 가져온 것이 아니라 코치가 직접 떠올린 표현 조각이에요.")

dropping = any(state.get(f"drop_{word}") for word in MARKERS)
if state.get("draft") and (suggested or dropping or state.get("box_opened")):
    my_answer = state.get("answer_input", "").strip()
    if my_answer:  # shown for reference, never inserted
        st.markdown("**내 대답**")
        st.text(my_answer)
    # Starts as the user's own draft, exactly; nothing is ever inserted for them.
    if "pending_revised" in state:
        state["revised_input"] = state.pop("pending_revised")
        state["prefilled"] = state["draft"]
    if state.get("prefilled") != state["draft"] or "revised_input" not in state:
        state["revised_input"] = state["prefilled"] = state["draft"]
        state.pop("answer_put", None)
    edited = st.text_area("고쳐 쓴 글", key="revised_input", height=200, max_chars=3000)
    # A text box cannot highlight, so show underneath it the inserted words and the spots
    # where I left something out. The markers for left-out words are invisible characters.
    revised, gaps = marked_view(edited)
    inserted_spans = [[at, at + len(token)] for _, token, _, _ in state.get("inserted", {}).values()
                      if (at := revised.find(token)) >= 0]
    put = state.get("answer_put")
    answer_at = revised.find(put["answer"]) if put else -1
    if answer_at >= 0:  # my own answer, highlighted like the inserted expressions
        inserted_spans.append([answer_at, answer_at + len(put["answer"])])
    left = counts_after(mask_inserts(revised), state.get("period", []))["items"]  # what is still left, live
    if inserted_spans or gaps or left:
        st.html(edit_view(revised, inserted_spans, gaps, remaining_marks(left)))
        if gaps:
            st.caption("빨간 ∧ 표시가 뺀 자리예요. 다시 켜면 내 말이 돌아와요.")
        if inserted_spans:
            st.caption("초록색은 넣어 본 표현과 내 대답이에요." if answer_at >= 0 and len(inserted_spans) > 1
                       else "초록색은 내가 넣어 본 내 대답이에요." if answer_at >= 0 else "초록색은 넣어 본 표현이에요.")
    st.caption(remaining_line(left))
    if my_answer:  # under the box: my answer can go into my text, word for word
        st.markdown("내 대답을 글에 넣어 볼까요?")
        st.button("내 대답 빼기" if put else "내 대답 넣어 보기", key="insert_answer", on_click=toggle_answer)
        st.caption("대답을 넣은 뒤 글에 맞게 다듬어 보세요.")
    if st.button("이대로 완료하기", key="finish"):
        finish_now(revised)
    if services.model and action_button("판정 받기", "judge", revised):
        for key in [k for k in state if str(k).startswith(("redo_", "done_rejudge_"))]:
            del state[key]
        with coach_waiting():
            state["judgement"] = judge_revision(
                services.model, state["draft"], revised,
                suggested["suggestions"] if suggested else [], log)
        judged = state["judgement"]
        if judged["sentences"]:
            state["counts"] = compare_counts(state["findings"],
                                             counts_after(revised, state.get("period", [])))
            save(counts=state["counts"])
        services.memory.learn(  # expressions I used in a rewrite that read naturally
            name for sentence in judged["sentences"] if sentence["natural"] is not False
            for name in sentence["used"])
        if judged["sentences"] or judged["error"]:  # something was changed: keep it
            save(revised=revised, judgement={"sentences": judged["sentences"]})
        mark_done("judge", revised)

if state.get("counts"):
    for row in state["counts"]:
        st.markdown(f"- {row['expression']} {row['before']}번 → {row['after']}번")

def open_example(number):
    """Only a click shows the example, and the click is logged. Nothing goes into my text."""
    item = state["judgement"]["sentences"][number]
    if not item["example_opened"]:
        item["example_opened"] = True
        log.add("show_example", "opened", "The user asked to see the coach's example sentence.")
        save(judgement={"sentences": state["judgement"]["sentences"]})


def edit_sentence(number):
    """My edit in the small box goes into the same sentence of the full rewrite. Nothing is asked."""
    item = state["judgement"]["sentences"][number]
    new = state[f"redo_{number}"]
    changed = replace_sentence(state.get("revised_input", state["draft"]), item["sentence"], new,
                               near=item["start"])
    if changed is None:  # the main box was edited meanwhile: the button syncs it, so nothing to complain about here
        return
    state["revised_input"] = changed
    state["prefilled"] = state["draft"]
    item["sentence"], item["stale"] = new, True  # the verdict is for the sentence before this edit
    state["judgement"]["sentences"] = refresh_positions(state["judgement"]["sentences"], changed)
    state["judgement"]["revised"] = changed


def rejudge_sentence(number):
    """Judge only this sentence: one model call. The other sentences keep their verdicts."""
    judgement = state["judgement"]
    item = judgement["sentences"][number]
    # The sentence as it stands in the rewrite box now (I may have edited the main box, not the small one).
    box = state.get("revised_input", state["draft"])
    now = current_sentence(box, state["draft"], item, [s["sentence"] for s in judgement["sentences"]])
    small = state.get(f"redo_{number}")
    if small and small.strip() and small.strip() != item["sentence"]:  # I edited the small box: it is the source
        small = small.strip()
        if now is not None:  # the same place in the main box takes the text, so both stay in sync
            synced = replace_sentence(box, now["sentence"], small, near=now["start"])
            if synced is not None:
                box = state["pending_revised"] = synced  # the box is already drawn: it takes this on the next run
        now = {"sentence": small, "start": item["start"], "original": (now or item)["original"]}
    elif now is None:
        st.error("고쳐 쓴 글에서 이 문장을 찾지 못했어요. 고친 문장이 글에 그대로 들어 있는지 확인하고 다시 눌러 주세요.")
        return
    item = {**item, "sentence": now["sentence"], "original": now["original"]}
    with coach_waiting():
        result = judge_revision(services.model, item["original"], item["sentence"],
                                suggested["suggestions"] if suggested else [], log)
    if not result["sentences"]:
        st.error(result["error"] or result["message"] or "코치가 판정을 보내오지 않았어요. 잠시 뒤에 다시 눌러 주세요.")  # stays until the next click
        return
    revised = box if "pending_revised" in state else state["revised_input"]
    new_items = [{**sentence, "original": item["original"], "tries": item.get("tries", 0) + 1}
                 for sentence in result["sentences"]]
    judgement["sentences"][number : number + 1] = new_items
    judgement["sentences"] = refresh_positions(judgement["sentences"], revised)
    judgement["revised"] = revised
    if len(new_items) == 1:  # the small box starts again from the judged sentence, and its button says it was sent
        state.pop(f"redo_{number}", None)
        state[f"done_rejudge_{number}"] = new_items[0]["sentence"]
    else:  # the sentence became several: the boxes start again from the sentences as they stand
        for key in [k for k in state if str(k).startswith(("redo_", "done_rejudge_"))]:
            del state[key]
    state["counts"] = compare_counts(state["findings"], counts_after(revised, state.get("period", [])))
    services.memory.learn(name for sentence in new_items if sentence["natural"] is not False
                          for name in sentence["used"])
    save(revised=revised, judgement={"sentences": judgement["sentences"]}, counts=state["counts"])
    st.rerun()


judgement = state.get("judgement")
if judgement:
    if judgement["error"]:
        st.error(judgement["error"])
    elif not judgement["sentences"]:
        st.info(judgement["message"])
    else:
        changes = [[c["start"], c["end"]] for c in judgement["sentences"]]
        st.html(highlight(judgement["revised"], [{"type": "changed", "positions": changes}]))
        for number, item in enumerate(judgement["sentences"]):
            with st.container(border=True, key=f"sheet_sentence_{number}"):
                st.text(item["sentence"])
                if item["natural"] is True and item["leftover"]:
                    names = ", ".join(f"‘{name}’" for name in item["leftover"])
                    st.warning(f"자연스럽지만 아직 남은 표현이 있어요: {names}")
                elif item["natural"] is True:
                    st.success("자연스러워요.")
                elif item["natural"] is False and item.get("tries"):  # I already sent it back once
                    st.warning("다시 봤는데 아직 조금 어색해요.")
                elif item["natural"] is False:
                    st.warning("조금 어색해요. 다시 써 볼까요?")
                if item["strength"]:
                    st.markdown(f"**잘한 점:** {item['strength']}")
                if item["to_work_on"]:
                    st.markdown(f"**더 다듬을 점:** {item['to_work_on']}")
                if item["part"]:
                    st.markdown(f"**걸리는 부분:** “{item['part']}”")
                st.text(item["reason"])
                if item["alternatives"]:
                    st.markdown("**이 부분은 이렇게 써 볼 수도 있어요**")
                    for alternative in item["alternatives"]:
                        st.text(f"• {alternative['pattern']} ({alternative['when']})")
                    st.caption("문장은 내가 직접 써요. 위 틀은 그 부분만의 힌트예요.")
                if item["question"]:
                    st.info(item["question"])
                if item["example"] and item["example_opened"]:
                    st.markdown("**코치 예시**")
                    st.text(item["example"])
                elif item["example"]:
                    st.button("예시 문장 보기", key=f"example_{number}",
                              on_click=open_example, args=(number,))
                if item["natural"] is False:
                    state.setdefault(f"redo_{number}", item["sentence"])
                    st.text_area("이 문장 다시 쓰기", key=f"redo_{number}", height=80, max_chars=500,
                                 on_change=edit_sentence, args=(number,))
                    if item.get("tries", 0) >= 2:
                        st.info("이대로 완료해도 괜찮아요. 마지막 결정은 내가 해요.")
                    if item.get("stale"):
                        st.caption("고쳤어요. 아래 버튼으로 이 문장만 다시 판정받아 보세요.")
                    if services.model and action_button("이 문장만 다시 판정", f"rejudge_{number}",
                                                        state[f"redo_{number}"]):
                        rejudge_sentence(number)
                st.caption("쓴 표현: " + (", ".join(item["used"]) or "없음"))

if services.model and hasattr(services.model, "remaining_today"):
    cap = getattr(services.model, "daily_limit", None)
    st.caption(f"오늘 남은 모델 호출: {services.model.remaining_today()}번"
               + (f" (하루 {cap}번까지)" if cap else "") + ". "
               + getattr(services.model, "reset_note", RESET_NOTE))
thoughts = coach_thoughts(log.entries)
if thoughts and thoughts[0]["label"] == FIRST_ACTION["ask"] and question and question["action"] == "ask":
    thoughts = thoughts[1:]  # already shown above the question
if thoughts:
    with st.container(key="window_thoughts"):
        st.subheader("코치의 생각")
        for thought in thoughts:
            st.markdown(f"- **{thought['label']}**: {ui_text(thought['reason'])}")
with st.expander("코치의 판단 기록"):
    for entry in reversed(log.entries):
        st.text(describe(entry))
        if entry.get("blocked_text"):
            st.text(f"    막힌 질문: {entry['blocked_text']}")
