"""Start-screen polish (12/19): a sticky-note tip box, tips that never stay faint, one hover/press feedback for every
real button, a quiet glow behind the window, and a gentle entrance that respects prefers-reduced-motion."""
import re

from coach import mascot, theme

CSS = theme.CSS
COMPACT = CSS.replace(" ", "")


def block(css, selector):
    flat = css.replace("\n", "").replace(" ", "")
    return re.search(re.escape(selector.replace(" ", "")) + r"\{([^}]*)\}", flat).group(1)


def test_the_tip_box_is_a_pale_yellow_sticky_note_with_dark_text_and_no_border():
    rule = block(mascot.MASCOT_CSS, ".nc-tips")
    assert "background:#fff4c2" in rule and "border:0" in rule and "border-radius:12px" in rule
    assert "color:#1f1b16" in rule and "box-shadow" not in rule and "solid" not in rule
    assert theme.PALETTE["note"] == "#fff4c2"


def test_the_tip_has_a_small_label_that_does_not_move_while_the_tips_change():
    assert '<span class="nc-tip-label">팁</span>' in mascot.greeting_html()
    label = block(mascot.MASCOT_CSS, ".nc-tip-label")
    assert "position:absolute" in label and "background:#ffd84d" in label  # the speech bubble's yellow
    assert "animation" not in label
    assert mascot.greeting_html().count("팁") == 1  # the label only: the tips do not repeat the word


def fade_seconds():
    frames = re.search(r"@keyframes nc-tip\{(.*?)\}\s*@keyframes", mascot.MASCOT_CSS.replace("\n", " "), re.S).group(1)
    stops = [(float(p), o) for ps, o in re.findall(r"([\d.%,]+)\{opacity:(\d)\}", frames) for p in ps.replace("%", "").split(",")]
    return sorted(stops)


def test_a_tip_fades_in_and_out_within_half_a_second_and_is_solid_the_rest_of_its_turn():
    stops = fade_seconds()
    period = 30.0
    zero_in, full_in = stops[0], stops[1]
    full_out, zero_out = stops[2], stops[3]
    assert (zero_in[1], full_in[1], full_out[1]) == ("0", "1", "1")
    fade_in, fade_out = (full_in[0] - zero_in[0]) / 100 * period, (zero_out[0] - full_out[0]) / 100 * period
    assert fade_in <= 0.5 and fade_out <= 0.5                         # both fades are quick
    assert (full_out[0] - full_in[0]) / 100 * period >= 4.0           # solid for at least 4 of its 5 seconds
    # a true crossfade: the old tip starts to fade exactly when the next one starts to fade in (each turn is 5 s = 16.67%),
    # with equal ramps, so at every moment one of them is at least 50% visible: there is no dip to a faint state
    assert abs(full_out[0] - 100 / 6) < 0.02 and abs(fade_in - fade_out) < 0.01


def test_a_turn_starts_as_the_previous_one_finishes_fading():
    assert "animation:nc-tip 30s infinite" in COMPACT.replace("\n", "") or "nc-tip30sinfinite" in mascot.MASCOT_CSS.replace(" ", "")
    delays = re.findall(r"\.nc-tip-item:nth-child\((\d)\)\{animation-delay:(\d+)s\}", mascot.MASCOT_CSS)
    assert [int(d) for _, d in delays] == [5, 10, 15, 20, 25]


BUTTONS = (".stButton button", ".stDownloadButton button", ".stFormSubmitButton button",
           '[data-testid="stBaseButton-secondary"]', '[data-testid="stBaseButton-primary"]')


def test_every_real_button_gets_the_same_hover_press_and_keyboard_feedback():
    for selector in BUTTONS:
        flat = selector.replace(" ", "")
        assert f"{flat}:hover:not(:disabled)" in COMPACT, selector
        assert f"{flat}:active:not(:disabled)" in COMPACT, selector
        assert f"{flat}:focus-visible" in COMPACT, selector
    hover = re.search(r":hover:not\(:disabled\)\{([^}]*)\}", COMPACT).group(1)
    press = re.search(r":active:not\(:disabled\)\{([^}]*)\}", COMPACT).group(1)
    assert "brightness(1.07)" in hover and "translateY(-1px)" in hover
    assert "brightness(.94)" in press and "translateY(1px)" in press
    assert "box-shadow:" not in re.sub(r"box-shadow:none", "", hover + press)
    assert "transition:transform.12sease,filter.12sease" in COMPACT


def test_the_start_button_and_the_coloured_buttons_use_it_too_and_keep_their_colours():
    flat = CSS.replace("\n", "").replace(" ", "")

    def rules_for(selector):  # every block whose selector list names it
        return [body for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", flat) if selector.replace(" ", "") in sel.split(",")]

    assert rules_for(".st-key-start_today button") and not any("transition:none" in b for b in rules_for(".st-key-start_today button"))
    for key in ("judge", "finish"):
        assert any("linear-gradient" in b for b in rules_for(f".st-key-{key} button"))  # their own colours are untouched


def test_the_window_buttons_in_the_title_bar_are_unchanged():
    after = block(CSS, ".st-key-window_start::after,.st-key-window_thoughts::after")
    assert "width:72px" in after and "height:22px" in after and "pointer-events:none" in after and "svg" in after


def test_a_quiet_glow_sits_behind_the_window_in_light_and_dark():
    stage = block(CSS, '[data-testid="stApp"]')
    assert "radial-gradient(ellipse70%55%at50%12%,var(--glow),transparent70%)" in stage
    assert re.search(r"--glow:light-dark\(rgba\(255,255,255,\.55\),rgba\(150,180,240,\.06\)\)", COMPACT)
    assert "linear-gradient(tobottom,var(--bg-top),var(--bg-bottom))" in stage  # the base is unchanged


def test_the_window_rises_on_load_and_the_pencil_waves_once():
    assert "animation:nc-rise.6sease-outboth" in block(CSS, ".st-key-window_start")
    assert "@keyframesnc-rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}" in COMPACT
    wave = block(mascot.MASCOT_CSS, ".nc-greet .nc-pencil")
    assert "nc-wave" in wave and " 1 " in re.search(r"animation:([^;]*)", mascot.MASCOT_CSS.split(".nc-greet .nc-pencil{")[1]).group(1) + " "
    assert "infinite" not in wave  # one wave, not a loop


def test_reduced_motion_turns_all_of_it_off():
    assert "prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}" in COMPACT
    assert ".st-key-window_start{opacity:1;transform:none}" in COMPACT
    assert ".nc-pencil,.nc-greet.nc-pencil{animation:none}" in mascot.MASCOT_CSS.replace(" ", "").replace("\n", "")
    assert ".nc-tip-item:first-child{opacity:1}" in mascot.MASCOT_CSS.replace(" ", "")
