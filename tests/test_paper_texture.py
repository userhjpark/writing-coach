"""12/20: the page background is a real crumpled-paper texture, in the same blues (day and night).

The tile is made by code (scripts/make_paper.py, no stock image): flat facets with their own tilt and soft creases
between them, light and shadow from one lamp, a faint fibre grain, all periodic so the tile repeats without a seam.
It is a grey image laid over the existing blue gradient with `soft-light` (mid grey changes nothing), so the blues
stay the blues. It must stay subtle: every text colour keeps its contrast on the darkest and the lightest spot."""
import importlib.util
import re
from pathlib import Path

import numpy as np
from PIL import Image
from test_design_feedback import rule
from test_y2k_direction import contrast, rgb

from coach import theme

ROOT = Path(__file__).resolve().parent.parent
PNG = ROOT / "static" / "paper.png"
P = theme.PALETTE
COMPACT = theme.CSS.replace(" ", "")


def tile():
    return np.asarray(Image.open(PNG)).astype(float)


def test_the_tile_is_a_small_square_grey_png():
    image = Image.open(PNG)
    assert image.mode == "L" and image.width == image.height and 256 <= image.width <= 768
    assert PNG.stat().st_size < 300_000


def test_the_tile_repeats_without_a_seam():
    t = tile()
    inner = np.abs(np.diff(t, axis=1)).mean(), np.abs(np.diff(t, axis=0)).mean()
    seam = np.abs(t[:, 0] - t[:, -1]).mean(), np.abs(t[0, :] - t[-1, :]).mean()
    assert seam[0] <= inner[0] * 1.3 and seam[1] <= inner[1] * 1.3  # the wrap-around step is like any other step


def test_the_tile_is_subtle_with_strong_shadows_faint_highlights_and_not_flat():
    t = tile()
    assert 114 <= t.mean() <= 128  # just under mid grey (which changes nothing under soft-light)
    assert 10 <= t.std() <= 20 and t.min() >= 45
    assert t.max() <= 150 and t.max() - 128 < 0.5 * (128 - t.min())  # a bright spot would cost the cream text its contrast
    assert np.percentile(t, 95) - np.percentile(t, 5) >= 14  # creases and shadows are really there


def test_the_tile_has_creases_not_just_noise():
    t = tile()
    # smooth facets: most neighbouring pixels are nearly equal, with a minority of sharper steps at the creases
    step = np.abs(np.diff(t, axis=1)).ravel()
    assert np.median(step) <= 2 and np.percentile(step, 99) >= 6


def test_the_generator_is_in_the_repo_and_reproduces_the_tile():
    spec = importlib.util.spec_from_file_location("make_paper", ROOT / "scripts" / "make_paper.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    again = module.build().astype(float)
    assert again.shape == tile().shape and np.abs(again - tile()).max() <= 1


def test_the_page_lays_the_tile_over_the_same_blue_gradient():
    stage = rule('[data-testid="stApp"]').replace(" ", "")
    assert "url(app/static/paper.png)" in stage.replace('"', "") and "background-blend-mode:soft-light" in stage
    assert stage.index("paper.png") < stage.index("radial-gradient") < stage.index("linear-gradient")  # the tile is on top
    assert "background-color:var(--bg)" in stage and "background-attachment:fixed" in stage
    assert f"--bg:light-dark({P['sky']},{P['dusk']})" in COMPACT  # the blues are unchanged
    assert f"--bg-top:light-dark({P['sky_top']},{P['dusk_top']})" in COMPACT
    assert f"--bg-bottom:light-dark({P['sky_bottom']},{P['dusk_bottom']})" in COMPACT
    assert "feTurbulence" not in theme.CSS  # the old flat felt is replaced


def test_the_sidebar_gets_the_same_paper_on_its_own_blue():
    side = rule('[data-testid="stSidebar"]').replace(" ", "")
    assert "background-color:var(--shade)!important" in side and "paper.png" in side
    assert "background-blend-mode:soft-light" in side
    # the panel inside it is see-through: two layers of the same tile would make the texture twice as strong
    assert "background:transparent!important" in rule('[data-testid="stSidebarContent"]').replace(" ", "")
    assert f"--shade:light-dark({P['sky_shade']},{P['dusk_shade']})" in COMPACT  # the sidebar blues are unchanged


def soft_light(base, top):
    """The W3C soft-light blend of one channel (0..1)."""
    d = ((16 * base - 12) * base + 4) * base if base <= .25 else base ** .5
    return base - (1 - 2 * top) * base * (1 - base) if top <= .5 else base + (2 * top - 1) * (d - base)


def hexed(channels):
    return "#" + "".join(f"{round(c * 255):02x}" for c in channels)


def worst_backgrounds(color, glow=None):
    """The darkest and the lightest colour the tile can make over `color` (with the glow behind the window on top of it)."""
    base = [c / 255 for c in rgb(color)]
    if glow:
        (r, g, b), alpha = glow
        base = [c * (1 - alpha) + g_ / 255 * alpha for c, g_ in zip(base, (r, g, b))]
    t = tile()
    return [hexed([soft_light(c, v / 255) for c in base]) for v in (t.min(), t.max())]


def test_every_text_colour_keeps_its_contrast_on_the_darkest_and_lightest_paper():
    for name in ("dusk_top", "dusk", "dusk_bottom"):
        glow = ((150, 180, 240), .06) if name == "dusk_top" else None  # the glow sits behind the window, near the top
        for bg in worst_backgrounds(P[name], glow):  # the single worst pixel; a typical one is better
            assert contrast(P["cream"], bg) >= 5.0 and contrast(P["coral"], bg) >= 4.0, (name, bg)
    for bg in worst_backgrounds(P["dusk_shade"]):  # the sidebar
        assert contrast(P["cream"], bg) >= 5.0 and contrast(P["coral"], bg) >= 4.0, ("dusk_shade", bg)
    for bg in worst_backgrounds(P["sky_shade"]):
        assert contrast(P["navy_ink"], bg) >= 8 and contrast(P["red_deep"], bg) >= 6, ("sky_shade", bg)
    for name in ("sky_top", "sky", "sky_bottom"):
        glow = ((255, 255, 255), .55) if name == "sky_top" else None
        for bg in worst_backgrounds(P[name], glow):
            assert contrast(P["navy_ink"], bg) >= 8 and contrast(P["red_deep"], bg) >= 6, (name, bg)  # AAA is 7


def test_the_tile_changes_the_blue_only_a_little():
    t = tile().ravel()[::97]
    for name in ("sky", "dusk"):
        flat = np.array(rgb(P[name]))
        # the average colour over the whole tile is still the same blue (within about three levels out of 255)
        average = np.array([np.mean([soft_light(c / 255, v / 255) for v in t]) * 255 for c in flat])
        assert np.abs(average - flat).max() <= 4, (name, average, flat)
        for bg in worst_backgrounds(P[name]):  # and even the darkest crease is the same blue, only deeper
            assert np.abs(np.array(rgb(bg)) - flat).max() <= 40, (name, bg)
