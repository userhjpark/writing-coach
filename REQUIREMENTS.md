# 요구사항

CLAUDE.md의 합격 기준 5개를 확인할 수 있는 요구사항으로 옮긴 문서다.
**(제안)** 표시는 CLAUDE.md에 없어서 새로 정한 세부 기준이며, 확정 전까지 바꿀 수 있다.

| ID | 요구사항 | 합격선 | 확인 방법 |
|---|---|---|---|
| R1 | 사전 일치 | 30개 중 30개 일치 | 코드 |
| R2 | 유행어·반복 표현 탐지 | 90% 이상 | 코드 |
| R3 | 표현 수준 판단 | 85% 이상 (30건 중 26건) | AI 판정자 vs 내 판정 |
| R4 | 글의 수치 변화 | 두 지표 모두 개선 | 코드 |
| R5 | 친구 블라인드 평가 | 과반 | 사람 |
| R5-추가 | 초고 대 코치 사용 뒤 고쳐 쓴 글, 블라인드 평가 | 과반 | 사람 |
| R4′ | 초고 대 코치 뒤 고쳐 쓴 글의 수치 (추가 확인, 12/19) | 두 지표 모두 개선 | 코드 |
| R3″ | 코치가 "원하지 않는 표현"을 제안하지 않음 (추가 확인, 12/19) | 0건 | 코드 |
| R3′ | 친구 판정과의 일치율 대 AI 판정자 (추가 확인, 12/19, 선택) | 판정자 ≥ 친구 평균 | 사람 + 코드 |

## R1. 제안 표현은 사전 원본과 일치한다

- **측정 대상:** 에이전트가 제안한 표현 30개의 표제어, 뜻, 예문
- **합격선:** 30개 모두 사전에 있고, 뜻과 예문이 원본과 같다. 하나라도 어긋나면 불합격.
- **확인 방법:** 코드. 제안마다 `target_code`로 저장해 둔 우리말샘 응답을 찾아 문자열을 비교한다.
- **(제안)** 앞뒤 공백만 무시하고 글자 그대로 비교한다. 표제어의 `-`, `^` 기호는 제거하고 비교한다.
- **(제안)** 30개는 서로 다른 표현이며, 출처 없는 예문이 있는 뜻만 센다.
- **개수 확인:** Real use gave very few distinct expressions (exams meant the coach was barely used). On 12/18, run the coach on the 20 sample texts to collect enough, within the free call limit. The R1 check runs on 12/19.
- **예문 사용:** 출처(`source`)가 없는 예문만 쓴다. 출처가 있는 예문은 저작권이 원저작권자에게 있으므로 제안하지 않고, 공개 저장소의 예시 데이터에서도 지운다.
- **속담:** 예문이 없으면 뜻만 보여 주고 `예문 없음`으로 표시한다. 예문을 지어내지 않으며, R1의 30개에 넣지 않는다.
- **표제어의 `()`, `[]`:** 저장하는 데이터에는 사전 표기를 그대로 둔다.
  - `()` 안의 말은 생략할 수 있다. `발(이) 넓다` → `발이 넓다`, `발 넓다`
  - `[]` 안의 말은 바로 앞 어절과 바꿔 쓸 수 있다. `넓다[너르다]` → `넓다`, `너르다` / `가는[가던] 날이 장날` → `가는 날이 장날`, `가던 날이 장날`
  - 사용자의 글이나 검색어와 맞출 때는 위의 모든 형태를 같은 표현으로 본다.
  - 화면에는 `()`의 말은 넣고 `[]`의 말은 뺀 기본형을 보여 준다. `발(이) 넓다[너르다]` → `발이 넓다`
- **필요한 데이터**
  - 제안 기록 30건 (표제어, `target_code`, 뜻, 예문)
  - 우리말샘 API 원본 응답 (검색 결과와 상세 조회 결과). 관용구와 속담은 상세 조회에 표제어가 없어 검색 결과에서 가져온다.
- **예문의 중괄호:** 예문에서 표제어를 감싼 `{}`는 저장하는 데이터에 그대로 두고, 화면에 보여 줄 때만 지운다.
- **확인한 것:** 검색 응답에는 뜻만 있고, 예문은 상세 조회 API에서 받는다. `view_311.json`(일반 어휘)은 출처 없는 예문 3개, `view_603249.json`(관용구)은 1개이고, `view_600498.json`(속담)은 예문이 없다. 파일은 `tests/fixtures/`에 있다. `view_311.json`은 원본에서 출처 있는 예문(신문 1개, 옛 문헌 4개)을 지운 것이다.
- **검색 방법:** 관용구와 속담은 `advanced=y`, `type1=idiom` 또는 `proverb`, `method=include`로 찾았다. `가는[가던] 날이 장날`은 전체 구절로는 나오지 않아 `장날`로 검색했다.

