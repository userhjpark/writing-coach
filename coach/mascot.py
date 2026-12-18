"""내 코치: a small original pencil with a face, shown while the model works.

Drawn in an iframe as an <img> with a data URI (an inline SVG was stripped and cut off by st.html),
with the ✏️ emoji as its fallback. Pure CSS: a gentle bob and three waiting lines that take turns.
The server does nothing while it waits, and users who prefer less motion see one still line.
"""
import base64
import html
from contextlib import contextmanager

import streamlit as st

from coach.theme import current_mode

LINES = ["사전 뒤적이는 중…", "더 멋진 말 찾는 중", "잠깐만, 거의 다 됐어"]

# The bubbles are pencil yellow with ink text, so they read on the paper and on the night page, whatever
# theme the app shows (an iframe cannot see it). The font is the app's own, served from static/fonts.
TIPS = [
    "팁: '너무' 대신 얼마나 그랬는지 장면으로 보여 주기!",
    "팁: 한 문장엔 한 가지 생각만!",
    "팁: '슬펐다' 말고 그때 뭘 했는지 써 보기!",
    "팁: 같은 말이 세 번 나오면 하나는 바꿔 보기!",
    "팁: 다 쓰면 소리 내서 한 번 읽어 보기!",
    "팁: 마지막 문장엔 내 생각 한 줄!",
]

_STYLE = """<style>
@font-face{font-family:'Gowun Dodum';src:url(/app/static/fonts/GowunDodum-Regular.woff2) format('woff2')}
html,body{margin:0;padding:0;background:transparent;font-family:'Gowun Dodum',sans-serif;color:#1f1b16}
.nc-row{display:flex;flex-wrap:wrap;align-items:center;gap:14px 22px;padding:8px 4px}
.nc-wait,.nc-greet{display:flex;align-items:center}
.nc-wait{gap:12px}.nc-greet{gap:22px}
.nc-pencil{animation:nc-bob 1.6s ease-in-out infinite}
.nc-wait .nc-pencil{width:64px;height:64px}
.nc-greet .nc-pencil{width:112px;height:112px}
.nc-name{font-size:.8rem}
.nc-lines{position:relative;height:1.5em;min-width:12em;font-size:1rem}
.nc-lines span{position:absolute;left:0;top:0;opacity:0;animation:nc-line 6s infinite}
.nc-lines span:nth-child(2){animation-delay:2s}
.nc-lines span:nth-child(3){animation-delay:4s}
.nc-bubble{position:relative;background:#ffd84d;color:#1f1b16;border-radius:16px;padding:10px 18px}
.nc-greet .nc-bubble{padding:16px 22px;font-size:1.35rem;line-height:1.35;max-width:17em}
.nc-bubble:before{content:"";position:absolute;left:-12px;top:50%;margin-top:-10px;border:10px solid transparent;border-right-color:#ffd84d;border-left:0}
.nc-tips{position:relative;flex:1 1 13rem;min-width:13rem;height:4.6em;box-sizing:border-box;border:1px solid #1f1b16;border-radius:4px;background:#ffffff;color:#1f1b16;font-size:1rem;line-height:1.5}
.nc-tip-item{position:absolute;left:0;right:0;top:0;bottom:0;padding:.7em 1em;display:flex;align-items:center;opacity:0;animation:nc-tip 30s infinite}
.nc-tip-item:nth-child(2){animation-delay:5s}.nc-tip-item:nth-child(3){animation-delay:10s}
.nc-tip-item:nth-child(4){animation-delay:15s}.nc-tip-item:nth-child(5){animation-delay:20s}.nc-tip-item:nth-child(6){animation-delay:25s}
.nc-dark .nc-tips{background:#1b1815;color:#f1e9d8;border-color:#f1e9d8}
@media (max-width:560px){.nc-greet .nc-pencil{width:80px;height:80px}.nc-greet .nc-bubble{font-size:1.2rem}.nc-tips{flex-basis:100%}}
@keyframes nc-bob{0%,100%{transform:translateY(0) rotate(-6deg)}50%{transform:translateY(-6px) rotate(6deg)}}
@keyframes nc-line{0%{opacity:0}4%,30%{opacity:1}34%,100%{opacity:0}}
@keyframes nc-tip{0%{opacity:0}2%,15%{opacity:1}17%,100%{opacity:0}}
@media (prefers-reduced-motion:reduce){.nc-pencil{animation:none}
.nc-lines span{animation:none}.nc-lines span:first-child{opacity:1}
.nc-tip-item{animation:none}.nc-tip-item:first-child{opacity:1}}
</style>"""



# An SVG used as an image needs its xmlns. It is shown as <img>, so a sanitizer cannot strip it.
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


# Fits the frame to its content: Streamlit measures once when the frame loads, which can be before the
# fonts and the tip box have settled. This only sets this frame's own height; it reads and sends nothing.
_FIT = """<script>(function(){var f=window.frameElement;if(!f)return;
function fit(){f.style.height=Math.ceil(document.body.getBoundingClientRect().height)+"px"}
fit();addEventListener("load",fit);addEventListener("resize",fit);
if(window.ResizeObserver){new ResizeObserver(fit).observe(document.body)}
setTimeout(fit,300);setTimeout(fit,1200)})()</script>"""


def _page(body: str, dark: bool) -> str:
    """The frame is transparent. Streamlit's iframe element has the normal (light) colour scheme, so the page says
    light too: a page whose scheme differs from its frame gets an opaque backdrop (a black box in dark mode).
    The dark look of the tip box comes from the nc-dark class instead."""
    return (f'<!doctype html><html><head><meta charset="utf-8"><meta name="color-scheme" content="light">'
            f'{_STYLE}</head><body{" class=" + chr(34) + "nc-dark" + chr(34) if dark else ""}>{body}{_FIT}</body></html>')


def _is_dark(dark) -> bool:
    return current_mode() == "dark" if dark is None else bool(dark)


def mascot_html(dark=None) -> str:
    lines = "".join(f"<span>{line}</span>" for line in LINES)
    return _page(f'<div class="nc-row"><div class="nc-wait">{_pencil()}<div class="nc-bubble">'
                 f'<div class="nc-name">내 코치</div><div class="nc-lines">{lines}</div></div></div>{_tips()}</div>',
                 _is_dark(dark))


def greeting_html(text: str = "안녕! 오늘도 세 문장만 써 볼까?", dark=None) -> str:
    return _page(f'<div class="nc-row"><div class="nc-greet">{_pencil()}<div class="nc-bubble">{text}</div></div>'
                 f'{_tips()}</div>', _is_dark(dark))


def show_greeting():
    """The start screen: the pencil says 안녕!. The HTML is ours, never the user's text."""
    st.iframe(greeting_html(), height="content")


@contextmanager
def waiting():
    """Show the mascot while the block runs, and take it away afterwards, whatever happens."""
    holder = st.empty()
    with holder:
        st.iframe(mascot_html(), height="content")
    try:
        yield
    finally:
        holder.empty()
