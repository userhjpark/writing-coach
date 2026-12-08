"""The Streamlit app starts, and a submitted draft is not written to disk."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app.py")
DRAFT = "오늘 진짜 너무 피곤했다. 진짜 아무것도 하기 싫었다."


def snapshot(root: Path) -> dict:
    skip = {".git", ".venv", ".pytest_cache", "my_writing", "__pycache__"}
    files = {}
    for path in root.rglob("*"):
        if path.is_file() and not skip.intersection(path.relative_to(root).parts):
            files[path] = path.stat().st_mtime_ns
    return files


def test_app_starts_without_errors():
    at = AppTest.from_file(APP).run(timeout=30)
    assert not at.exception
    assert at.title


def test_submitted_draft_is_kept_only_in_the_session():
    before = snapshot(ROOT)
    at = AppTest.from_file(APP).run(timeout=30)
    at.text_area[0].input(DRAFT)
    at.button[0].click().run(timeout=30)
    assert not at.exception
    assert at.session_state["draft"] == DRAFT
    assert snapshot(ROOT) == before


def test_submitted_draft_shows_eojeol_count_from_kiwipiepy():
    at = AppTest.from_file(APP).run(timeout=60)
    at.text_area[0].input(DRAFT)
    at.button[0].click().run(timeout=60)
    assert not at.exception
    assert any("어절 수: 8" in m.value for m in at.markdown)