- **Added 12/19 (user testing):** the agent's own literary fragments ("AI 제안 (사전에 없는 표현)", only at the 문학처럼 situation) are not dictionary suggestions. They are saved apart (`ai_proposals`), so `check_r1.py` and the R1 sample runs never count them. Meanings and examples still come only from the dictionary.

## R2. 유행어와 반복 표현을 찾아낸다

- **측정 대상:** 미리 표시해 둔 유행어·반복 표현 중 코드가 찾아낸 비율
- **합격선:** (찾아낸 수 ÷ 표시해 둔 수) ≥ 90%
- **확인 방법:** 코드. 정답 표시와 탐지 결과를 비교한다.
- **(제안)** 글별 평균이 아니라 20개 글의 표시를 모두 합쳐 계산한다.
- **반복 표현:** 같은 기간의 모든 글을 합쳐 같은 기본형(형태소 분석)이 3번 이상 나온 것이다. 조사, 어미 같은 문법 요소는 뺀다. 예시 글에서는 여러 날의 글을 묶은 한 묶음이 한 기간이며, 묶음끼리는 합치지 않는다.
- **반복을 세는 품사:** R4의 어휘와 같다(명사, 동사, 형용사, 부사). 일반 반복 집계에서 보조 용언과 의존 명사는 뺀다.
- **세지 않는 것:** 대명사와 수사는 세지 않는다. 기본 용언 `있다`, `하다`, `되다`, `없다`는 본용언이어도 세지 않는다. 목록은 `data/stopwords.json`이다.
- **`걱정되다`, `약속하다` 같은 말:** 명사(`걱정`, `약속`)만 센다.
- **말버릇 표현:** `것 같다`, `진짜`, `너무` 같은 말버릇은 유행어·말버릇 목록에 넣어, 반복 횟수와 상관없이 나올 때마다 찾는다. `것 같다`는 의존 명사 `것`이 있어도 찾는다. 정답지에서는 `slang`으로 표시한다. 목록은 `data/slang.json`이다.
- **`ㅋㅋ`, `ㅠㅠ`:** R2의 유행어·말버릇 목록에 넣지 않고 정답지에 표시하지 않는다. 에이전트가 따로 다룬다(`PLAN.md`).
- **`개-` 강조:** 형용사나 동사 앞의 강조 `개`(`개좋다`, `개웃기다`, `개맛있다`)는 규칙 하나로 찾는다.
- **`미쳤다`:** `미쳤다`, `미쳤어`, `미친`은 좋다는 뜻이든, 어이없거나 심한 상황을 말하는 뜻이든 유행어(`slang`)로 찾는다. 둘 다 코치가 더 나은 표현을 권할 수 있는 입말이고, 어떤 표현이 맞는지는 에이전트가 문맥을 보고 고른다. 닿거나 영향을 준다는 뜻의 동사(`영향을 미쳤다`, `기대에 미치지 못했다`)는 찾지 않는다.
- **겹침 기준:** 탐지한 위치가 정답 표시와 겹치고 구분(유행어/반복)이 같으면 찾은 것으로 본다. 정답 표시 하나는 한 번만 센다.
- **세는 법:** 3번 이상이 된 기본형은 첫 번째를 포함해 나온 횟수를 모두 센다. 유행어이면서 반복인 것은 유행어로 한 번만 센다.
- **(제안)** 잘못 찾은 수(표시하지 않았는데 찾은 것)도 함께 기록한다. 합격 여부에는 넣지 않는다.
- **필요한 데이터**
  - 예시 글 20개 (공개 저장소에 올리므로 지어낸 글만 사용). 초안은 AI가 쓰고, 여러 날의 글 묶음으로 만든다.
  - **(제안)** 5일치씩 4묶음으로 만든다.
  - 글마다 정답 표시 (표현, 위치, 유행어/반복 구분). 탐지 코드를 만들기 전에 확정한다. 초안은 별도의 Claude 대화에서 만들고 내가 검토한다. 괄호(`[[ ]]` 유행어·말버릇, `{{ }}` 반복)로 표시하고 `scripts/convert_marking.py`로 `answers.json`을 만든다. 변환기는 괄호만 읽고 탐지하지 않는다.
  - 표시한 `marking.txt`와 `answers.json`은 채점 전까지 저장소 밖에 두고, 채점한 뒤에 공개한다. 두 파일의 해시(`data/examples/answers.sha256`)는 탐지 코드를 만들기 전인 12/6에 커밋했으므로, 공개한 파일이 바뀌지 않았음을 확인할 수 있다.
  - 유행어·말버릇 목록

