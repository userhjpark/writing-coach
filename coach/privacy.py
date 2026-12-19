"""The privacy sentence under "코치에게 보내기": what really happens to the text, in the mode the app runs in.

- model on: the text goes to the AI model when I press the button (and the app saves it only if saving is on);
- the public page (Streamlit Community Cloud) with the coach on (since 12/19): sent to the model, never saved;
- the public page without the coach (a wrong model name in the secrets): nothing sent, nothing saved, but the text
  still reaches the server that runs the page, so it says that;
- no model otherwise: detection only. It does not claim "this computer", because a public page with no secrets at all
  looks the same.
It is a plain caption: no pop-up, no consent prompt.
"""

ASK_NO_PERSONAL = "이름이나 주소 같은 개인정보는 빼고 써 주세요."


def privacy_line(model: bool, saving: bool, hosted: bool) -> str:
    if hosted and model:  # the public page with the coach on: sent to the model, never saved
        return f"보내기를 누르면 이 글이 표현 코치를 위해 AI 모델로 전달돼요. {ASK_NO_PERSONAL} 글은 서버에 저장되지 않고, 창을 닫으면 사라져요."
    if hosted:
        return ("이 글은 표현을 찾는 데만 쓰이고, 파일로 저장하거나 AI 모델로 보내지 않아요. "
                "다만 이 페이지를 돌리는 서버에는 전달되니, " + ASK_NO_PERSONAL
                + " 창을 닫으면 사라져요.")
    if not model:
        return "이 글은 표현을 찾는 데만 쓰이고, AI 모델로 보내지도 파일로 저장하지도 않아요."
    saved = "글은 이 컴퓨터에만 저장돼요." if saving else "글은 저장되지 않아요."
    return f"보내기를 누르면 이 글이 표현 코치를 위해 AI 모델로 전달돼요. {ASK_NO_PERSONAL} {saved}"
