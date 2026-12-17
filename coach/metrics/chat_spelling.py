"""Chat-style spelling, checked apart from the detector (added after R2 was scored).

미쳣다 (ㅅ for ㅆ) is not found by find_overused, and R2 was scored without handling it. This
module does not change find_overused, data/slang.json, or the R2 scorer, and they do not import
it. It only finds candidates; the coach asks the user, and the text is never changed.

Only the swap ㅅ -> ㅆ in a syllable's final consonant is implemented (햇다, 잇엇다, 미쳣다).
`SWAPS` is where other common chat spellings would go.
"""
import re

from coach.metrics.morph import tokenize
from coach.metrics.overused import find_slang

HANGUL_WORD = re.compile(r"[가-힣]+")
FINAL_SA, FINAL_SSA = 19, 20  # jongseong index of ㅅ and ㅆ
SWAPS = {FINAL_SA: FINAL_SSA}


def _swap(word: str) -> str:
    out = []
    for char in word:
        code = ord(char) - 0xAC00
        final = code % 28
        out.append(chr(ord(char) + SWAPS[final] - final) if final in SWAPS else char)
    return "".join(out)


def _overlaps(found, start, end):
    return [f for f in found if f[1] < end and f[2] > start]


def find_spelling_candidates(text: str) -> list:
    """Words that are slang only after the swap, and that the detector did not already find."""
    already = find_slang(text, tokenize(text))
    candidates = []
    for match in HANGUL_WORD.finditer(text):
        start, end = match.span()
        fixed = _swap(match.group())
        if fixed == match.group():
            continue
        corrected = text[:start] + fixed + text[end:]  # same length, so positions line up
        hits = _overlaps(find_slang(corrected, tokenize(corrected)), start, end)
        if not hits or _overlaps(already, start, end):
            continue
        candidates.append({"written": match.group(), "intended": fixed, "expression": hits[0][0],
                           "start": start, "end": end})
    return candidates


def question(candidate: dict) -> str:
    last = candidate["intended"][-1]
    has_final = "가" <= last <= "힣" and (ord(last) - 0xAC00) % 28 != 0
    return f"혹시 '{candidate['intended']}'{'을' if has_final else '를'} 쓰려던 거예요?"


def apply_answers(findings: dict, candidates: list, answers: dict) -> dict:
    """A copy of `findings` where every candidate answered "yes" counts as its slang."""
    items = [{**item, "positions": [list(p) for p in item["positions"]]} for item in findings["items"]]
    for candidate in candidates:
        if answers.get(str(candidate["start"])) != "yes":
            continue
        position = [candidate["start"], candidate["end"]]
        same = next((i for i in items if i["type"] == "slang" and i["expression"] == candidate["expression"]), None)
        if same:
            same["count"] += 1
            same["positions"] = sorted(same["positions"] + [position])
        else:
            items.append({"expression": candidate["expression"], "base_form": candidate["expression"],
                          "type": "slang", "count": 1, "positions": [position]})
    items.sort(key=lambda i: i["positions"][0])
    return {**findings, "items": items}
