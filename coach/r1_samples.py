"""R1 sample runs: search + suggestion only (no question stage) on the 20 sample texts.

The goal is 30 distinct dictionary expressions for R1 with as few model calls as possible.
Each text is one suggestion stage: one search round and one suggestion round (2 calls),
sometimes a third. Expression counts in `plan` are estimates from the code's rules, not
measured with the real model.
"""
import json

from coach.agent.log import DecisionLog
from coach.agent.loop import suggestion_stage
from coach.agent.levels import target_phrases
from coach.metrics.overused import find_overused

CALLS_MIN, CALLS_MAX = 2, 3  # search round + suggest round, and sometimes one more
# Per text: at best 1 (one phrase kept with one option), usually about 2 (what my real sessions gave,
# see the 12/18 worklog), at most 2 per phrase (어른스럽게 and 멋드러지게).
EXPECTED_PER_TEXT, MIN_PER_TEXT, MAX_PER_PHRASE = 2, 1, 2
STOP_AFTER_429 = 2  # texts in a row; every failed text already costs up to 3 calls


def sample_posts(doc: dict) -> list:
    """Every post with the other posts of its bundle as the repetition period (as in R2)."""
    samples = []
    for bundle in doc["bundles"]:
        texts = {p["post_id"]: p["text"] for p in bundle["posts"]}
        samples += [{"id": post_id, "text": text,
                     "others": [t for i, t in texts.items() if i != post_id]}
                    for post_id, text in texts.items()]
    return samples


def _phrases(sample: dict) -> int:
    return len(target_phrases(sample["text"], find_overused(sample["text"], sample["others"])))


def ordered(samples: list) -> list:
    """Texts with the most phrases first: the most expressions per call. None without a phrase."""
    rows = [(_phrases(s), s) for s in samples]
    return [s for n, s in sorted(rows, key=lambda r: (-r[0], r[1]["id"])) if n]


def plan(samples: list, have: int, needed: int = 30, budgets=(27, 20)) -> dict:
    """What the runs would cost and give, without any model call."""
    rows = []
    for sample in ordered(samples):
        n = _phrases(sample)
        low, expected, high = MIN_PER_TEXT, EXPECTED_PER_TEXT, MAX_PER_PHRASE * n
        rows.append({"id": sample["id"], "phrases": n, "calls_min": CALLS_MIN, "calls_max": CALLS_MAX,
                     "expressions_min": low, "expressions_expected": expected, "expressions_max": high})
    days, left = [], list(rows)
    for budget in budgets:  # a text is started only if its worst case (3 calls) still fits
        used, taken = 0, []
        while left and used + CALLS_MAX <= budget:
            taken.append(left.pop(0))
            used += CALLS_MAX
        days.append({"budget": budget, "texts": len(taken),
                     "calls_expected": len(taken) * (CALLS_MIN + CALLS_MAX) / 2,
                     "expressions_min": sum(r["expressions_min"] for r in taken),
                     "expressions_expected": sum(r["expressions_expected"] for r in taken)})
    expected = sum(d["expressions_expected"] for d in days)
    return {"need": needed - have, "rows": rows, "days": days,
            "calls_expected": sum(d["calls_expected"] for d in days),
            "expressions_expected": expected,
            "reaches_goal": expected >= needed - have,
            "reaches_goal_worst": sum(d["expressions_min"] for d in days) >= needed - have}


def distinct_codes(entries: list) -> set:
    """Target codes of the suggestions that have a source-free example (as check_r1 counts)."""
    return {str(s["target_code"]) for e in entries for s in e.get("suggestions") or []
            if s.get("examples")}


class _Counted:
    """Counts the model calls made through it, whatever model it wraps."""

    def __init__(self, model):
        self._model, self.calls = model, 0

    def new_click(self):
        getattr(self._model, "new_click", lambda: None)()

    def complete(self, messages, tools):
        self.calls += 1
        return self._model.complete(messages, tools)


def run_samples(samples: list, model, dictionary, store, taken: dict, have: set, show=print,
                max_calls: int = 0, target: int = 30, blocked: set | None = None) -> dict:
    """Run the suggestion stage text by text. `have` (target codes) is updated in place.

    A text is saved only after a stage without an error, so a failed text is tried again later.
    """
    counted = _Counted(model)
    done = {e.get("prompt_id") for e in store.entries()}
    limited = ran = 0
    for sample in ordered(samples):
        if len(have) >= target:
            show(f"Goal reached: {len(have)} distinct expressions.")
            break
        if f"r1:{sample['id']}" in done:
            continue
        if counted.calls + CALLS_MAX > max_calls:
            show(f"Stopped: the call budget ({max_calls}) could be passed by the next text.")
            break
        findings = find_overused(sample["text"], sample["others"])
        stage = suggestion_stage(counted, dictionary, sample["text"], findings, "", DecisionLog(), taken,
                                 blocked=blocked)  # my don't-want list; None means the default one
        if stage["error"]:
            show(f"{sample['id']}: {stage['error']}")
            limited = limited + 1 if "429" in stage["error"] else 0
            if limited >= STOP_AFTER_429 or "limit" in stage["error"]:
                show("Stopped: the model keeps failing (HTTP 429 or a call limit). Saved texts are kept.")
                break
            continue
        limited = 0
        record = store.save_draft(sample["text"], prompt_id=f"r1:{sample['id']}", category="r1_sample")
        store.update(record["id"], suggestions=stage["suggestions"])
        have |= distinct_codes([{"suggestions": stage["suggestions"]}])
        ran += 1
        show(f"{sample['id']}: {len(stage['suggestions'])} suggestions, {len(have)} distinct so far, "
             f"{counted.calls} calls used.")
    return {"calls": counted.calls, "distinct": len(have), "texts": ran}
