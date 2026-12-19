"""Pick a writing prompt with code: an untried category first, else the weakest one."""
import json
import random
from pathlib import Path

from coach.korean import topic
from coach.metrics.morph import base_tag, tokenize

PROMPTS = Path(__file__).resolve().parent.parent.parent / "data" / "prompts.json"
NAMES = {"emotion": "감정", "experience": "경험", "opinion": "의견", "description": "묘사"}


def _vocabulary(texts: list) -> list:
    return [t.form for text in texts for t in tokenize(text)
            if base_tag(t.tag) in {"NNG", "NNP", "XR", "VV", "VA", "MAG"}]


def _none(error: str, reason: str) -> dict:
    return {"id": None, "category": None, "text": None, "reason": reason, "error": error}


def pick_prompt(records: list, category: str | None = None, path: Path = PROMPTS) -> dict:
    """Never raises. Without a usable file, 'error' tells the user to type their own prompt."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        prompts = [p for p in data if {"id", "category", "text"} <= set(p)]
    except (OSError, ValueError, TypeError):
        prompts = []
    if not prompts:
        return _none("글감 파일을 읽을 수 없어요. 글감을 직접 입력해 주세요.",
                     "The prompt file is missing, unreadable, or empty.")

    categories = sorted({p["category"] for p in prompts})
    if category in categories:
        why = f"{topic(NAMES.get(category, category))} 직접 고른 종류예요."
    else:
        written = {c: [r["draft"] for r in records if r.get("category") == c] for c in categories}
        untried = [c for c in categories if not written[c]]
        if untried:
            category, why = untried[0], f"{NAMES.get(untried[0], untried[0])}에 대한 글은 아직 없어요."
        else:
            vocabulary = {c: _vocabulary(written[c]) for c in categories}
            size = min(len(v) for v in vocabulary.values()) or 1  # compare equal lengths
            category = min(categories, key=lambda c: len(set(vocabulary[c][:size])) / size)
            why = f"{topic(NAMES.get(category, category))} 지금까지 쓴 종류 중 서로 다른 단어의 비율이 가장 낮아요."

    used = {r.get("prompt_id") for r in records}
    pool = [p for p in prompts if p["category"] == category]
    chosen = random.choice([p for p in pool if p["id"] not in used] or pool)
    return {**{k: chosen[k] for k in ("id", "category", "text")},
            "reason": why, "error": None}
