"""내 대답 넣어 보기: put my own answer into my rewrite, word for word.

The coach never writes or changes the answer. It goes right after the sentence the question was about (the part
of my writing the question named), or at the end when that part is not found. `standing` is exactly what was added,
so taking it out gives back my text, whatever else I edited around it."""
import re
from dataclasses import dataclass

END = re.compile(r"[.!?。…]+[\"'”’)\]]*|\n")  # the end of a sentence: a final mark (with a closing quote), or a line break


@dataclass(frozen=True)
class AnswerInsert:
    text: str      # the new text for the box
    standing: str  # exactly what was added (so it can be taken out again)
    answer: str    # my answer, as I wrote it (trimmed at both ends only)


def insert_answer(text: str, answer: str, about, draft: str = "") -> AnswerInsert:
    answer = str(answer or "").strip()
    about = str(about or "").strip()
    if not text.strip():
        return AnswerInsert(answer, answer, answer)
    spot = text.find(about) if about else -1
    if spot >= 0:
        ending = END.search(text, spot + len(about))
        if ending and ending.group() != "\n":
            at = ending.end()
            piece = " " + answer
            return AnswerInsert(text[:at] + piece + text[at:], piece, answer)
        if ending:  # the sentence ends at a line break (no final mark): add the answer on that line
            at = ending.start()
            piece = " " + answer
            return AnswerInsert(text[:at] + piece + text[at:], piece, answer)
    # unclear: at the end (after a final line break, on its own line)
    piece = answer if text.endswith(("\n", " ")) else " " + answer
    return AnswerInsert(text + piece, piece, answer)


def remove_answer(text: str, standing: str):
    """My text without the inserted answer, or None if I have changed it since (nothing is touched then)."""
    if not standing or standing not in text:
        return None
    return text.replace(standing, "", 1)
