"""Judge the R3 items yourself, one by one, in the terminal.

Run from the project root:   .venv/bin/python scripts/r3_judge_me.py
For each item press 1 (괜찮음: fits the situation) or 2 (과함: too much for the situation).
Answers are saved after every item to data/eval/r3_mine.json, so you can stop with Ctrl+C and
continue later. A finished file is never changed. Commit the file before running judge_r3.py.
"""
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ITEMS = ROOT / "data" / "eval" / "r3_items.json"
MINE = ROOT / "data" / "eval" / "r3_mine.json"
CHOICES = {"1": "괜찮음", "2": "과함"}


def items_hash(items: list) -> str:
    return hashlib.sha256(json.dumps(items, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def judge(doc: dict, out: Path, ask=input, show=print):
    items = doc["items"]
    digest = items_hash(items)
    saved = {"items_sha256": digest, "answers": {}}
    if out.exists():
        saved = json.loads(out.read_text(encoding="utf-8"))
        if saved.get("items_sha256") != digest:
            sys.exit(f"{out.name} was made for different items. Not changing it.")
        if len(saved["answers"]) == len(items):
            sys.exit(f"{out.name} is already finished. Answers are not changed afterwards.")
    answers = saved["answers"]
    if answers:
        show(f"Continuing: {len(answers)} of {len(items)} are already answered.")

    for number, item in enumerate(items, 1):
        if item["id"] in answers:
            continue
        show(f"\n[{number}/{len(items)}]  상황: {item['level']} ({item['situation']})")
        show(f"  문장: {item['sentence']}")
        show(f"  표현: {item['expression']}")
        show(f"  뜻:   {item['meaning']}")
        show(f"  예문: {item['example']}")
        while True:
            choice = ask("이 표현은 이 상황에서  1 = 괜찮음  2 = 과함 : ").strip()
            if choice in CHOICES:
                break
            show("1 또는 2를 눌러 주세요.")
        answers[item["id"]] = CHOICES[choice]
        saved["answers"] = answers
        saved["saved_at"] = datetime.now().isoformat(timespec="seconds")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(saved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    show(f"\nDone. Saved to {out}. Commit it before running judge_r3.py.")


def main():
    judge(json.loads(ITEMS.read_text(encoding="utf-8")), MINE)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nStopped. Your answers so far are saved; run the script again to continue.")
