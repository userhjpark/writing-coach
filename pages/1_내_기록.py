"""내 기록: my habits over time, the expressions I learned, and the ones I don't want.

Drafts are read from records/ (only on a local run with saving on). The lists are saved to
records/memory.json under the same condition; otherwise they last for this session only.
"""
import pandas as pd
import streamlit as st

from coach.habits import habit_rows, habit_totals
from coach.highlight import highlight
from coach.metrics.changes import changed_sentences
from coach.services import build_services

st.set_page_config(page_title="내 기록", page_icon="📒")
state = st.session_state
if "services" not in state:
    state["services"] = build_services()
services = state["services"]
memory, store = services.memory, services.store


def add_item(adder, key):
    adder(state.get(key, ""))
    state[key] = ""


def list_editor(title, items, remover, adder, name, help_text):
    st.subheader(title)
    st.caption(help_text)
    if not items:
        st.info("아직 없어요.")
    for item in items:
        left, right = st.columns([5, 1])
        left.markdown(f"- {item}")
        right.button("빼기", key=f"remove_{name}::{item}", on_click=remover, args=(item,))
    st.text_input("추가할 표현", key=f"new_{name}")
    st.button("추가", key=f"add_{name}", on_click=add_item, args=(adder, f"new_{name}"))


st.title("내 기록")
if memory.enabled:
    st.caption("목록은 이 컴퓨터의 records/memory.json에 저장돼요.")
else:
    st.caption("저장이 꺼져 있어서 목록은 이 세션 안에서만 기억돼요. 창을 닫으면 사라져요.")

st.subheader("내 말버릇")
entries = store.entries()
if not entries:
    st.info("저장된 글이 아직 없어요. 로컬에서 .env에 SAVE_RECORDS=1을 넣고 쓰면 여기에 쌓여요.")
else:
    st.caption("한 글 안에서 찾은 유행어·반복 표현이에요. 계산은 코드가 해요.")
    rows = habit_rows(entries)
    if len(rows) > 1:
        st.line_chart(pd.DataFrame(rows).set_index("date")["per_100"])
    for row in rows:
        st.markdown(f"- {row['date']} · 글 {row['drafts']}편 · {row['eojeol']}어절 · "
                    f"100어절당 {row['per_100']}")
    st.markdown("**가장 자주 나온 표현**")
    for expression, count in habit_totals(entries)[:10]:
        st.markdown(f"- **{expression}** · {count}번")

st.subheader("지난 글")
if entries:
    st.caption("날짜별로, 내 글과 고쳐 쓴 글을 나란히 보여 줘요. 노란 곳이 고친 문장이에요. 횟수는 코드가 세요.")
    for date in sorted({e["created"][:10] for e in entries}, reverse=True):
        st.markdown(f"**{date}**")
        for entry in sorted((e for e in entries if e["created"][:10] == date),
                            key=lambda e: e["created"], reverse=True):
            with st.container(border=True):
                st.caption(entry["created"][11:16] + (f" · {entry['prompt_text']}" if entry.get("prompt_text") else ""))
                draft, revised = entry["draft"], entry.get("revised")
                changed = changed_sentences(draft, revised) if revised else []
                left, right = st.columns(2)
                left.markdown("**내 글**")
                marks = [[draft.find(c["original"]), draft.find(c["original"]) + len(c["original"])]
                         for c in changed if c["original"] and c["original"] in draft]
                left.html(highlight(draft, [{"type": "slang", "positions": marks}]))
                right.markdown("**고쳐 쓴 글**")
                if revised:
                    right.html(highlight(revised, [{"type": "slang",
                                                    "positions": [[c["start"], c["end"]] for c in changed]}]))
                else:
                    right.info("아직 고쳐 쓴 글이 없어요.")
                for row in entry.get("counts") or []:
                    st.markdown(f"- {row['expression']} {row['before']}번 → {row['after']}번")

list_editor("배운 표현", memory.learned(), memory.remove_learned, memory.add_learned, "learned",
            "고쳐 쓴 글에 쓰고 자연스럽다고 판정받은 표현이 자동으로 들어와요. 직접 넣거나 뺄 수 있어요.")
list_editor("내가 더한 외래어", memory.loanwords(), memory.remove_loanword, memory.add_loanword,
            "loanwords", "코치가 기본으로 아는 외래어(디깅, 딥하게 등) 말고, 내가 더 찾고 싶은 외래어를 넣어요. "
            "글에 있으면 '외래어'로 표시하고 우리말 표현을 제안해요.")
list_editor("쓰기 싫은 표현", memory.dont_want(), memory.remove_dont_want, memory.add_dont_want,
            "dont_want", "여기 있는 표현은 코치가 제안하지 않아요. 사전에 적힌 형태로 써도 되고, "
            "( )와 [ ]도 쓸 수 있어요.")