## R3. 표현 수준 판단이 내 판정과 일치한다

- **측정 대상:** 표현의 수준(일상 / 어른스럽게 / 멋드러지게) 판단 30건에 대한 AI 판정자와 내 판정의 일치율
- **합격선:** 85% 이상, 즉 30건 중 26건 이상 (25건은 83.3%로 불합격)
- **확인 방법:** 에이전트와 다른 모델을 판정자로 써서 3번 판정하고, 내 판정과 비교한다. 일치율 계산은 코드로 한다.
- **(제안)** 건마다 3번 중 2번 이상 나온 수준을 판정자의 답으로 한다. 3번이 모두 다르면 불일치로 센다.
- **(제안)** 나는 AI의 판정을 보기 전에 내 판정을 먼저 적고, 이후 고치지 않는다.
- **참고 기록:** 같은 30건에서 에이전트가 판단한 수준과 내 판정의 일치율도 기록한다. 합격 여부에는 넣지 않는다.
- **(제안)** 에이전트의 수준 판단은 내 판정을 커밋한 뒤에 받고, 그 전에는 보지 않는다.
- **판정 일정:** 하루 한 회차(30번)씩 한다. 1회차 12/17 저녁, 2회차 12/18, 3회차 12/19. (Unchanged; the submission date moved to 12/19.) 실패한 호출은 빠진 것만 다시 하며, 어느 날도 무료 한도(하루 50번)를 넘기지 않는다.
- **1회차 전 준비:** 12/17에 1회차를 실행하기 전에 30건을 준비하고 내 판정을 먼저 커밋한다.
- **필요한 데이터**
  - 판단 대상 30건 (상황, 표현, 뜻, 예문). 세 수준이 고르게 들어가게 한다.
  - 수준별 판정 기준 설명
  - 내 판정 30건, 판정자 응답 90건(30건 × 3번), 에이전트 판단 30건, 사용한 모델 이름

## R4. 마지막 주 글의 수치가 첫 주보다 좋아진다

- **측정 대상**
  - 100어절당 유행어·반복 표현 수
  - 서로 다른 어휘의 비율 (서로 다른 어휘 수 ÷ 전체 어휘 수)
- **합격선:** 마지막 주가 첫 주보다 앞의 값은 **작고** 뒤의 값은 **커야** 한다. 둘 다 만족해야 합격. 같으면 불합격.
- **확인 방법:** 코드. 두 기간에 같은 코드와 같은 유행어 목록을 적용한다.
- **기간:** 첫 주(기준 글)는 12/5~12/11, 마지막 주는 12/13~12/17로 한다. 시험으로 기준 글이 12/5 다음에 멈췄다가 12/8에 다시 시작했다.
- **Final period kept at 12/13–12/17; honest limitation:** I wrote final drafts on 4 of 5 days (12/13, 12/15, 12/16, 12/17): 4 drafts, with the same categories as the 4 baseline entries (experience, opinion, emotion, description). Exams meant the coach app was barely used, so the final drafts are not the result of a week of coached practice. Any R4 improvement cannot be credited to the coach, and this must be stated in the README. The old fallback (moving the period to 12/18–12/20) is not used. The 5th entry does not exist in either period; the count rule (minimum 3) is met.
- **글 수 규칙:** 매일 쓰기 대신 기간마다 5편을 쓴다. 하루 최대 2편, 지난 날짜로 쓰지 않는다. 한 기간에 3편 미만이면 비교하지 않는다.
- **글감 순서:** 두 기간 모두 1 경험, 2 의견, 3 감정, 4 묘사, 5 감정 순서로 쓴다. 기준 글은 12/5 글이 1번(경험), 12/8 글이 2번(의견), 12/10 글이 3번(감정)이고, 4번(묘사)은 12/11에 쓴다.
- **반복 표현:** R2의 정의를 따른다. 한 기간의 글을 모두 합쳐 센다.
- **`ㅋㅋ`, `ㅠㅠ`:** R4에서 세지 않는다.
- **(제안)** `ㅋㅋ`, `ㅠㅠ`는 어절 수에서도 뺀다.
- **길이 맞추기:** 반복 수는 합친 글이 길수록 많이 잡히므로, 두 기간의 글을 날짜순으로 이어 붙여 짧은 쪽의 어절 수만큼만 잘라 유행어·반복 수를 센다.
- **초고만 센다:** 마지막 주에는 매일 먼저 혼자 초고(10분)를 쓰고 그다음 코치(5분)를 쓴다. R4·R5에는 초고만 쓴다. 고친 글을 쓰면 실력 변화와 도구의 도움을 구분할 수 없다.
- **(제안)** 어휘는 kiwipiepy로 나눈 명사, 동사, 형용사, 부사의 기본형으로 센다.
- **같은 길이로 비교:** 어휘 비율은 글이 길수록 낮아지므로, 두 기간의 글을 날짜순으로 이어 붙여 짧은 쪽의 어휘 수만큼만 잘라 같은 길이의 표본으로 비교한다. 또는 MATTR(이동 평균 어휘 비율)을 쓴다.
- **필요한 데이터**
  - 첫 주 기준 글: 에이전트 없이 쓴 글 5편 (3편 이상)
  - 마지막 주 글: 날짜가 기록된 초고 5편 (3편 이상)
  - R2의 유행어 목록과 탐지 코드
  - 원문은 `my_writing/`에만 두고 커밋하지 않는다. 저장소에는 계산 결과 수치만 올린다.

