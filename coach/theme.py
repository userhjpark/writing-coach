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
}

# Ruled lines are a thin repeating line in a neutral brown, so they read on paper and on charcoal.
_RULES = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='40' height='34'%3E"
          "%3Cline x1='0' y1='33.5' x2='40' y2='33.5' stroke='rgb(120,100,70)' stroke-opacity='.17'/%3E%3C/svg%3E\")")

CSS = """
:root{
  --ink:light-dark(#1f1b16,#f1e9d8); --paper:light-dark(#fbf7ee,#26221e);
  --shade:light-dark(#f1eadb,#312c26); --pen:light-dark(#b3261e,#e8806f);
  --line:light-dark(rgba(31,27,22,.28),rgba(241,233,216,.30));
  --body:'Gowun Batang',serif; --ui:'Gowun Dodum',sans-serif;
}
[data-testid="stMain"]{background-image:__RULES__;background-attachment:local;background-position:0 12px}
[data-testid="stHeader"]{background:transparent}
[data-testid="stMainBlockContainer"]{max-width:46rem;padding-top:3.2rem;text-align:left}
html,body,[data-testid="stApp"],.stMarkdown,p,li{font-family:var(--body);line-height:2rem}
h1{font-family:var(--body);font-weight:700;font-size:2rem;letter-spacing:0;padding:0 0 .6rem}
h2,h3,[data-testid="stHeading"] h2,[data-testid="stHeading"] h3{font-family:var(--ui);font-weight:400;font-size:1.05rem;
  color:var(--pen);letter-spacing:.02em;padding:.4rem 0 .1rem}
button,label,[data-testid="stCaptionContainer"],[data-testid="stAlert"],[data-testid="stText"],
[data-testid="stWidgetLabel"],[data-testid="stRadio"] p,[data-testid="stToggle"] p,[data-testid="stExpander"] summary,
[data-testid="stToast"],[data-testid="stMarkdownContainer"] small{font-family:var(--ui)}
[data-testid="stCaptionContainer"]{font-size:.88rem;opacity:.85}
[data-testid="stText"],[data-testid="stText"] *{font-family:var(--ui)!important;white-space:pre-wrap;font-size:.95rem;line-height:1.75}
textarea,input[type=text]{font-family:var(--body)!important;font-size:1.1rem!important;line-height:1.9!important;
  background:var(--shade)!important;border:1px solid var(--line)!important;border-radius:2px!important;color:var(--ink)!important}
[data-baseweb="textarea"],[data-baseweb="input"],[data-baseweb="base-input"]{background:var(--shade)!important;border-radius:2px!important}
.stButton button,[data-testid="stBaseButton-secondary"]{font-family:var(--ui);background:transparent;color:var(--ink);
  border:1.5px solid var(--ink);border-radius:3px;box-shadow:none;font-size:.98rem;padding:.3rem 1rem}
.stButton button:hover,[data-testid="stBaseButton-secondary"]:hover{background:var(--shade);color:var(--pen);border-color:var(--pen)}
.stButton button:disabled{opacity:.6;border-style:dashed}
.st-key-start_today{width:100%}
.st-key-start_today button{width:100%;min-height:5rem;background:#ffd84d;color:#1f1b16;
  border:2px solid light-dark(#1f1b16,#f1e9d8);border-bottom:9px solid light-dark(#1f1b16,#f1e9d8);border-radius:14px;
  font-size:1.7rem;font-weight:700;font-family:var(--ui);transition:none}
.st-key-start_today button p{font-size:1.7rem;font-weight:700;line-height:1.3}
.st-key-start_today button:hover{background:#ffd84d;color:#1f1b16;border-color:light-dark(#1f1b16,#f1e9d8);
  border-bottom-width:7px;transform:translateY(2px)}
.st-key-start_today button:active{border-bottom-width:3px;transform:translateY(6px)}
[data-testid="stAlert"],[data-testid="stAlertContainer"],[data-testid="stAlert"] > div{background:transparent!important;border:0!important;box-shadow:none!important;padding:.2rem 0!important;color:var(--pen)}
[data-testid="stAlert"] svg,[data-testid="stAlertDynamicIcon"]{display:none!important}
[data-testid="stAlert"] p,[data-testid="stAlertContainer"]{color:var(--pen);font-family:var(--ui)}
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"] [data-testid="stCaptionContainer"]){border-radius:0}
[data-testid="stExpander"] details{border:0;border-top:1px solid var(--line);border-radius:0;background:transparent}
[data-testid="stRadio"] [role=radiogroup]{gap:1.1rem}
hr{border:0;border-top:1px solid var(--line)}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
""".replace("__RULES__", _RULES)


def apply_theme():
    """Add the notebook CSS to the page. It is plain text of ours, never the user's."""
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)
