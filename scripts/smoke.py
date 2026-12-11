"""Live check with a made-up text. Run it yourself: it uses your real keys (never printed).

    python scripts/smoke.py --list-models   # free models that support tools (no key needed)
    python scripts/smoke.py                 # one dictionary search and one coaching session
"""
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from coach.agent.log import DecisionLog  # noqa: E402
from coach.agent.loop import question_stage, suggestion_stage  # noqa: E402
from coach.config import load_settings  # noqa: E402
from coach.metrics.overused import find_overused  # noqa: E402
from coach.services import build_services  # noqa: E402
from coach.tools.search_dictionary import search_dictionary  # noqa: E402

SAMPLE = "어제 동아리에서 발표를 했는데 진짜 너무 떨렸다. 근데 끝나고 나니까 진짜 뿌듯한 것 같다."


def list_models():
    data = requests.get("https://openrouter.ai/api/v1/models", timeout=30).json()["data"]
    for model in data:
        if model["id"].endswith(":free") and "tools" in model.get("supported_parameters", []):
            print(model["id"])


def main():
    settings = load_settings()
    services = build_services(settings)
    if not services.model:
        sys.exit(services.notice)
    print("Model:", settings.agent_model)

    found = search_dictionary(services.dictionary, "발", "idiom")
    print("Dictionary:", found["error"] or [r["headword"] for r in found["results"]])

    log = DecisionLog()  # not written to your records
    findings = find_overused(SAMPLE)
    print("Found:", [i["expression"] for i in findings["items"]])
    question = question_stage(services.model, SAMPLE, findings, log)
    print("Question:", question["question"] or question["error"])
    if question["question"]:
        suggested = suggestion_stage(services.model, services.dictionary, SAMPLE, findings,
                                     "준비한 만큼 말해서 좋았어요.", log)
        print("Suggestions:", suggested["error"]
              or [(s["headword"], s["level"]) for s in suggested["suggestions"]])
    for entry in log.entries:
        print(f"  {entry['step']} · {entry['decision']}: {entry['reason']}", entry.get("query", ""))
    print("Model calls used:", services.model.session_calls)


if __name__ == "__main__":
    list_models() if "--list-models" in sys.argv else main()