## R5. 친구들이 마지막 주 글을 더 잘 쓴 글로 고른다

- **측정 대상:** 출처를 가린 첫 주 글과 마지막 주 글 중 마지막 주 글을 고른 친구의 비율
- **합격선:** 응답한 친구의 과반 (50% 초과. 정확히 절반이면 불합격)
- **확인 방법:** 사람. 친구들이 고르고, 나는 응답을 센다.
- **(제안)** 친구는 5명 이상, 홀수로 모은다.
- **일정:** 12/11에 친구 5명 이상에게 연락한다. The survey goes out on 12/18 and is tallied on 12/19. The same limitation as R4 applies: the final drafts were not written with a week of coach use.
- **쌍은 규칙으로 정한다:** 1~3번 글로 3쌍을 만든다. 첫 주의 n번째 글과 마지막 주의 n번째 글이 한 쌍이며, 글감 순서가 같으므로 같은 종류(경험, 의견, 감정)끼리 묶인다. 한 기간에 3편만 있어도 3쌍이 나온다. 결과를 보고 쌍을 고르지 않는다. 날짜는 지우고 좌우 순서는 무작위로 섞는다.
- 2쌍 이상에서 마지막 주 글을 고른 친구를 "마지막 주 글을 고른 사람"으로 센다.
- **초고만 쓴다:** 마지막 주 글은 R4와 같은 초고를 쓴다.
- **필요한 데이터**
  - 글 3쌍 (친구에게 보여도 되는 글)
  - 어느 쪽이 마지막 주 글인지 적은 정답표
  - 친구별 응답 (이름 대신 번호로 기록)

## R5-추가. 친구들이 코치를 쓴 뒤 고쳐 쓴 글을 더 잘 쓴 글로 고른다

Added on 12/17, before any R5 survey was sent and before any R5 result existed. The original R5 above is unchanged.

- **Why:** Exams meant the coach was barely used in the final period, so the original R5 (first week vs. last week) cannot show the coach's effect on its own. This was a communication mistake during planning: I did not make clear that the final-period drafts would not be coach-assisted, so R5 was never going to test the coach. R5-추가 tests it directly.
- **Measured:** the share of friends who pick my own rewrite (written after using the coach) over the final draft it came from.
- **Pass line:** the same rule as R5. A friend counts as choosing the rewrite if they pick it in at least 2 of the 3 pairs. More than half of the friends must (exactly half fails). At least 5 friends, an odd number preferred.
- **Pairs, fixed by rule:** the first three final drafts, in file order (entries 1 to 3: experience, opinion, emotion), each against my own rewrite of that draft after using the coach. I do not choose pairs after seeing results. If a rewrite for one of the three is missing, the survey is not made.
- **Rewrites are mine:** the coach never edits my text or writes my rewrite for me (CLAUDE.md principle; since 12/18 it may show frames for an awkward part and, on request only, one example sentence, which is never inserted). I rewrite the draft myself after the coach's question and expression suggestions. Dates are removed and the left/right order is random, as in R5.
- **Method:** the same blind method and the same scripts as R5 (`make_r5.py --kind rewrite`, `tally_r5.py --kind rewrite`). The rewrites are kept in `my_writing/rewrites/`, named like the draft they come from, and are never counted in R4 or in the original R5 (both use drafts only).
- **Schedule:** the survey goes out on 12/18 and is tallied on 12/19, like R5.
- **Caveat to report:** a friend who also answered the original R5 may recognize the drafts. Report how many friends answered both surveys. A rewrite that scores better shows that a rewrite after coaching reads better; it does not show how much the coach itself contributed beyond my own second pass.
- **Needed data:** 3 pairs of texts friends may see, an answer sheet saying which side is the rewrite, and each friend's answers (numbered, no names). All of it stays in `records/r5_rewrite/` and is never committed.

