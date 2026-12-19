"""12/19 (user testing): the question and my answer, and the "표현 추천 받기" button, looked like one step, so people thought
the button sends the answer.

What the button really does with the answer (checked here): it sends my writing and my answer to the AI model, which
reads them and looks in the dictionary for expressions to suggest. The answer is only background for choosing what to
search for: the coach does not reply to it or grade it, never puts it into my text, and shows it again above the
rewrite box ("내 대답"). The page is now two steps with small headings, more space between them, a wider button and a
one-line caption under it that says exactly that. The loading text in the yellow bubble also had a flaw: it went
completely invisible between the lines."""
import re

from fakes import call
from test_app import fake_services, send, start
from test_design_feedback import walk
from test_y2k_direction import contrast

from coach import mascot, theme

CAPTION = "AI 코치가 내 글과 대답을 읽고, 사전에서 바꿔 쓸 만한 표현을 찾아 줘요. 대답에 답장하지는 않아요."
HEAD_ONE, HEAD_TWO = "1단계 생각 더하기", "2단계 표현 바꾸기"


def page(tmp_path, answer="그냥 힘들었어요."):
    services = fake_services(
        tmp_path, call("ask_question", question="그때 어떤 마음이었나요?", reason="근거"),
        call("search_dictionary", query="발이 넓다", kind="idiom", reason="확인"),
        call("suggest_expressions", reason="맞다", suggestions=[
            {"target_code": "603249", "level": "멋드러지게", "replaces": "진짜 너무 피곤했다"}]))
    at = send(start(services), "진짜 너무 피곤했다.")
    at.text_area(key="answer_input").input(answer)
    return at, services


def test_the_button_sends_my_writing_and_my_answer_to_the_model_and_nothing_else_is_done_with_the_answer(tmp_path):
    at, services = page(tmp_path)
    at.button(key="suggest").click().run()
    request = services.model.requests[1]["messages"]  # the first request was the question
    user = request[-1]["content"] if isinstance(request[-1]["content"], str) else str(request[-1])
    assert "<answer" in user and "그냥 힘들었어요." in user and "진짜 너무 피곤했다." in user
    assert "사전" in request[0]["content"] and "답을 옮기거나 고쳐 쓰지 않는다" in request[0]["content"]  # background only
    assert at.text_area(key="revised_input").value == "진짜 너무 피곤했다."  # never inserted into my text
    assert "그냥 힘들었어요." in [t.value for t in at.text]  # shown again above the box as "내 대답"


def test_the_page_has_two_headed_steps_in_order(tmp_path):
    at, _ = page(tmp_path)
    shown = walk(at.main, [])
    heads = [s.value for s in at.subheader]
    assert HEAD_ONE in heads and HEAD_TWO in heads and heads.index(HEAD_ONE) < heads.index(HEAD_TWO)
    one = shown.index(HEAD_ONE)
    question = shown.index("그때 어떤 마음이었나요?")
    two = shown.index(HEAD_TWO)
    assert one < question < two  # the question and my answer are step 1, the button is step 2
    assert [s for s in heads if "①" in s or "②" in s] == []  # ① ② already number the phrases in the suggestions


def test_step_one_comes_before_the_answer_box_and_step_two_before_the_button(tmp_path):
    at, _ = page(tmp_path)
    labels = [getattr(n, "label", None) or getattr(n, "value", None) for n in walk_nodes(at.main)]
    assert labels.index(HEAD_ONE) < labels.index("내 대답") < labels.index(HEAD_TWO) < labels.index("표현 추천 받기")


def walk_nodes(node, out=None):
    out = [] if out is None else out
    for child in getattr(node, "children", {}).values():
        out.append(child)
        walk_nodes(child, out)
    return out


def test_the_caption_under_the_button_says_what_it_really_does(tmp_path):
    at, _ = page(tmp_path)
    texts = [getattr(n, "label", None) or getattr(n, "value", None) for n in walk_nodes(at.main)]
    button = texts.index("표현 추천 받기")
    assert texts[button + 1] == CAPTION  # directly under the button
    assert len(CAPTION) <= 52  # one line
    at.button(key="suggest").click().run()
    assert CAPTION in [c.value for c in at.caption]  # still there after it was used


def test_more_space_between_the_steps_and_a_wider_button():
    css = theme.CSS.replace(" ", "").replace("\n", "")
    gap = re.search(r"\.st-key-step_think_head,\.st-key-step_swap_head\{margin-top:([\d.]+)rem", css)
    assert gap and float(gap.group(1)) >= 2.4
    rule = re.search(r"\.st-key-suggestbutton\{([^}]*)\}", css).group(1)
    assert "width:100%" in rule and "min-height:3rem" in rule
    assert "background" not in rule and "border" not in rule and "gradient" not in rule  # only the size: same look as the others


# --- the loading text ---------------------------------------------------------------------------------

def keyframes(name):
    css = mascot.MASCOT_CSS.replace("\n", " ")
    body = re.search(r"@keyframes " + name + r"\{(.*?)\}\s*(?=@|\Z)", css, re.S).group(1)
    stops = sorted((float(p), float(o)) for ps, o in re.findall(r"([\d.%,]+)\{opacity:([\d.]+)\}", body)
                   for p in ps.replace("%", "").split(","))
    return stops


def opacity_at(stops, pct):
    for (a, x), (b, y) in zip(stops, stops[1:]):
        if a <= pct <= b:
            return x + (y - x) * (pct - a) / (b - a) if b > a else y
    return stops[-1][1]


def most_visible(name, period, delays, seconds):
    stops, lowest = keyframes(name), 1.0
    for step in range(int(seconds * 100)):
        t = 20 + step / 100  # steady state, after the first cycle
        lowest = min(lowest, max(opacity_at(stops, ((t - d) % period) / period * 100) for d in delays))
    return lowest


def test_the_loading_lines_never_leave_a_gap_and_never_fade_below_half():
    assert most_visible("nc-line", 6, [0, 2, 4], 12) >= 0.49


def test_the_tips_still_never_fade_below_half():
    assert most_visible("nc-tip", 30, [0, 5, 10, 15, 20, 25], 60) >= 0.49


def test_each_loading_line_is_fully_solid_for_most_of_its_turn():
    stops = keyframes("nc-line")
    solid = [p for p, o in stops if o == 1.0]
    assert (max(solid) - min(solid)) / 100 * 6 >= 1.4  # at least 1.4 s of every 2 s


def test_the_loading_text_is_dark_ink_on_the_yellow_bubble_with_strong_contrast():
    css = mascot.MASCOT_CSS.replace(" ", "")
    assert "background:#ffd84d" in css
    assert re.search(r"\.nc-lines\s*span\{[^}]*color:#1f1b16", mascot.MASCOT_CSS.replace("\n", ""))  # its own colour, not inherited
    assert contrast(theme.PALETTE["ink"], theme.PALETTE["pencil"]) >= 9
