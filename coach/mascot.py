"""내 코치: a small original pencil with a face, shown while the model works and on the start screen.

Drawn in the page itself (st.html), not in an iframe: the speech bubble and the tip box inherit the same font
as the buttons (Gowun Dodum) by construction, and there is no frame to size, no second font to load and no
opaque backdrop. The pencil is an <img> with a data URI (an inline SVG is stripped by the sanitizer), with
the pencil emoji as its fallback. Pure CSS (MASCOT_CSS, part of the page CSS): a gentle bob, three waiting
lines and six tips that take turns. Users who prefer less motion see one still line and one still tip.
"""
import base64
import html
from contextlib import contextmanager

import streamlit as st

LINES = ["사전 뒤적이는 중…", "더 멋진 말 찾는 중", "잠깐만, 거의 다 됐어"]

TIPS = [
    "팁: '너무' 대신 얼마나 그랬는지 장면으로 보여 주기!",
    "팁: 한 문장엔 한 가지 생각만!",
    "팁: '슬펐다' 말고 그때 뭘 했는지 써 보기!",
    "팁: 같은 말이 세 번 나오면 하나는 바꿔 보기!",
    "팁: 다 쓰면 소리 내서 한 번 읽어 보기!",
    "팁: 마지막 문장엔 내 생각 한 줄!",
]

# No font-family here on purpose: everything inherits the page's font (the same as the buttons).
# The bubble is pencil yellow with ink text, the tip box is a plain white sheet with a thin ink border.
MASCOT_CSS = """
.nc-row{display:flex;flex-wrap:wrap;align-items:center;gap:14px 22px;padding:8px 4px}
.nc-row.nc-start{flex-direction:column;align-items:flex-start}
.nc-wait,.nc-greet{display:flex;align-items:center}
.nc-wait{gap:12px}.nc-greet{gap:22px}
.nc-pencil{animation:nc-bob 1.6s ease-in-out infinite}
.nc-wait .nc-pencil{width:64px;height:64px}
.nc-greet .nc-pencil{width:112px;height:112px}
.nc-name{font-size:.8rem;line-height:1.4;color:#1f1b16}
.nc-lines{position:relative;height:1.5em;min-width:12em;font-size:1rem;line-height:1.5;color:#1f1b16}
.nc-lines span{position:absolute;left:0;top:0;opacity:0;animation:nc-line 6s infinite}
.nc-lines span:nth-child(2){animation-delay:2s}
.nc-lines span:nth-child(3){animation-delay:4s}
.nc-bubble{position:relative;background:#ffd84d;color:#1f1b16;border-radius:16px;padding:10px 18px}
.nc-greet .nc-bubble{padding:10px 18px;font-size:1rem;line-height:1.5;max-width:20em;word-break:keep-all}
.nc-bubble:before{content:"";position:absolute;left:-12px;top:50%;margin-top:-10px;border-style:solid;border-width:10px 12px 10px 0;border-color:transparent #ffd84d transparent transparent}
.nc-tips{display:grid;flex:0 1 auto;max-width:100%;box-sizing:border-box;border:1px solid #1f1b16;border-radius:4px;background:#ffffff;color:#1f1b16;font-size:1rem;line-height:1.55;word-break:keep-all}
.nc-row.nc-start .nc-tips{align-self:center;flex:0 1 auto}
.nc-tip-item{grid-area:1/1;padding:.45em 1em;opacity:0;animation:nc-tip 30s infinite;word-break:keep-all;overflow-wrap:break-word}
.nc-tip-item:nth-child(2){animation-delay:5s}.nc-tip-item:nth-child(3){animation-delay:10s}
.nc-tip-item:nth-child(4){animation-delay:15s}.nc-tip-item:nth-child(5){animation-delay:20s}.nc-tip-item:nth-child(6){animation-delay:25s}
@media (max-width:560px){.nc-greet .nc-pencil{width:80px;height:80px}.nc-tips{flex-basis:100%}}
@keyframes nc-bob{0%,100%{transform:translateY(0) rotate(-6deg)}50%{transform:translateY(-6px) rotate(6deg)}}
@keyframes nc-line{0%{opacity:0}4%,30%{opacity:1}34%,100%{opacity:0}}
@keyframes nc-tip{0%{opacity:0}2%,15%{opacity:1}17%,100%{opacity:0}}
@media (prefers-reduced-motion:reduce){.nc-pencil{animation:none}
.nc-lines span{animation:none}.nc-lines span:first-child{opacity:1}
.nc-tip-item{animation:none}.nc-tip-item:first-child{opacity:1}}
"""

_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">
<rect x="24" y="4" width="16" height="9" rx="4" fill="#f4a6b8"/>
<rect x="24" y="13" width="16" height="4" fill="#c9ced6"/>
<rect x="24" y="17" width="16" height="28" fill="#ffd35c"/>
<rect x="35" y="17" width="5" height="28" fill="#f2bd3a"/>
<polygon points="24,45 40,45 32,59" fill="#f5d9b0"/>
<polygon points="29.5,54 34.5,54 32,59" fill="#4a4a55"/>
<circle cx="28.5" cy="28" r="1.8" fill="#333"/>
<circle cx="35.5" cy="28" r="1.8" fill="#333"/>
<circle cx="26.5" cy="32.5" r="2.2" fill="#ff9aa8" opacity=".7"/>
<circle cx="37.5" cy="32.5" r="2.2" fill="#ff9aa8" opacity=".7"/>
<path d="M29 33.5 Q32 37 35 33.5" stroke="#333" stroke-width="1.5" fill="none" stroke-linecap="round"/>
</svg>"""


def _pencil() -> str:
    uri = base64.b64encode(_SVG.encode("utf-8")).decode("ascii")
    return f'<img class="nc-pencil" alt="✏️" src="data:image/svg+xml;base64,{uri}">'


def _tips() -> str:
    """The tip box beside the mascot: one tip at a time, taking turns by CSS."""
    items = "".join(f'<div class="nc-tip-item">{html.escape(tip, quote=False)}</div>' for tip in TIPS)
    return f'<div class="nc-tips">{items}</div>'


def mascot_html() -> str:
    lines = "".join(f"<span>{line}</span>" for line in LINES)
    return (f'<div class="nc-row"><div class="nc-wait">{_pencil()}<div class="nc-bubble">'
            f'<div class="nc-name">내 코치</div><div class="nc-lines">{lines}</div></div></div>{_tips()}</div>')


def greeting_html(text: str = "안녕! 오늘도 세 문장만 써 볼까?") -> str:
    return (f'<div class="nc-row nc-start"><div class="nc-greet">{_pencil()}<div class="nc-bubble">{text}</div></div>'
            f'{_tips()}</div>')


def show_greeting():
    """The start screen: the pencil says 안녕!. The HTML is ours, never the user's text."""
    st.html(greeting_html())


@contextmanager
def waiting():
    """Show the mascot while the block runs, and take it away afterwards, whatever happens."""
    holder = st.empty()
    with holder:
        st.html(mascot_html())
    try:
        yield
    finally:
        holder.empty()
