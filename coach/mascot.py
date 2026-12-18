"""내 코치: a small original pencil with a face, shown while the model works.

Drawn in an iframe as an <img> with a data URI (an inline SVG was stripped and cut off by st.html),
with the ✏️ emoji as its fallback. Pure CSS: a gentle bob and three waiting lines that take turns.
The server does nothing while it waits, and users who prefer less motion see one still line.
"""
import base64
from contextlib import contextmanager

import streamlit as st

LINES = ["사전 뒤적이는 중…", "더 멋진 말 찾는 중", "잠깐만, 거의 다 됐어"]

# The bubbles are pencil yellow with ink text, so they read on the paper and on the night page, whatever
# theme the app shows (an iframe cannot see it). The font is the app's own, served from static/fonts.
_STYLE = """<style>
@font-face{font-family:'Gowun Dodum';src:url(/app/static/fonts/GowunDodum-Regular.woff2) format('woff2')}
html,body{margin:0;padding:0;background:transparent;font-family:'Gowun Dodum',sans-serif;color:#1f1b16}
.nc-wait,.nc-greet{display:flex;align-items:center;padding:8px 4px}
.nc-wait{gap:12px}.nc-greet{gap:26px}
.nc-pencil{animation:nc-bob 1.6s ease-in-out infinite}
.nc-wait .nc-pencil{width:64px;height:64px}
.nc-greet .nc-pencil{width:132px;height:132px}
.nc-name{font-size:.8rem;opacity:.75}
.nc-lines{position:relative;height:1.5em;min-width:13em;font-size:1rem}
.nc-lines span{position:absolute;left:0;top:0;opacity:0;animation:nc-line 6s infinite}
.nc-lines span:nth-child(2){animation-delay:2s}
.nc-lines span:nth-child(3){animation-delay:4s}
.nc-bubble{position:relative;background:#ffd84d;border-radius:16px;padding:10px 18px}
.nc-greet .nc-bubble{padding:18px 28px;font-size:1.75rem;line-height:1.35}
.nc-bubble:before{content:"";position:absolute;left:-12px;top:50%;margin-top:-10px;border:10px solid transparent;border-right-color:#ffd84d;border-left:0}
@keyframes nc-bob{0%,100%{transform:translateY(0) rotate(-6deg)}50%{transform:translateY(-6px) rotate(6deg)}}
@keyframes nc-line{0%{opacity:0}4%,30%{opacity:1}34%,100%{opacity:0}}
@media (prefers-reduced-motion:reduce){.nc-pencil{animation:none}
.nc-lines span{animation:none}.nc-lines span:first-child{opacity:1}}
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

HEIGHT = 96  # the whole pencil fits, with room for the bobbing
GREETING_HEIGHT = 180


def _pencil() -> str:
    uri = base64.b64encode(_SVG.encode("utf-8")).decode("ascii")
    return f'<img class="nc-pencil" alt="✏️" src="data:image/svg+xml;base64,{uri}">'


def _page(body: str) -> str:
    return (f'<!doctype html><html><head><meta charset="utf-8">{_STYLE}</head>'
            f"<body>{body}</body></html>")


def mascot_html() -> str:
    lines = "".join(f"<span>{line}</span>" for line in LINES)
    return _page(f'<div class="nc-wait">{_pencil()}<div class="nc-bubble"><div class="nc-name">내 코치</div>'
                 f'<div class="nc-lines">{lines}</div></div></div>')


def greeting_html(text: str = "안녕! 오늘도 세 문장만 써 볼까?") -> str:
    return _page(f'<div class="nc-greet">{_pencil()}<div class="nc-bubble">{text}</div></div>')


def show_greeting():
    """The start screen: the pencil says 안녕!. The HTML is ours, never the user's text."""
    st.iframe(greeting_html(), height=GREETING_HEIGHT)


@contextmanager
def waiting():
    """Show the mascot while the block runs, and take it away afterwards, whatever happens."""
    holder = st.empty()
    with holder:
        st.iframe(mascot_html(), height=HEIGHT)
    try:
        yield
    finally:
        holder.empty()
