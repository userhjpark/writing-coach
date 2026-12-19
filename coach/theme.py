"""The look: Y2K diary decorating (다꾸), clean like iOS app icons, readable first.

Felt-textured sky blue by day and deep navy at night. Paper stays paper in both modes (cream, ink text), so
my writing is always dark ink on light paper. Decoration sits only at the edges: a paper clip on the torn
cream paper with my writing, a small binder clip on the coach's question, slightly rotated scraps for the
suggestion notes. The start screen and 코치의 생각 are refined Windows-7-style windows. Buttons are rounded
and only subtly glossy. Gradients are used only for buttons and window title bars. Body text is Gowun Dodum,
my own writing is Gowun Batang. `light-dark()` follows whichever theme is showing (config.toml has both).
References (stock images, not copied into the app; recreated here in CSS and SVG): torn paper with clips,
glossy button sets, a blank classic window. See worklog.md.
"""
import streamlit as st

from coach.mascot import MASCOT_CSS

PALETTE = {
    "ink": "#1f1b16", "cream": "#f3ecdc", "sheet": "#fbf6e9", "white": "#ffffff", "edge": "#d8ccb0",
    "sky_top": "#e3f0fb", "sky": "#c9e0f6", "sky_bottom": "#bcd8f2", "sky_shade": "#b4d3f0", "navy_ink": "#0e2340",
    "dusk_top": "#445a88", "dusk": "#3d5281", "dusk_bottom": "#33466f", "dusk_shade": "#2e3f66",
    "red": "#b3261e", "red_deep": "#650d09", "coral": "#ffcdc0",
    "pencil": "#ffd84d", "note": "#fff4c2", "highlighter": "#fbe58b", "green": "#c9efc9",
    "blue_hi": "#cfe6ff", "blue_lo": "#8fc1f5", "blue_edge": "#3b7fc4",
    "green_hi": "#e6f6b8", "green_lo": "#b8db6e", "green_edge": "#7fa33a",
    "pink_hi": "#fde6f0", "pink_lo": "#f6b3d0", "pink_edge": "#d9689b",
    "bar_hi": "#2f78c8", "bar_lo": "#1f5aa0", "bar_edge": "#2a62a8",
    "clip_blue": "#3f6aa8", "clip_steel": "#aeb6c2", "wire": "#6b6b6b",
}

# The crumpled-paper tile (scripts/make_paper.py): a grey image laid over the blue gradient with soft-light, so the blues stay.
_PAPER = 'url("app/static/paper.png")'
# A paper clip (grey wire), a small blue binder clip, a heart for the window title bars, three window buttons.
_PAPER_CLIP = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='22' height='54' viewBox='0 0 22 54'%3E"
               "%3Cpath d='M6 44V12a5 5 0 0 1 10 0v30a3 3 0 0 1-6 0V15' fill='none' stroke='%236b6b6b' stroke-width='1.8' stroke-linecap='round'/%3E%3C/svg%3E\")")
_BINDER_CLIP = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='54' height='52' viewBox='0 0 54 52'%3E"
                "%3Cpath d='M17 30C14 12 20 3 27 3s13 9 10 27' fill='none' stroke='%23aeb6c2' stroke-width='2.6' stroke-linecap='round'/%3E"
                "%3Cpath d='M21 30C20 18 23 10 27 10s7 8 6 20' fill='none' stroke='%23aeb6c2' stroke-width='2' stroke-linecap='round'/%3E"
                "%3Crect x='5' y='29' width='44' height='16' rx='2' fill='%233f6aa8'/%3E%3Crect x='5' y='29' width='44' height='4' rx='2' fill='%23ffffff' fill-opacity='.25'/%3E%3C/svg%3E\")")
_HEART = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='18' height='16' viewBox='0 0 18 16'%3E"
          "%3Cpath d='M9 14.5 2.2 8A4.1 4.1 0 0 1 9 3.2 4.1 4.1 0 0 1 15.8 8z' fill='none' stroke='%23ffffff' stroke-width='1.7' stroke-linejoin='round'/%3E%3C/svg%3E\")")
