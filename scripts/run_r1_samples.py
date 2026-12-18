"""R1: collect expressions by running search + suggestion on the 20 sample texts.

    .venv/bin/python scripts/run_r1_samples.py                       # the plan only, no calls
    .venv/bin/python scripts/run_r1_samples.py --run --max-calls 27  # real run, at most 27 calls

Saved apart from my own entries in records/r1/entries/ (check_r1.py reads both). The question
stage is skipped on purpose: R1 only checks the suggested expressions against the dictionary.
A text is saved only after a stage without an error. Re-running continues where it stopped.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_r1  # noqa: E402
from coach.r1_samples import distinct_codes, plan, run_samples, sample_posts  # noqa: E402
from coach.tools.save_record import RecordStore  # noqa: E402

POSTS = ROOT / "data" / "examples" / "posts.json"


def main(argv=None, out=print):
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", default=str(ROOT / "records"))
    parser.add_argument("--cache", default=str(ROOT / "cache"))
    parser.add_argument("--needed", type=int, default=30)
    parser.add_argument("--budgets", type=int, nargs="+", default=[27, 20], help="calls per day, for the plan")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--max-calls", type=int)
    args = parser.parse_args(argv)
    if args.run and not args.max_calls:
        sys.exit("--run needs --max-calls N: a run never starts without a call budget.")

    samples = sample_posts(json.loads(POSTS.read_text(encoding="utf-8")))
    entries = check_r1.collect(Path(args.records))
    have = distinct_codes(entries)
    result = plan(samples, len(have), args.needed, args.budgets)
    out(f"R1 plan: {len(have)} distinct expressions saved, need {args.needed} (so {result['need']} more).")
    out(f"{len(result['rows'])} of {len(samples)} sample texts have phrases to improve "
        "(the others cost no call).")
    for day, budget in enumerate(result["days"], 1):
        out(f"  Day {day}: budget {budget['budget']} calls -> {budget['texts']} texts, about "
            f"{budget['calls_expected']:.0f} calls, expected {budget['expressions_expected']:.0f} expressions "
            f"(at least {budget['expressions_min']:.0f}).")
    out(f"Expected in all: about {result['calls_expected']:.0f} calls and "
        f"{result['expressions_expected']:.0f} expressions. Goal reached on expectation: "
        f"{'yes' if result['reaches_goal'] else 'NO'}; in the worst case: "
        f"{'yes' if result['reaches_goal_worst'] else 'NO'}. These are estimates, not measured.")
    if not args.run:
        out("Nothing was run. Add --run --max-calls N to use the model.")
        return

    from coach.config import load_settings
    from coach.agent.model import ModelClient
    from coach.dictionary.client import DictionaryClient
    from coach.memory import MemoryStore
    settings = load_settings()
    model = ModelClient(settings.openrouter_api_key, settings.agent_model,
                        usage_path=ROOT / "records" / "usage.json", session_limit=args.max_calls)
    dictionary = DictionaryClient(settings.opendict_key, cache_dir=Path(args.cache))
    taken = {s["headword"]: s["replaces"] for e in entries for s in e.get("suggestions") or []}
    run = run_samples(samples, model, dictionary, RecordStore(Path(args.records) / "r1", enabled=True),
                      taken, have, show=out, max_calls=args.max_calls, target=args.needed,
                      blocked=MemoryStore(ROOT / "records" / "memory.json", enabled=True).blocked_forms())
    out(f"Run: {run['texts']} texts, {run['calls']} calls, {run['distinct']} distinct expressions in all.")


if __name__ == "__main__":
    main()
