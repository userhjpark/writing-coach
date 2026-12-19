"""The note above the question: one short, friendly 해요체 sentence said to the writer.

The model is asked for it (prompts.QUESTION and the ask_question tool). If it ignores the rule, `friendly_note`
keeps its first sentence when that one is fine, or rewrites the note around the part of my writing it asks about.
The model's own full reason stays in the decision log; this note is only what the page shows."""
import re

MAX_NOTE = 50
NO_PART = "글을 읽고 궁금한 점이 있어서 먼저 물어볼게요."
WITH_PART = "‘{}’ 부분이 궁금해서 먼저 물어볼게요."
INSIDE = re.compile(r"[.!?:;\n]")  # a second sentence, or a label like "먼저 질문하기로 했어요:"


def is_friendly_note(text: str) -> bool:
    """One 해요체 sentence of at most 50 characters. Analysis voice (…했다.) and log-like text fail."""
    text = (text or "").strip()
    body = text.rstrip(".!?")
    return bool(body) and len(text) <= MAX_NOTE and not INSIDE.search(body) and body.endswith(("요", "죠"))


def _with_mark(text: str) -> str:
    return text if text[-1:] in ".!?" else text + "."


def friendly_note(reason, about: str = "", draft: str = "") -> str:
    """The model's reason if it is already a good note, else its first sentence if that is, else a rewrite."""
    reason = str(reason or "").strip()
    if is_friendly_note(reason):
        return _with_mark(reason)
    first = re.split(r"(?<=[.!?])\s+", reason)[0] if reason else ""
    if is_friendly_note(first):
        return _with_mark(first)
    part = " ".join(INSIDE.sub(" ", str(about or "")).split())
    if not part:
        return NO_PART
    room = MAX_NOTE - len(WITH_PART.format(""))
    if len(part) > room:
        part = part[: room - 1].rstrip() + "…"
    return WITH_PART.format(part)