_WINDOW_BUTTONS = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='72' height='22' viewBox='0 0 72 22'%3E"
                   "%3Crect x='1' y='1' width='20' height='18' rx='5' fill='%23cfe6ff' stroke='%23ffffff'/%3E%3Cpath d='M6 14h10' stroke='%231f5aa0' stroke-width='2'/%3E"
                   "%3Crect x='26' y='1' width='20' height='18' rx='5' fill='%23cfe6ff' stroke='%23ffffff'/%3E%3Crect x='32' y='6' width='8' height='7' fill='none' stroke='%231f5aa0' stroke-width='1.6'/%3E"
                   "%3Crect x='51' y='1' width='20' height='18' rx='5' fill='%23f6b3d0' stroke='%23ffffff'/%3E%3Cpath d='M57 6l8 8M65 6l-8 8' stroke='%237d130e' stroke-width='2'/%3E%3C/svg%3E\")")

CSS = """
:root{
  --ink:#1f1b16; --sheet:#fbf6e9; --white:#ffffff; --edge:#d8ccb0;
  --bg:light-dark(#c9e0f6,#3d5281); --shade:light-dark(#b4d3f0,#2e3f66);
  --bg-top:light-dark(#e3f0fb,#445a88); --bg-bottom:light-dark(#bcd8f2,#33466f);
  --fg:light-dark(#0e2340,#f3ecdc); --pen:light-dark(#650d09,#ffcdc0);
  --glow:light-dark(rgba(255,255,255,.55),rgba(150,180,240,.06));
  --ui:'Gowun Dodum','Noto Sans KR','Apple SD Gothic Neo','Malgun Gothic','Segoe UI Symbol','Apple Symbols',sans-serif;
  --writing:'Gowun Batang','Noto Serif KR','AppleMyungjo','Batang',serif; --display:'Archivo Black','Arial Black',sans-serif;
}
[data-testid="stApp"]{background-color:var(--bg);background-image:__PAPER__,radial-gradient(ellipse 70% 55% at 50% 12%,var(--glow),transparent 70%),linear-gradient(to bottom,var(--bg-top),var(--bg-bottom));
  background-size:512px 512px,auto,auto;background-blend-mode:soft-light,normal,normal;background-attachment:fixed}
[data-testid="stApp"],[data-testid="stApp"] *{word-break:keep-all;overflow-wrap:anywhere}
[data-testid="stAppViewContainer"],[data-testid="stMain"],[data-testid="stHeader"]{background:none!important}
[data-testid="stSidebar"]{background-color:var(--shade)!important;background-image:__PAPER__!important;
  background-size:512px 512px!important;background-blend-mode:soft-light!important}
[data-testid="stSidebarContent"]{background:transparent!important}
[data-testid="stSidebar"] *{color:var(--fg)}
.st-key-theme_switch{width:auto;padding:.3rem .6rem}
.st-key-theme_switch label p{font-size:.92rem}
.st-key-theme_switch label > div:first-of-type{border:1.5px solid var(--fg)!important;box-sizing:content-box}
.st-key-theme_switch label:has(input:not(:checked)) > div:first-of-type{background:var(--shade)!important}
.st-key-theme_switch label:has(input:not(:checked)) > div:first-of-type > div{background:var(--fg)!important}
.st-key-theme_switch label:has(input:checked) > div:first-of-type{background:var(--pen)!important}
.st-key-theme_switch label:has(input:checked) > div:first-of-type > div{background:var(--white)!important}
[data-testid="stMainBlockContainer"]{max-width:46rem;padding-top:4.5rem;text-align:left}
html,body,[data-testid="stApp"] *:not(mark):not(sup):not([data-testid="stIconMaterial"]){font-family:var(--ui)}
html,body,[data-testid="stApp"],.stMarkdown,p,li{line-height:2rem;color:var(--fg)}
.st-key-title_block{margin-bottom:2.4rem}
.st-key-title_block h1{font-family:var(--display)!important;font-weight:400;font-size:3.6rem;line-height:1.05;
  letter-spacing:.01em;padding:0;word-break:keep-all}
.st-key-title_block h1 *{font-family:var(--display)!important}
.nc-subtitle{font-size:1.25rem;line-height:1.5;margin-top:.5rem;color:var(--fg)}
@media (max-width:640px){.st-key-title_block h1{font-size:2.5rem}}
h1{color:var(--fg);font-weight:700;font-size:2rem;letter-spacing:0;padding:0 0 .6rem}
h2,h3,[data-testid="stHeading"] h2,[data-testid="stHeading"] h3{font-weight:400;font-size:1.05rem;
  color:var(--pen);letter-spacing:.02em;padding:.4rem 0 .1rem}
[data-testid="stCaptionContainer"]{opacity:1!important}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] *,[data-testid="stWidgetLabel"] *,
[data-testid="stCheckbox"] label *,[data-testid="stRadio"] label *,[data-testid="stExpander"] summary *{color:var(--fg)!important;font-size:.95rem}
[data-testid="stText"],[data-testid="stText"] *{white-space:pre-wrap;font-size:.98rem;line-height:1.75;color:var(--fg)}
textarea,input[type=text]{font-family:var(--writing)!important;font-size:18px!important;line-height:1.9!important;
  background:var(--sheet)!important;border:1.5px solid var(--ink)!important;border-radius:6px!important;
  color:var(--ink)!important;padding:.8rem 1rem!important}
[data-baseweb="textarea"],[data-baseweb="input"],[data-baseweb="base-input"]{background:var(--sheet)!important;
  border:0!important;border-radius:6px!important;box-shadow:none!important}
.st-key-sheet_text{position:relative;background:var(--sheet);border:1px solid var(--edge,#d8ccb0);border-radius:4px;box-shadow:none;
  padding:1.3rem 3.6rem 1.9rem 1.5rem;font-size:18px;
  clip-path:polygon(0 0,100% 0,100% calc(100% - 9px),96% calc(100% - 3px),92% calc(100% - 8px),87% calc(100% - 2px),82% calc(100% - 7px),76% calc(100% - 1px),70% calc(100% - 6px),63% calc(100% - 3px),57% calc(100% - 9px),50% calc(100% - 2px),43% calc(100% - 7px),36% calc(100% - 1px),30% calc(100% - 8px),23% calc(100% - 3px),17% calc(100% - 7px),10% calc(100% - 1px),5% calc(100% - 6px),0 calc(100% - 3px))}
.st-key-sheet_text::before{content:"";position:absolute;top:2px;right:1.3rem;width:22px;height:54px;
  background:__PAPER_CLIP__ no-repeat center/contain;pointer-events:none}
.st-key-sheet_text [data-testid="stHtml"],.st-key-sheet_text [data-testid="stHtml"] div{font-size:18px;line-height:2.1}
.st-key-sheet_question{position:relative;margin-top:1.6rem}
.st-key-sheet_question::before{content:"";position:absolute;top:-24px;right:1.6rem;width:54px;height:52px;
  background:__BINDER_CLIP__ no-repeat center/contain;pointer-events:none}
.st-key-sheet_note_1{transform:rotate(-.7deg)}
.st-key-sheet_note_2{transform:rotate(.6deg)}
.st-key-sheet_note_3{transform:rotate(-.4deg)}
.st-key-sheet_note_4{transform:rotate(.5deg)}
[class*="st-key-sheet_"]{--fg:#1f1b16;--pen:#b3261e}
[data-testid="stHtml"]{color:var(--fg)}
[class*="st-key-sheet_"] label:has(input:not(:checked)) > div:first-of-type{background:var(--edge)!important;border:1.5px solid var(--ink);box-sizing:content-box}
.st-key-sheet_question,.st-key-sheet_decision,.st-key-sheet_first,.st-key-sheet_final,
[class*="st-key-sheet_note_"],[class*="st-key-sheet_spell_"],[class*="st-key-sheet_sentence_"],[class*="st-key-sheet_entry_"],
[data-testid="stVerticalBlockBorderWrapper"]{background:var(--sheet)!important;
  border:1px solid var(--ink)!important;border-radius:4px!important;padding:.9rem 1.2rem;box-shadow:none}
.st-key-sheet_question{background:var(--white)!important}
[class*="st-key-sheet_note_"],[class*="st-key-sheet_spell_"]{border-color:var(--edge,#d8ccb0)!important}
.st-key-window_start,.st-key-window_thoughts{position:relative;background:var(--white);border:1.5px solid #2a62a8;
  border-radius:12px;padding:3.1rem 1.3rem 1.1rem;overflow:hidden;box-shadow:none}
[class*="st-key-window_"]{--fg:#1f1b16;--pen:#b3261e}
.st-key-window_start::before,.st-key-window_thoughts::before{content:"";position:absolute;top:0;left:0;right:0;height:2.3rem;
  box-sizing:border-box;padding-left:2.7rem;line-height:2.3rem;font-size:.95rem;color:#ffffff;
  background:__HEART__ no-repeat .9rem center/18px 16px,
    linear-gradient(rgba(255,255,255,.14),rgba(255,255,255,0) 55%),linear-gradient(#2f78c8,#1f5aa0)}
.st-key-window_start::before{content:"내 코치"}
.st-key-window_start [data-testid="stCaptionContainer"]{text-align:center}
.st-key-window_start{animation:nc-rise .6s ease-out both}
.st-key-window_thoughts::before{content:"코치의 생각"}
.st-key-window_start::after,.st-key-window_thoughts::after{content:"";position:absolute;top:.38rem;right:.8rem;width:72px;height:22px;
  background:__WINDOW_BUTTONS__ no-repeat center/contain;pointer-events:none}
.st-key-window_thoughts [data-testid="stHeading"]{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.stButton button,[data-testid="stBaseButton-secondary"]{color:var(--ink);border:1.5px solid #3b7fc4;border-radius:12px;box-shadow:none;
  font-size:.98rem;padding:.35rem 1.1rem;
  background:linear-gradient(rgba(255,255,255,.55),rgba(255,255,255,0) 50%),linear-gradient(#cfe6ff,#8fc1f5)}
.stButton button p{color:var(--ink)!important}
.st-key-judge button,[class*="st-key-rejudge_"] button{border-color:#7fa33a;border-radius:12px;
  background:linear-gradient(rgba(255,255,255,.55),rgba(255,255,255,0) 50%),linear-gradient(#e6f6b8,#b8db6e)}
.st-key-finish button{border-color:#d9689b;border-radius:12px;
  background:linear-gradient(rgba(255,255,255,.55),rgba(255,255,255,0) 50%),linear-gradient(#fde6f0,#f6b3d0)}
/* One hover and press feedback for every real button on every page, the same in light and dark: it lifts a pixel and
   brightens on hover, sinks a pixel and dims a little when pressed, and shows a ring for the keyboard. No shadows. */
.stButton button,.stDownloadButton button,.stFormSubmitButton button,[data-testid="stBaseButton-secondary"],[data-testid="stBaseButton-primary"]{
  transition:transform .12s ease,filter .12s ease}
.stButton button:hover:not(:disabled),.stDownloadButton button:hover:not(:disabled),.stFormSubmitButton button:hover:not(:disabled),
[data-testid="stBaseButton-secondary"]:hover:not(:disabled),[data-testid="stBaseButton-primary"]:hover:not(:disabled){
  filter:brightness(1.07) saturate(1.08);transform:translateY(-1px);color:var(--ink)}
.stButton button:active:not(:disabled),.stDownloadButton button:active:not(:disabled),.stFormSubmitButton button:active:not(:disabled),
[data-testid="stBaseButton-secondary"]:active:not(:disabled),[data-testid="stBaseButton-primary"]:active:not(:disabled){
  filter:brightness(.94);transform:translateY(1px)}
.stButton button:focus-visible,.stDownloadButton button:focus-visible,.stFormSubmitButton button:focus-visible,
[data-testid="stBaseButton-secondary"]:focus-visible,[data-testid="stBaseButton-primary"]:focus-visible{outline:2px solid var(--pen);outline-offset:2px}
.stButton button:disabled{border-style:dashed;border-color:#3b7fc4;color:var(--ink);filter:none;opacity:1}
.st-key-start_today,.st-key-suggest{width:100%}
.st-key-suggest button{width:100%;min-height:3rem}
.st-key-step_think_head,.st-key-step_swap_head{margin-top:2.6rem;margin-bottom:.5rem}
.st-key-start_today button{width:100%;min-height:3.8rem;border-radius:16px;font-size:1.35rem}
.st-key-start_today button p{font-size:1.35rem;line-height:1.3}
[data-testid="stAlert"],[data-testid="stAlertContainer"],[data-testid="stAlert"] > div{background:transparent!important;border:0!important;box-shadow:none!important;padding:.2rem 0!important;color:var(--pen)}
[data-testid="stAlert"] svg,[data-testid="stAlertDynamicIcon"]{display:none!important}
[data-testid="stAlert"] p,[data-testid="stAlertContainer"]{color:var(--pen)!important}
.stElementContainer:has(.nc-row){opacity:1!important;transition:none!important}
__MASCOT__
[data-testid="stSidebarNav"] li:first-of-type [data-testid="stSidebarNavLink"] p{display:none}
[data-testid="stSidebarNav"] li:first-of-type [data-testid="stSidebarNavLink"] span{height:auto!important;display:block;overflow:visible!important;width:auto!important;white-space:nowrap}
[data-testid="stSidebarNav"] li:first-of-type [data-testid="stSidebarNavLink"] span::after{content:"글쓰기";visibility:visible;display:block;height:2rem;line-height:2rem;font-size:.95rem;color:var(--fg)}
[data-testid="stExpander"] details{border:0;border-top:1px solid var(--fg);border-radius:0;background:transparent}
[data-testid="stRadio"] [role=radiogroup]{gap:1.1rem}
hr{border:0;border-top:1px solid var(--fg)}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}.st-key-window_start{opacity:1;transform:none}}
"""
for _name, _value in (("__MASCOT__", MASCOT_CSS), ("__PAPER__", _PAPER), ("__PAPER_CLIP__", _PAPER_CLIP), ("__BINDER_CLIP__", _BINDER_CLIP),
                      ("__HEART__", _HEART), ("__WINDOW_BUTTONS__", _WINDOW_BUTTONS)):
    CSS = CSS.replace(_name, _value)


