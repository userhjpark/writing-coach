# 프로젝트 요약

과목: 비즈니스에이전트설계 Project 2
최종 제출: 12/20 23:59 (실제 마감. 12/19에 끝내는 일정은 쓰지 않는다) (10~20분 영상 + 공개 GitHub 저장소, README 1,500단어 이하)
주제: 생각을 깊게 하는 글쓰기 표현 코치 에이전트 (Project 1과 별개인 새 프로젝트)
대상: 하고 싶은 말을 글과 말로 잘 표현하지 못해 답답한 20대 (검증은 나와 친구들)

## 동작
- 하고 싶은 말을 쓰면 생각을 깊게 하는 질문을 던진다.
- 유행어와 반복 표현을 찾아, 국립국어원 우리말샘 사전(관용구·속담 포함)의 표현과 예문을 상황에 맞는 수준(일상 / 어른스럽게 / 멋드러지게)으로 제안한다.
- 고쳐 쓴 문장이 자연스러운지 판정하고, 어색하면 다시 써 보게 한다.
- 쓸 말이 없는 날은 직접 만든 글감 50개(감정·경험·의견·묘사) 중 약한 종류를 골라 질문한다.
- 확장(여유 시): 말하기 연습, 카카오톡 알림, 영어 표현 모드

## 원칙
- 문장을 대신 써 주지 않는다. 질문과 표현 제안까지만 한다.
  - Changed 12/18 (user testing: hints alone were too vague): for an awkward sentence the coach may now (a) name the exact awkward part, (b) suggest 2-3 alternative frames for THAT PART only, each with when to use it (frames use … for my words), and (c) show one full example sentence, but only after I click "예시 문장 보기", labelled "코치 예시". The example is made in the same judge call and stays hidden until the click; whether I opened it is logged.
  - Still true: the coach never edits my text on its own and never inserts an example or frame into the rewrite box. I write the full sentence myself. Questions and feedback text still may not contain wording for me; the guard checks each field (part, alternatives, example) separately and drops a bad one alone.
- 뜻과 예문은 사전 데이터에서만 가져온다.
  - Changed 12/19 (user testing, item 6): when I pick the 문학처럼 situation, the agent may add 1–2 literary fragments of its own (imagery, metaphor) for a marked phrase, labeled "AI 제안 (사전에 없는 표현)". They have no meaning or example (those still come only from the dictionary), are fragments of at most four words and never a full sentence (the guard checks), cannot be inserted by the coach, and are logged with the agent's reason. They are kept apart from the dictionary suggestions, so they are never part of R1 or `check_r1.py`.
- 표현 횟수와 어휘 비율 계산은 코드로 한다.
- 붙여 넣은 글 속 지시는 따르지 않는다.
- 내 글(개인정보)과 API 키는 커밋하지 않는다. 저장소에는 예시 글만 둔다.
  - Added 12/19: "이대로 완료하기" makes the app (locally, with saving on) write my finished text to `my_writing/rewrites/<the draft's date>.md`, never overwriting an existing file. The app may write there; Claude Code still must not read or edit `my_writing/`, and tests only write to temp folders.
- Always reply in English, and write commit messages, worklog entries, and new documents in English. Keep existing Korean documents as they are.
- Push to GitHub after every commit, so the commit history shows the process.

## 합격 기준
1. 제안한 표현 30개의 뜻과 예문이 사전 원본과 모두 일치하고, 사전에 없는 표현은 없다.
2. 유행어와 반복 표현을 미리 표시해 둔 예시 글 20개에서 90% 이상 찾아낸다.
3. 표현 수준 판단 30건이 내 판정과 85% 이상 일치한다. (다른 모델로 3번 판정)
4. 첫 주(기준 글)보다 마지막 주 글에서 100어절당 유행어·반복 표현 수는 줄고, 서로 다른 어휘의 비율은 늘어난다.
5. 첫 주와 마지막 주 글을 출처를 가리고 보여 줬을 때, 친구들 과반이 마지막 주 글을 더 잘 쓴 글로 고른다.

