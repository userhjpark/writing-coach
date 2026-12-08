"""Writing coach web page. Run with: streamlit run app.py

Privacy: a draft lives only in this browser session's memory (st.session_state).
This page never writes it to disk, so the deployed app keeps no one's writing.
"""
import streamlit as st

from coach.text_stats import count_eojeol

st.set_page_config(page_title="글쓰기 표현 코치", page_icon="✍️")

st.title("글쓰기 표현 코치")
st.caption("쓴 글은 이 브라우저 세션 안에서만 쓰이고 서버에 저장되지 않습니다. 창을 닫으면 사라집니다.")

draft = st.text_area("하고 싶은 말을 써 보세요", height=200, max_chars=2000)

if st.button("코치에게 보내기"):
    if draft.strip():
        st.session_state["draft"] = draft
    else:
        st.warning("먼저 글을 써 주세요.")

if st.session_state.get("draft"):
    st.subheader("내 글")
    st.write(st.session_state["draft"])
    st.markdown(f"어절 수: {count_eojeol(st.session_state['draft'])} (kiwipiepy)")
    st.info("질문과 표현 제안 기능은 준비 중입니다.")
