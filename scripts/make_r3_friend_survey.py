"""R3′: write the text survey for friends: the same 30 items and the same level guide as the AI judge.

    .venv/bin/python scripts/make_r3_friend_survey.py

Writes data/eval/r3_friend_survey.md (safe to commit: dictionary text only, no answers of mine or the
judge's). The items are numbered 1..30 in the order of data/eval/r3_items.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "eval" / "r3_friend_survey.md"

INTRO = """# 표현 수준 판정 설문 (30문항, 약 15분)

한국어 글쓰기 표현이 **어떤 글의 수준**에 어울리는지 골라 주세요. 정답은 없고, 본인의 감각대로 답하면 됩니다.
다른 사람이나 AI의 답은 보지 않은 채로 혼자 답해 주세요. 이름은 적지 않아도 됩니다.

각 문항에는 "글의 수준(일상 / 어른스럽게 / 멋드러지게)"과 그 글의 상황, 문장, 표현, 사전 뜻과 예문이 있습니다.
그 표현이 그 글의 수준에 **어울리면 `괜찮음`, 지나치게 꾸미거나 무겁거나 속되면 `과함`**이라고 답해 주세요.

## 답하는 방법
아래처럼 번호와 답만 한 줄씩 적어 보내 주세요. (괜찮음 = 괜, 과함 = 과로 줄여도 됩니다.)

```
1 괜찮음
2 과함
3 괜찮음
...
30 과함
```

"""


def build_survey(items: list, levels_text: str) -> str:
    parts = [INTRO, "## 문항\n"]
    for number, item in enumerate(items, 1):
        parts.append(
            f"{number}. 글의 수준: {item['level']} ({item['situation']})\n"
            f"   - 문장: {item['sentence']}\n"
            f"   - 표현: {item['expression']}\n"
            f"   - 사전 뜻: {item['meaning']}\n"
            f"   - 사전 예문: {item['example']}\n")
    parts.append("\n## 표현 수준 기준\n")
    parts.append("[표현 수준 기준]\n" + levels_text.strip() + "\n")
    return "\n".join(parts)


def main():
    items = json.loads((ROOT / "data" / "eval" / "r3_items.json").read_text(encoding="utf-8"))["items"]
    levels = (ROOT / "data" / "levels.md").read_text(encoding="utf-8")
    OUT.write_text(build_survey(items, levels), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)} ({len(items)} items).")


if __name__ == "__main__":
    main()
