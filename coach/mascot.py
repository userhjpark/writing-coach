"""내 코치: a small original pencil with a face, shown while the model works.

Pure CSS: a gentle bob and three waiting lines that take turns. The server does nothing while
it waits, and users who prefer less motion see one still line.
"""
from contextlib import contextmanager

import streamlit as st

LINES = ["사전 뒤적이는 중… 📖", "더 멋진 말 찾는 중!", "잠깐만, 거의 다 됐어!"]

_STYLE = """<style>
.nc-wait{display:flex;align-items:center;gap:12px;padding:6px 2px}
.nc-pencil{width:52px;height:52px;animation:nc-bob 1.6s ease-in-out infinite}
.nc-name{font-weight:600;font-size:.85rem;opacity:.7}
.nc-lines{position:relative;height:1.5em;min-width:14em}
.nc-lines span{position:absolute;left:0;top:0;opacity:0;animation:nc-line 6s infinite}
.nc-lines span:nth-child(2){animation-delay:2s}
.nc-lines span:nth-child(3){animation-delay:4s}
@keyframes nc-bob{0%,100%{transform:translateY(0) rotate(-6deg)}50%{transform:translateY(-6px) rotate(6deg)}}
@keyframes nc-line{0%{opacity:0}4%,30%{opacity:1}34%,100%{opacity:0}}
@media (prefers-reduced-motion:reduce){.nc-pencil{animation:none}
.nc-lines span{animation:none}.nc-lines span:first-child{opacity:1}}
</style>"""

_PENCIL = """<svg class="nc-pencil" viewBox="0 0 64 64" role="img" aria-label="내 코치">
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


def mascot_html() -> str:
    lines = "".join(f"<span>{line}</span>" for line in LINES)
    return (f'{_STYLE}<div class="nc-wait">{_PENCIL}<div><div class="nc-name">내 코치</div>'
            f'<div class="nc-lines">{lines}</div></div></div>')


@contextmanager
def waiting():
    """Show the mascot while the block runs, and take it away afterwards, whatever happens."""
    holder = st.empty()
    holder.html(mascot_html())
    try:
        yield
    finally:
        holder.empty()
