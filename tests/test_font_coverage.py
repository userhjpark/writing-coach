"""12/20: a user saw "빼" drawn as a broken box in the "빼기" / "빼 보기" buttons and guessed the bundled font lacks the glyph.

Checked: the bundled Gowun fonts hold all 11,172 Hangul syllables, 빼 (U+BE7C) included, with real outlines. This test keeps
it that way and scans every character in the app's UI strings against the fonts. The few characters the fonts do not
have (the invisible markers for left-out words, ✓, ✏) must be covered by a named system fallback in the font stacks, so a
browser never falls back to an arbitrary font. (Needs fontTools; skipped where it is not installed.)"""
import ast
import glob
from pathlib import Path

import pytest

pytest.importorskip("fontTools")
pytest.importorskip("brotli")
from fontTools.ttLib import TTFont  # noqa: E402

from coach import theme  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "static" / "fonts"
HANGUL = range(0xAC00, 0xD7A4)
# not drawn at all (zero-width markers) or symbols that come from a system font
NOT_IN_FONT = {0x200B, 0x200C, 0x200D, 0x2060, 0xFE0F, 0x2713, 0x270F}


def cmap(name):
    return TTFont(FONTS / name).getBestCmap()


@pytest.mark.parametrize("name", ["GowunDodum-Regular.woff2", "GowunBatang-Regular.woff2", "GowunBatang-Bold.woff2"])
def test_every_hangul_syllable_is_in_the_font_with_a_real_outline(name):
    font = TTFont(FONTS / name)
    table = font.getBestCmap()
    assert all(c in table for c in HANGUL) and 0xBE7C in table  # 빼
    glyf = font["glyf"]
    assert all(glyf[table[c]].numberOfContours != 0 for c in HANGUL)  # no empty placeholder
    assert glyf[table[0xBE7C]].numberOfContours > 0


def ui_characters():
    files = [ROOT / "app.py", *sorted((ROOT / "pages").glob("*.py")), *(Path(p) for p in glob.glob(str(ROOT / "coach/**/*.py"), recursive=True))]
    seen = {}
    for file in files:
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for ch in node.value:
                    seen.setdefault(ch, file.name)
    return seen


def test_every_character_in_the_ui_strings_is_in_the_ui_font_or_named_as_a_system_fallback_case():
    table = cmap("GowunDodum-Regular.woff2")
    missing = {c: f for c, f in ui_characters().items() if ord(c) > 32 and ord(c) not in table and ord(c) not in NOT_IN_FONT}
    assert missing == {}, {f"U+{ord(c):04X}": f for c, f in missing.items()}


def test_the_title_font_covers_its_latin_title():
    assert all(ord(c) in cmap("ArchivoBlack-Regular.woff2") for c in "WRITING COACH")


def stack(variable):
    css = theme.CSS
    start = css.index(variable + ":") + len(variable) + 1
    return css[start:css.index(";", start)]


def test_the_font_stacks_name_korean_and_symbol_system_fonts_before_the_generic_family():
    ui, writing = stack("--ui"), stack("--writing")
    for korean in ("Noto Sans KR", "Apple SD Gothic Neo", "Malgun Gothic"):
        assert korean in ui, korean
    assert "Segoe UI Symbol" in ui and ui.index("Gowun Dodum") < ui.index("Noto Sans KR") < ui.rindex("sans-serif")
    for korean in ("Noto Serif KR", "AppleMyungjo", "Batang"):
        assert korean in writing, korean
    assert writing.index("Gowun Batang") < writing.index("Noto Serif KR") < writing.rindex("serif")
