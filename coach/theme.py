"""The look: a red-pen teacher marking a manuscript notebook.

Light mode is warm paper and ink; dark mode is the same notebook at night. The only colours are ink,
the red pen, pencil yellow and the green of inserted words (plus the paper tones). Body text is Gowun
Batang, UI text is Gowun Dodum. No gradients, shadows, pills, coloured left borders or decorations.
`light-dark()` follows whichever theme Streamlit is showing (config.toml has both themes).
"""
import streamlit as st

PALETTE = {
    "ink": "#1f1b16", "cream": "#f1e9d8",
    "paper": "#fbf7ee", "paper_shade": "#f1eadb", "night": "#26221e", "night_shade": "#312c26",
    "red": "#b3261e", "coral": "#e8806f",
    "pencil": "#ffd84d", "highlighter": "#fbe58b", "green": "#c9efc9",
    "sheet": "#ffffff", "night_sheet": "#1b1815",
}

# Ruled lines are a thin repeating line in a neutral brown, so they read on paper and on charcoal.
_RULES = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='40' height='34'%3E"
          "%3Cline x1='0' y1='33.5' x2='40' y2='33.5' stroke='rgb(120,100,70)' stroke-opacity='.08'/%3E%3C/svg%3E\")")

CSS = """
:root{
  --ink:light-dark(#1f1b16,#f1e9d8); --paper:light-dark(#fbf7ee,#26221e);
  --sheet:light-dark(#ffffff,#1b1815); --shade:light-dark(#f1eadb,#312c26); --pen:light-dark(#b3261e,#e8806f);
  --line:light-dark(#1f1b16,#f1e9d8);
  --ui:'Gowun Dodum',sans-serif; --writing:'Gowun Batang',serif;
}
[data-testid="stMain"]{background-image:__RULES__;background-attachment:local;background-position:0 12px}
[data-testid="stApp"],[data-testid="stApp"] [data-testid="stAppViewContainer"]{background-color:var(--paper)}
[data-testid="stSidebar"]{background:var(--shade)!important}
[data-testid="stSidebarContent"]{background:var(--shade)!important}
.st-key-theme_switch{position:fixed;top:.7rem;right:1.2rem;z-index:1000002;width:auto}
.st-key-theme_switch label p{font-size:.92rem}
.st-key-theme_switch label > div:first-of-type{border:1.5px solid var(--ink)!important;box-sizing:content-box}
.st-key-theme_switch label:has(input:not(:checked)) > div:first-of-type{background:var(--shade)!important}
.st-key-theme_switch label:has(input:not(:checked)) > div:first-of-type > div{background:var(--ink)!important}
.st-key-theme_switch label:has(input:checked) > div:first-of-type > div{background:var(--sheet)!important}
.st-key-theme_switch label:has(input:checked) > div:first-of-type{background:var(--pen)!important}
[data-testid="stHeader"]{background:var(--paper)}
[data-testid="stMainBlockContainer"]{max-width:46rem;padding-top:4.5rem;text-align:left}
html,body,[data-testid="stApp"],[data-testid="stApp"] *:not(mark):not(sup):not([data-testid="stIconMaterial"]){font-family:var(--ui)}
html,body,[data-testid="stApp"],.stMarkdown,p,li{line-height:2rem;color:var(--ink)}
h1{color:var(--ink);font-weight:700;font-size:2rem;letter-spacing:0;padding:0 0 .6rem}
h2,h3,[data-testid="stHeading"] h2,[data-testid="stHeading"] h3{font-weight:400;font-size:1.05rem;
  color:var(--pen);letter-spacing:.02em;padding:.4rem 0 .1rem}
[data-testid="stCaptionContainer"]{opacity:1!important}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] *,[data-testid="stWidgetLabel"] *{color:var(--ink)!important;font-size:.92rem}
[data-testid="stText"],[data-testid="stText"] *{white-space:pre-wrap;font-size:.98rem;line-height:1.75;color:var(--ink)}
textarea,input[type=text]{font-family:var(--writing)!important;font-size:18px!important;line-height:1.9!important;
  background:var(--sheet)!important;border:1.5px solid var(--ink)!important;border-radius:4px!important;
  color:var(--ink)!important;padding:.8rem 1rem!important}
[data-baseweb="textarea"],[data-baseweb="input"],[data-baseweb="base-input"]{background:var(--sheet)!important;
  border:0!important;border-radius:4px!important;box-shadow:none!important}
.st-key-sheet_text,.st-key-sheet_question,.st-key-sheet_decision,.st-key-sheet_thoughts,
[class*="st-key-sheet_"],[data-testid="stVerticalBlockBorderWrapper"]{background:var(--sheet)!important;
  border:1px solid var(--ink)!important;border-radius:4px!important;padding:.9rem 1.2rem;box-shadow:none}
.st-key-sheet_text [data-testid="stHtml"] div,.st-key-sheet_text [data-testid="stHtml"]{font-size:18px;line-height:2.1}
.stButton button,[data-testid="stBaseButton-secondary"]{background:var(--sheet);color:var(--ink);
  border:1.5px solid var(--ink);border-radius:3px;box-shadow:none;font-size:.98rem;padding:.3rem 1rem}
.stButton button:hover,[data-testid="stBaseButton-secondary"]:hover{background:var(--shade);color:var(--pen);border-color:var(--pen)}
.stButton button:disabled{border-style:dashed;color:var(--ink)}
.st-key-start_today{width:100%}
.st-key-start_today button{width:100%;min-height:5rem;background:#ffd84d;color:#1f1b16;
  border:2px solid light-dark(#1f1b16,#f1e9d8);border-bottom:9px solid light-dark(#1f1b16,#f1e9d8);border-radius:14px;
  font-size:1.7rem;font-weight:700;transition:none}
.st-key-start_today button p{font-size:1.7rem;font-weight:700;line-height:1.3;color:#1f1b16}
.st-key-start_today button:hover{background:#ffd84d;color:#1f1b16;border-color:light-dark(#1f1b16,#f1e9d8);
  border-bottom-width:7px;transform:translateY(2px)}
.st-key-start_today button:active{border-bottom-width:3px;transform:translateY(6px)}
[data-testid="stAlert"],[data-testid="stAlertContainer"],[data-testid="stAlert"] > div{background:transparent!important;border:0!important;box-shadow:none!important;padding:.2rem 0!important;color:var(--pen)}
[data-testid="stAlert"] svg,[data-testid="stAlertDynamicIcon"]{display:none!important}
[data-testid="stAlert"] p,[data-testid="stAlertContainer"]{color:var(--pen)}
.stElementContainer:has(iframe){opacity:1!important;transition:none!important}
[data-testid="stExpander"] details{border:0;border-top:1px solid var(--ink);border-radius:0;background:transparent}
[data-testid="stRadio"] [role=radiogroup]{gap:1.1rem}
hr{border:0;border-top:1px solid var(--ink)}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
""".replace("__RULES__", _RULES)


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
    """"dark" or "light" only if I chose differently from the system or touched the switch, else None."""
    state = st.session_state
    if "theme_night" not in state:
        return None
    system = system_mode()
    differs = bool(state["theme_night"]) != (system == "dark")
    return mode_of(state["theme_night"], system) if differs or state.get("theme_touched") else None


def current_mode():
    """The mode the page is shown in (the mascot frame cannot see it, so it is told)."""
    return forced_mode() or mode_of(None, system_mode())


def _remember():
    st.session_state["theme_touched"] = True
    st.session_state["theme_choice"] = "dark" if st.session_state["theme_night"] else "light"


def apply_theme():
    """The 낮/밤 switch (top right, the toolbar menu is hidden) and the notebook CSS. Plain text of ours."""
    state = st.session_state
    if "theme_night" not in state and "theme_choice" in state:
        state["theme_night"] = state["theme_choice"] == "dark"
    with st.container(key="theme_switch"):
        st.toggle("밤", key="theme_night", value=system_mode() == "dark", on_change=_remember)
    forced = forced_mode()
    force = (f':root,[data-testid="stApp"],[data-testid="stSidebar"]{{color-scheme:{forced}!important}}' if forced else "")
    st.markdown(f"<style>{force}{CSS}</style>", unsafe_allow_html=True)
