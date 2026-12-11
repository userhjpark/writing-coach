"""Find slang/habit expressions and repeated words (R2 rules in REQUIREMENTS.md)."""
import json
import re
from functools import lru_cache
from pathlib import Path

from coach.metrics.morph import base_tag, tokenize
from coach.text_stats import count_eojeol

DATA = Path(__file__).resolve().parent.parent.parent / "data"

# Entries that must line up with morpheme boundaries, so that e.g. 헐 does not match 헐렁.
WHOLE_MORPHEME = {"진짜", "너무", "약간", "뭔가", "그냥", "살짝", "근데", "대박", "헐", "되게", "완전", "찐"}
COUNTED_TAGS = {"NNG", "NNP", "XR", "VV", "VA", "MAG", "MAJ"}
# 웃기다 and the like are tagged as verbs but describe a state, so 개- can precede them.
DESCRIPTIVE_VERBS = {"웃기", "놀라", "빡치", "열받", "짜증나", "쩔"}


@lru_cache(maxsize=1)
def _slang_entries() -> list:
    return json.loads((DATA / "slang.json").read_text(encoding="utf-8"))["entries"]


@lru_cache(maxsize=1)
def _stopwords() -> set:
    return set(json.loads((DATA / "stopwords.json").read_text(encoding="utf-8"))["base_forms"])


def listed_expressions() -> set:
    """Every slang/habit expression and its forms."""
    return {w for entry in _slang_entries() for w in (entry["expression"], *entry["forms"])}


def slang_expressions() -> set:
    """Slang proper (레전드, 대박), as opposed to habits (진짜, 너무)."""
    return {e["expression"] for e in _slang_entries() if e["type"] == "slang"}


def _surface(text, form):
    return [m.span() for m in re.finditer(re.escape(form), text)]


def _whole_morpheme(text, tokens, form):
    starts = {t.start for t in tokens}
    ends = {t.start + t.len for t in tokens}
    spans = []
    for start, end in _surface(text, form):
        # 진짜로 is a single morpheme but is still the habit word 진짜.
        if start not in starts or (end not in ends and not (form == "진짜" and text[end : end + 1] == "로")):
            continue
        inside = [t for t in tokens if t.start >= start and t.start + t.len <= end]
        if form == "되게" and not any(t.form == "되게" and t.tag == "MAG" for t in inside):
            continue
        if form == "찐" and any(base_tag(t.tag) in {"VV", "VA"} for t in inside):
            continue
        if form == "완전" and (
            text[end : end + 1] == "히"
            or any(t.start == end and t.tag in {"XSA", "XSV"} for t in tokens)
        ):
            continue
        spans.append((start, end))
    return spans


def _geot_gatda(tokens):
    """것/거 (dependent noun), optionally 만, then the adjective 같."""
    spans = []
    for i, t in enumerate(tokens):
        if t.form not in {"것", "거"} or t.tag != "NNB":
            continue
        j = i + 1
        if j < len(tokens) and tokens[j].form == "만":
            j += 1
        if j < len(tokens) and tokens[j].form == "같" and base_tag(tokens[j].tag) == "VA":
            spans.append((t.start, tokens[j].start + tokens[j].len))
    return spans


def _is_reach_or_affect(tokens, start):
    """영향을 미쳤다, 기대에 미치지: the word before shows it is the verb 'to reach or affect'."""
    before = [t for t in tokens if t.start + t.len <= start]
    if before and before[-1].tag == "JKB" and before[-1].form.startswith("에"):
        return True
    recent = before[-5:]
    return any(
        noun.form in {"영향", "해", "피해", "손해", "파장"} and particle.tag == "JKO"
        for noun, particle in zip(recent, recent[1:])
    )


def _michida(text, tokens):
    return [
        m.span() for m in re.finditer("미쳤|미친", text) if not _is_reach_or_affect(tokens, m.start())
    ]


