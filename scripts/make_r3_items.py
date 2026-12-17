"""Build data/eval/r3_items.json: the 30 R3 items (situation level, sentence, expression).

Run from the project root:   .venv/bin/python scripts/make_r3_items.py
The expressions are real dictionary entries found in cache/ (meaning and example are copied from
the saved dictionary responses, never reworded). The sentences are short and made up for this
test. The items carry NO judgment: my own answers are collected by scripts/r3_judge_me.py.
"""
import html
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from coach.dictionary.headword import display_headword, variants  # noqa: E402
from coach.dictionary.parse import display_example, examples_for_display, parse_view  # noqa: E402

CACHE = ROOT / "cache"
OUT = ROOT / "data" / "eval" / "r3_items.json"
SEED = 20261217  # fixed, so the order is the same every time and mixes the levels

DAILY = ("일상", "친구와 카톡이나 일상 대화")
ADULT = ("어른스럽게", "과제, 발표, 교수님께 보내는 메일, 자기소개서")
LITERARY = ("멋드러지게", "에세이, 감상문, 일기")

# (situation, target_code, expression, sentence)
SPECS = [
    (DAILY, "107837", "기진맥진하다", "오늘 체육대회에서 뛰었더니 기진맥진해서 집에 오자마자 쓰러졌어."),
    (DAILY, "606621", "파김치가 되다", "알바 끝나고 파김치가 돼서 들어왔어."),
    (DAILY, "9537", "녹초", "시험 끝나고 나니까 완전 녹초야."),
    (DAILY, "35449", "꿀맛", "시험 끝나고 먹은 떡볶이가 진짜 꿀맛이었어."),
    (DAILY, "65782", "압권", "어제 회식에서 팀장님 노래가 압권이었어."),
    (DAILY, "607180", "가슴에 멍이 들다", "너한테 그런 말을 들으니까 가슴에 멍이 들었어."),
    (DAILY, "1709506", "시름하다", "어제 밤새 시험 걱정에 시름했어."),
    (DAILY, "329318", "흡족하다", "새로 산 이어폰 음질이 흡족해서 계속 끼고 있어."),
    (DAILY, "610020", "마음에 두다", "아까 한 말은 마음에 두지 마."),
    (DAILY, "482679", "뿌듯하다", "오늘 운동을 끝까지 하고 나니까 뿌듯하다."),
    (ADULT, "347148", "만족스럽다", "이번 실험은 결과가 가설과 일치해서 만족스럽다."),
    (ADULT, "329318", "흡족하다", "교수님께서 주신 피드백을 읽고 방향을 정할 수 있어 흡족합니다."),
    (ADULT, "482679", "뿌듯하다", "프로젝트를 끝까지 마친 뒤 팀원들과 함께 뿌듯했습니다."),
    (ADULT, "477164", "훌륭하다", "이 논문은 연구 설계가 훌륭하다고 평가할 수 있다."),
    (ADULT, "25400", "최상", "이번 테스트에서 최상의 결과를 얻었다."),
    (ADULT, "47997", "압권", "이번 발표의 압권은 마지막 사례 분석이었다."),
    (ADULT, "107837", "기진맥진하다", "밤샘 실험으로 기진맥진하여 과제 제출이 늦었습니다."),
    (ADULT, "606621", "파김치가 되다", "조별 과제 마감으로 파김치가 되어 답장이 늦었습니다."),
    (ADULT, "607180", "가슴에 멍이 들다", "그 실패는 제 가슴에 멍이 들게 했습니다."),
    (ADULT, "63264", "꿀맛", "이 사업 제안은 우리에게 꿀맛 같은 기회입니다."),
    (LITERARY, "607180", "가슴에 멍이 들다", "그날 이후 가슴에 멍이 든 채로 오래 길을 걸었다."),
    (LITERARY, "1709506", "시름하다", "밤새 시름하며 창가를 서성였다."),
    (LITERARY, "610020", "마음에 두다", "그 한마디를 오래 마음에 두고 지냈다."),
    (LITERARY, "47997", "압권", "마지막 재회 장면이 이 영화의 압권이다."),
    (LITERARY, "20476", "일품", "노을 아래에서 마시는 커피 한 잔이 일품이었다."),
    (LITERARY, "35449", "꿀맛", "긴 산행 끝에 마신 물 한 모금은 꿀맛이었다."),
    (LITERARY, "607218", "가슴이 찔리다", "그 말을 듣는 순간 가슴이 찔렸다."),
    (LITERARY, "610504", "발걸음도 끊다", "그 일 뒤로 그는 우리 집에 발걸음도 끊었다."),
    (LITERARY, "607218", "가슴이 찔리다",
     "가슴이 찔리고 가슴에 멍이 들고 시름하다 파김치가 된 하루였다."),
    (LITERARY, "610502", "발간 거짓말", "발간 거짓말을 늘어놓던 그의 얼굴이 아직도 떠오른다."),
]


def _headwords(code: str, cache: Path) -> list:
    """Every spelling the saved responses give for this entry (view response, search responses)."""
    raws = []
    view = json.loads((cache / f"view_{code}.json").read_text(encoding="utf-8"))
    word = ((view["channel"]["item"].get("wordInfo")) or {}).get("word")
    if word:
        raws.append(word)
    for path in cache.glob("search_*.json"):
        body = json.loads(path.read_text(encoding="utf-8"))
        items = body.get("channel", {}).get("item") or []
        for item in items if isinstance(items, list) else [items]:
            senses = item["sense"] if isinstance(item["sense"], list) else [item["sense"]]
            if any(str(s["target_code"]) == code for s in senses):
                raws.append(html.unescape(item["word"]))
    forms = []
    for raw in raws:
        forms += [display_headword(raw), *variants(raw)]
    return forms


def dictionary_entry(code: str, cache: Path = CACHE) -> dict:
    """Meaning and the first source-free example, as the coach would show them."""
    body = json.loads((cache / f"view_{code}.json").read_text(encoding="utf-8"))
    view = parse_view(body)
    if view is None or not view["examples"]:
        raise ValueError(f"{code}: no source-free example in the saved response")
    return {
        "definition": view["definition"],
        "example": display_example(examples_for_display(view["examples"])[0]),
    }


def build(cache: Path = CACHE) -> dict:
    items = []
    for (level, situation), code, expression, sentence in SPECS:
        if expression not in _headwords(code, cache):
            raise ValueError(f"{code}: '{expression}' is not a headword in the saved responses")
        entry = dictionary_entry(code, cache)
        items.append({
            "level": level, "situation": situation, "sentence": sentence, "expression": expression,
            "target_code": code, "meaning": entry["definition"], "example": entry["example"],
        })
    random.Random(SEED).shuffle(items)
    for number, item in enumerate(items, 1):
        item["id"] = f"i{number:02d}"
    items = [{"id": i.pop("id"), **i} for i in items]
    return {
        "_description": "R3 items: a made-up situation, a sentence, and a real dictionary expression. "
                        "No judgments here; mine are in r3_mine.json.",
        "items": items,
    }


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