## 추가 확인 (결과를 본 뒤 추가, 12/19)

Added on 12/19, after R3 runs 1 and 2 and the R4 result were known. **R3 and R4 above are unchanged, and their results stay as they are: R4 is FAIL (12/17); R3 is not final until run 3, and runs 1 and 2 (76.7% and 80.0%) are below the 85% line.** These checks do not replace them and are never reported as if they were the original criteria.

- **Why they were added after seeing R3 and R4:** the original R3 and R4 did not match what the project could show. R3 asks an AI judge to agree with my *taste* on expression levels, and the borderline cases are matters of taste, so a miss does not show the coach is wrong. R4 compares two weeks, but the final week fell in exam week, and I used the coach barely at all, so the final drafts do not show the effect of coached practice. These three checks ask narrower questions the project can answer. I wrote them down and committed this text before measuring anything.

### R4′. Final drafts 1–3 against my rewrites after using the coach
- **Measured:** the same two numbers as R4, with the same code: slang/repeated expressions per 100 eojeol, and the share of different words.
- **Texts:** the first three final drafts (12/13–12/17, in file order, entries 1 to 3) against my own rewrite of each (`my_writing/rewrites/`, named like the draft). The same pairs as R5-추가; I do not choose them after seeing results. A missing rewrite means no measurement.
- **Method, exactly as R4:** both sets are joined in order and trimmed to the shorter set's length in eojeol for the per-100 count, and to the shorter set's word count for the vocabulary share. `ㅋㅋ`, `ㅠㅠ` are not counted. Repeats are counted over the whole set (R2 definition).
- **Pass:** the per-100 count is **lower** and the vocabulary share is **higher** for the rewrites. Both must improve; equal fails.
- **Script:** `scripts/measure_r4_prime.py`. It prints numbers only and I run it myself. Result goes to `data/eval/r4_prime_result.txt` (numbers only).
- **Caveat to report:** a rewrite is a second pass by the same writer, so it can improve even without the coach. R4′ shows that the rewrites read better by the numbers, not how much the coach contributed.

### R3″. The coach never suggests an expression on my "don't want" list
- **Measured:** the number of suggested expressions that are on my don't-want list (any spelling of an item, as in the memory code). **Pass:** 0.
- **How:** (1) tests: every code path that calls the suggestion stage (the app, `smoke.py`, `run_r1_samples.py`) blocks the list; (2) `scripts/check_dont_want.py` scans the suggestions saved in `records/` and prints the count and the expressions found (no sentences).
- **Finding on 12/18:** the smoke run suggested `파김치가 되다`, which is on my list. The cause is that `scripts/smoke.py` called the suggestion stage without passing the list, so nothing was blocked. The app already passes it. The fix makes the list the default for every caller, and a test covers each script.

### R3′ (optional). Friends judge the same 30 items, blind
- **Only if 1–3 friends have time.** They get the same 30 items and the same level descriptions as the AI judge, and do not see my answers or the judge's.
- **Measured:** each friend's agreement with me (matches out of 30), then the average over friends. **Pass:** the AI judge's agreement with me by majority of its 3 runs is at least that average.
- **Reading it:** the friend average is the human ceiling for this taste task: if friends agree with me no better than the judge does, the 85% line asks more of the judge than people can give. It does not change the original R3 result.
- **Files:** `data/eval/r3_friend_survey.md` (text to send, no answers), `scripts/tally_r3_friends.py` (reads `records/r3_friends/`, which is never committed; numbered answers, no names). The judge's number needs all 3 runs.

## 공통 규칙

- 구현 전에 테스트를 먼저 쓴다.
- 모델은 허용 목록(R3 판정 모델 `z-ai/glm-5.3:free`와 코치 모델)만 쓴다. (Changed 12/18: this was "free models only"; see CLAUDE.md and PLAN.md.) 테스트는 API를 부르지 않는다.
- 개인 글과 API 키는 커밋하지 않는다.
- 합격선과 (제안) 항목은 결과를 보기 전에 확정하고, 이후 바꾸면 이유를 작업 일지에 남긴다.