def _intensifier_gae(text, tokens):
    spans = []
    for i, t in enumerate(tokens):
        if t.form != "개" or t.len != 1 or text[t.start : t.start + 1] != "개":
            continue
        if i and tokens[i - 1].tag in {"SN", "NR", "MM"}:  # a counter: 세 개, 3개
            continue
        rest = text[t.start + 1 :]
        if not rest or rest[0].isspace():
            continue
        word = rest.split()[0]
        after = tokenize(word)
        if not after:
            continue
        first, tag = after[0], base_tag(after[0].tag)
        adjective = tag == "VA" or (len(after) > 1 and after[1].tag.startswith("XSA"))
        if adjective or (tag == "VV" and first.form in DESCRIPTIVE_VERBS):
            spans.append((t.start, t.start + 1 + first.start + first.len))
    return spans


def find_slang(text: str, tokens: list) -> list:
    """Return (expression, start, end), longest first, never overlapping."""
    candidates = []
    for entry in _slang_entries():
        name = entry["expression"]
        if entry.get("rule") == "intensifier_gae":
            spans = _intensifier_gae(text, tokens)
        elif name == "것 같다":
            spans = _geot_gatda(tokens)
        elif name == "미쳤다":
            spans = _michida(text, tokens)
        elif name == "폼 미쳤다":
            spans = [m.span() for m in re.finditer(r"폼\s*(?:이\s*)?(?:미쳤|미친)", text)]
        else:
            spans = []
            for form in entry["forms"]:
                whole = name in WHOLE_MORPHEME
                spans += _whole_morpheme(text, tokens, form) if whole else _surface(text, form)
        candidates += [(name, s, e) for s, e in spans]

    chosen = []
    for name, s, e in sorted(candidates, key=lambda c: (c[1] - c[2], c[1])):
        if all(e <= cs or s >= ce for _, cs, ce in chosen):
            chosen.append((name, s, e))
    return sorted(chosen, key=lambda c: c[1])


def _content_words(tokens: list, taken: list) -> list:
    """(base form, start, end) of words that count toward repetition."""
    words = []
    for t in tokens:
        tag = base_tag(t.tag)
        start, end = t.start, t.start + t.len
        if tag not in COUNTED_TAGS or any(start < e and end > s for _, s, e in taken):
            continue
        base = t.form + "다" if tag in {"VV", "VA"} else t.form
        if base not in _stopwords():
            words.append((base, start, end))
    return words


def find_overused(text: str, period_texts=()) -> dict:
    """Slang in `text`, plus words in `text` used 3+ times across `text` and `period_texts`."""
    tokens = tokenize(text)
    slang = find_slang(text, tokens)
    items = {}
    for name, s, e in slang:
        item = items.setdefault(
            name,
            {"expression": name, "base_form": name, "type": "slang", "count": 0, "positions": []},
        )
        item["count"] += 1
        item["positions"].append([s, e])

    here = _content_words(tokens, slang)
    totals = {}
    for base, _, _ in here:
        totals[base] = totals.get(base, 0) + 1
    for other in period_texts:
        other_tokens = tokenize(other)
        other_slang = find_slang(other, other_tokens)
        for name, _, _ in other_slang:
            if name in items:
                items[name]["count"] += 1
        for base, _, _ in _content_words(other_tokens, other_slang):
            if base in totals:
                totals[base] += 1

    for base, s, e in here:
        if totals[base] < 3:
            continue
        item = items.setdefault(
            f"repetition:{base}",
            {"expression": base, "base_form": base, "type": "repetition",
             "count": totals[base], "positions": []},
        )
        item["positions"].append([s, e])

    found = sorted(items.values(), key=lambda i: i["positions"][0])
    n_slang = sum(i["type"] == "slang" for i in found)
    return {
        "items": found,
        "eojeol_count": count_eojeol(text),
        "reason": (
            f"{n_slang} expressions matched the slang/habit list; "
            f"{len(found) - n_slang} words appeared 3 or more times across "
            f"{1 + len(period_texts)} text(s)."
        ),
    }