def mode_of(chosen, system):
    """"dark" or "light": my choice if I made one, else the system's, else light."""
    if chosen is not None:
        return "dark" if chosen else "light"
    return "dark" if system == "dark" else "light"


def system_mode():
    try:
        return st.context.theme.type
    except Exception:  # not inside a running page (tests, scripts)
        return None


def forced_mode():
    """"dark" or "light" only once I have chosen with the switch (the system's own theme is not trusted to
    be known on the first run), else None: follow the system."""
    return st.session_state.get("theme_choice")


def current_mode():
    """The mode the page is shown in (the mascot frame cannot see it, so it is told)."""
    return forced_mode() or mode_of(None, system_mode())


def _remember():
    st.session_state["theme_choice"] = "dark" if st.session_state["theme_night"] else "light"


def apply_theme():
    """The 낮/밤 switch (in the sidebar under the page links, the toolbar menu is hidden) and the notebook CSS."""
    state = st.session_state
    if "theme_choice" in state:  # my choice carries over to every page
        state["theme_night"] = state["theme_choice"] == "dark"
    with st.sidebar, st.container(key="theme_switch"):  # in the sidebar, under the page links: not over the toolbar
        st.toggle("밤", key="theme_night", value=system_mode() == "dark", on_change=_remember)
    forced = forced_mode()
    force = (f':root,[data-testid="stApp"],[data-testid="stSidebar"]{{color-scheme:{forced}!important}}' if forced else "")
    st.markdown(f"<style>{force}{CSS}</style>", unsafe_allow_html=True)