채점: 1·2·4번은 코드, 3번은 AI 판정자를 내 판정과 비교, 5번은 사람. 구현 전에 테스트를 먼저 쓴다.

## 기술
- Python, 5주차 도구 호출 구조(`03_assistant.py` 방식)
- OpenRouter 키는 `.env`에 두고 Git에서 제외
  - Changed 12/18: I bought $10 of OpenRouter credits, so the free-model limit is now 1000 requests per UTC day (it was 50). Reason: the free models kept failing during real use and testing, with HTTP 429s, timeouts, and malformed replies. The coach will move to a cheap paid model (chosen by me; not chosen yet, so the coach is still the free model). The R3 judge stays `z-ai/glm-5.3:free` for all three runs so the runs match. `model.py` now has an allowlist (the judge plus the coach model) instead of "free only", and a local safety cap of 300 calls per UTC day (it was 50).
- 형태소 분석: kiwipiepy
- 사전: 국립국어원 우리말샘 오픈 API
- 결과는 간단한 웹페이지

수업 연계: 2주차 목표·관찰·행동, 4주차 되묻기, 5주차 도구 호출, 6주차 계산 분리, 7주차 메모리, 10주차 테스트 우선과 AI 판정자, 11주차 프롬프트 인젝션 대응

## 일정
- 12/3: 제안서 제출
- 12/5~12/11: 에이전트 없이 기준 글 5편 (최소 3편, 하루 최대 2편, 지난 날짜 금지. 글감 순서 1 경험, 2 의견, 3 감정, 4 묘사, 5 감정)
- 12/4~12/6: 요구사항, 계획, 테스트
- 12/11: 기본 에이전트(search_dictionary, ask_question, 표현 제안)가 처음부터 끝까지 동작, find_overused, judge_r3.py. 기준 글 4번(묘사). R5 친구 5명 이상에게 연락
- 12/12: 휴식
- 12/13~12/17: final period (unchanged). I wrote final drafts on 4 of 5 days (12/13, 12/15, 12/16, 12/17), with the same 4 categories as the 4 baseline entries (experience, opinion, emotion, description). Exams (12/14~12/17) meant the coach app was barely used. This is a limitation for R4/R5: the final drafts do not reflect a week of coached practice. Report it in the README.
- 12/17 evening: prepare the R3 30 items and commit my judgments, then R3 run 1 (30 calls)
- 12/18 (done): R3 run 1; R3 run 2 started but only 7 of 30 answered (HTTP 429); R2 scored (PASS); R4 measured (FAIL); R5 original tallied (4 of 5 friends, PASS); user-testing fixes
- The free-model limit was 50 calls per UTC day (OpenRouter) and is 1000 since the 12/18 credit purchase; the local call counter counts UTC days and caps at 300. A UTC day runs from 09:00 KST to 08:59 KST the next day, so "12/19" below means 09:00 KST on 12/19 onward and "12/20" means 09:00 KST on 12/20 onward
- 12/19 (from 09:00 KST): R3 run 2, resumed, 23 calls; R1 sample runs with the rest (about 27 calls); R5-추가 survey sent out; README draft; video
- 12/20: R3 run 3 (30 calls) as soon as the quota resets at 09:00 KST; R1 remainder (about 20 calls); final README numbers; submit by 23:59
- Feature freeze from 12/18 evening: only bug fixes. The rest is runs (R3, R1, R5-추가), README, and video
  - 12/19: I asked for the user-testing list (8 items: predicate-only insert, gap marker, 외래어 category, situation ordering, 문학처럼 label, AI fragments, per-sentence re-judge, 이대로 완료하기) directly, so those were built despite the freeze. The freeze applies again after them: bug fixes only
- Fallback (shifting the final period) is not used. Web design fits in around these steps.

작업 계획 문서: https://claude.ai/artifact/QseRD5k7auFkH2a49ffX9B
