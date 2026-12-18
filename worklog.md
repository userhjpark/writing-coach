# 작업 일지

## 12/3
- 제안서 제출
- 우리말샘 키 발급, 검색 시험 성공
- 저장소 생성
- 요구사항 문서(`REQUIREMENTS.md`) 작성: 합격 기준 5개를 R1~R5로 정리, (제안) 항목은 그대로 확정, R3는 3번 판정의 다수결
- 우리말샘 상세 조회(view) 시험: 일반 어휘와 관용구(`발이 넓다`)는 예문 있음, 속담(`가는 날이 장날`)은 예문 없음
- 관용구·속담은 `advanced=y`, `type1` 지정으로 검색됨. 상세 조회에는 표제어가 없어 검색 응답도 필요
- 검색·상세 조회 응답을 `tests/fixtures/`에 저장, README에 우리말샘 출처 추가
- R1 변경
  - 출처 있는 예문은 쓰지 않음. 이유: 저작권이 원저작권자에게 있음
  - `view_311.json`에서 출처 있는 예문을 지우고 Git 기록을 다시 써서 강제 푸시. 이전 커밋은 그대로 두기로 함
  - 예문 없는 속담은 뜻만 보여 주고 `예문 없음`으로 표시, 30개에 넣지 않음
  - 예문의 `{}`는 저장할 때 두고 화면에서만 지움
  - 표제어의 `()`(생략 가능), `[]`(앞 어절과 교체 가능) 규칙 추가

## 12/5
- 기준 글 쓰기 시작
- 계획 문서(`PLAN.md`) 작성, 검토 후 결정
- 결정과 이유
  - R4 첫 주를 12/5~12/10으로 변경, 마지막 주는 12/12~12/17 유지. 이유: 기준 글을 12/5에 쓰기 시작함
  - R2·R4의 반복 기준 변경: 한 글이 아니라 같은 기간(1주)의 모든 글에서 같은 기본형 3번 이상. 이유: 하루 3~5문장짜리 글 하나에서는 3번 반복이 드물어, 첫 주 수치가 0이면 R4를 통과할 수 없음. R2의 예시 글 20개는 여러 날 묶음으로 만듦
  - R3 합격선 유지, 에이전트의 수준 판단과 내 판정의 일치율도 참고로 기록. 이유: 합격 기준 정의만으로는 에이전트의 판단이 평가되지 않음
  - 예시 글 20개의 초안은 AI가 쓰고 정답은 내가 표시. 이유: 글과 정답을 한쪽에서 만들면 R2가 쉽게 통과될 수 있음
  - 웹페이지는 Flask. 이유: 계획의 추천안 채택
  - 모델은 OpenRouter 무료 모델(`:free`)만 사용, 에이전트와 판정자는 다른 회사. 이유: 비용을 낼 수 없음
  - 무료 한도(1분 20번, 하루 50번, 실패 포함)에 맞춰 모델 호출 최소화, 재시도 제한, R3 판정 90번은 이틀에 나눔. 모델 최종 선택은 도구 만들기 단계에서 함
  - 내 글이 제공 회사로 전송되므로 모델별 데이터 정책(기록·학습) 확인을 할 일로 추가
- Follow-up decisions and reasons
  - Daily agent use starts on 12/11. Reason: the baseline period now runs through 12/10 and must be written without the agent
  - Updated CLAUDE.md to the new schedule (baseline 12/5–12/10, daily use from 12/11). Added a rule: reply in English and write commit messages, worklog entries, and new documents in English; existing Korean documents stay in Korean
  - Approved: count every occurrence of a base form that reaches 3; exclude auxiliary verbs and dependent nouns from the general repetition count; match text length across the two R4 periods when counting
  - Changed: habitual expressions such as "것 같다", "진짜", and "너무" go on the slang/habit list and are always detected. Reason: excluding dependent nouns alone would miss "것 같다", one of the most common speech habits
  - R3 judge calls: 30 per day on 12/13, 12/14, and 12/15, failed calls retried on 12/16. Reason: 45 calls a day leaves only 5, not enough for the daily writing session (about 10 calls)
  - Push to GitHub after every commit. Reason: the commit history should show the process
- Setup: added requirements.txt (pinned) and installed it in .venv; ignored records/, cache/, and *:Zone.Identifier
- Added my level criteria (`data/levels.md`) and 50 writing prompts (`data/prompts.md`, converted to `data/prompts.json`) without changing the wording
- Detection order: match habit expressions as morpheme sequences before excluding dependent nouns, and do not count the matched morphemes (such as 같 in "것 같다") again as repetitions. Reason: kiwipiepy tags 것 as a dependent noun and 같 as an adjective
- AI drafted 20 fictional R2 sample texts (`data/examples/posts.json`, 4 bundles of 5 days) and proposed a slang/habit list (`data/slang.json`). No OpenRouter calls were made. Both await my review; answers are not marked yet
- Reviewed the slang/habit list: added 개꿀, 레전드, 미쳤다 (meaning "great"), 존맛, and one rule for the "개 + adjective" intensifier; removed 중꺾마 and 알잘딱깔센; kept the rest, with habits flagged every time
- Repetition decisions: count only the noun in words like 걱정되다 and 약속하다; do not count pronouns or numbers; do not count 있다, 하다, 되다, 없다 even as main verbs (`data/stopwords.json`)
- Marking answers with nth positions was hard for me, so I mark with brackets in `data/examples/marking.txt`. `scripts/convert_marking.py` (test written first) turns it into `answers.json` by reading only the brackets, with no detection logic

## 12/6
- Before marking, worked the new slang entries into the R2 drafts across bundles (`posts.json`, `marking.txt`): 개꿀, 레전드, 미쳤다 (one "great" use, one absurd-situation use), 존맛, 개좋다, 개웃기다. Reason: none of them appeared, so R2 would not have tested them
- 미쳤다 rule: detect 미쳤다/미쳤어/미친 as slang for both the "great" and the crazy or absurd meaning. Reason: both are casual expressions the coach can improve, and the agent picks a better expression from context. The verb meaning "to reach or affect" (영향을 미쳤다, 기대에 미치지 못했다) is not detected; the drafts include such sentences as traps
- Approved the overlap rule for R2: a detection counts when it overlaps a mark and has the same type
- Rewrote the 20 R2 sample texts because they were too clean to represent casual writing by teens and people in their early 20s. Each bundle now has 2 heavy posts (one in chat style with little spacing and ㅅ for ㅆ), 2 medium, and 1 almost clean to test false hits; a few off-list expressions are included for me to decide on
- On 12/7, test whether kiwipiepy's typo and spacing options handle the chat-style posts before writing the detector
- Off-list decisions: added 헐 and 멘붕 as slang; added 살짝 and 근데 as habits (근데 is a spoken form where writing would use 그런데 or 하지만); added 걍 as a form of 그냥
- Left off the list: 좀 (too common; the repetition rule still catches it at 3), -가지고, 맨날, 팀플, 고딩
- The R2 pass line stays at 90%
- New agent rule for ㅋㅋ and ㅠㅠ, outside the R2 slang list and R4 counts: detect by pattern; leave them in casual (일상) writing; for 어른스럽게 or 멋드러지게 writing, ask whether to keep them or describe the feeling, and do not ask again in that session after "keep"; if the situation is unknown, ask first. Test cases are in PLAN.md
- I will keep my marked answer files outside this repository so the AI never sees them; the repository's `marking.txt` and `answers.json` stay unmarked. Added `--input` and `--output` options to `scripts/convert_marking.py` (same defaults)
- The R2 answer key was drafted in a separate Claude chat and reviewed by me. It is kept outside the repository until scoring, and only its hashes (`data/examples/answers.sha256`) are committed now, before any detector code exists
- Scoring plan (not written yet): `scripts/eval_r2.py` takes `--answers`, prints only totals, and I run it myself with `./score`
- Added deny rules in `.claude/settings.json` so the AI cannot read `.env` or `my_writing/`

## 12/8
- Changed the web page from Flask to Streamlit so it can be deployed on Streamlit Community Cloud. `app.py` is a minimal shell for now; the coaching features will be added to it
- Keys are read by `coach/config.py`: from `st.secrets` when deployed, from `.env` locally (tests use their own values and never read the real `.env`)
- Privacy rule for the deployed app: other users' writing is never saved on the server. A draft lives only in the browser session (`st.session_state`). Saving to `records/` is allowed only locally and only with `SAVE_RECORDS=1` in `.env`; it is always off when deployed. This narrows the `save_record` plan in PLAN.md
- Replaced flask with streamlit in `requirements.txt`. Tests check that the app starts and that submitting a draft writes no files
- Deployed to Streamlit Cloud. The page looks too generic/AI-like. Will redesign after the coaching features work (around 12/13)
- Wrote baseline #1 without the agent
- The page now shows the draft's eojeol count, computed with kiwipiepy (`coach/text_stats.py`, tests written first), to confirm kiwipiepy works on the server
- Exams delayed the start. Baseline period moved to 12/8–12/12, final period to 12/13–12/17. Daily writing replaced by a count rule: 5 entries per period (max 2 per day, no backdating), minimum 3. In the final period I write a draft alone first, then use the coach; only drafts count for R4/R5
- The .claude/settings.json deny rule blocked Claude from writing my baseline into my_writing/, as intended. I saved it myself with nano
- Deploy issues: Secrets needed TOML format (quoted values); chose Python 3.13 on Streamlit Cloud
- Updated REQUIREMENTS.md with the new periods and count rule. R4 compares equal-length samples (or MATTR); R5 pairs are fixed by rule (same category, nth entry vs nth entry). Updated the matching dates in PLAN.md
- Found an earlier baseline: `my_writing/2026-12-05.md`, written without the agent on the night of 12/5. Original file time: 2026-12-06 00:39, recorded before I add frontmatter. I will add the frontmatter by hand without changing the text
- Baseline period is now 12/5–12/12: 12/5 is entry #1 (experience), 12/8 is entry #2 (opinion). The final period stays 12/13–12/17
- Category order, the same in both periods: 1 experience, 2 opinion, 3 emotion, 4 description, 5 emotion. R5 uses pairs 1–3 (nth entry vs nth entry), so 3 entries per period always give 3 pairs
- Updated CLAUDE.md, REQUIREMENTS.md, and PLAN.md to match

## 12/9
- No work (exam prep)

## 12/10
- Wrote baseline #3 (emotion) without the agent and saved it by hand
- Exams are 12/14–12/17; full-time work is possible from 12/17 evening to 12/20
- Replaced the remaining schedule: basic agent and R5 invitations on 12/11; baseline #4 and the R2 answer key commit (before any detection) on 12/12; daily draft then coach with no development on 12/13–12/17; measurements, web design, and R3–R5 on 12/17 evening–12/19; submission on 12/20
- Fallback: if the agent isn't usable by 12/13, the final period moves to 12/18–12/20 (min 3 drafts) and is reported as a limitation
- Updated PLAN.md, CLAUDE.md, and REQUIREMENTS.md to match

## 12/11
- R3 now runs one round (30 calls) per day: 12/17 evening, 12/18, 12/19, because two rounds on 12/19 would exceed the 50-call free limit. I prepare the 30 items and commit my own judgments before round 1
- Moved all 12/12 work to today and took 12/12 off: basic agent, find_overused, judge_r3.py, and baseline #4 (description), so the baseline period is 12/5–12/11. The R2 answer key is published only after scoring (the 12/6 hash shows it didn't change). Check the R1 count after the 12/13 session and run the coach on the 20 sample texts if short. Fallback drafts: 2 on 12/18, 1 early on 12/19, then R4 and the survey. Restored the note about using the coach for the 12/14 essay
- Built the basic coach, tests first: find_overused, search_dictionary, the agent loop with its tools, and the Streamlit flow. 157 tests pass without network access. Not yet tried with the real model or dictionary
- Spacing check on the chat-style sample posts (counts only): kiwipiepy splits unspaced text into nearly the same morphemes with or without spacing correction, so detection uses the original text. Eojeol counts do depend on spacing (2 vs. 33–41 per post), which matters for R4 if I write without spaces. posts.json was not used to change the slang list or detection rules
- The model runs only in the local app; the deployed page only detects, so visitors cannot use up the daily quota
- The default agent model ID is not yet checked against OpenRouter's list
- First live run: the dictionary worked; google/gemma-4-31b-it:free returned HTTP 429; nvidia/nemotron-3-ultra-550b-a55b:free completed a session in 3 calls and is now the default agent model, so the R3 judge must come from another company
- That run suggested 진짜, 너무, and 근데 as replacements for themselves. Fixed (test first): the code now drops dictionary results that are overused words, and the instructions ask for a different word
- Design change: suggestions now target the whole phrase (e.g. 진짜 피곤했다), because swapping one word (진짜 → 정말) does not improve the writing, which is the proposal's goal. 일상 = a plain word or dropping the filler; 어른스럽게 = a precise verb or adjective; 멋드러지게 = an idiom or proverb. Intensifiers only at 일상, no near-synonyms above it, every phrase needs an option above 일상, and only entries with a dictionary example are shown. Enforced in code, tests first
- First live run of the phrase-level design gave no suggestions (5 model calls): word search returned only nouns, whole-idiom searches matched nothing, and the model could not tell which results fit which level. Fixed (tests first): also search the 하다 form, fall back to the idiom's first word, and mark each result with the levels it fits. A dictionary-only check found 기진맥진하다, 흡족하다, and 파김치가 되다; some longer idioms still miss. Not yet re-run with the model
- Aligned the coach with `data/levels.md`, the R3 standard: everyday idioms (e.g. 발이 넓다) can be suggested at 일상 or 어른스럽게, and 멋드러지게 is for less common or literary idioms and proverbs. The model gets levels.md as its reference; code still requires an idiom or proverb for 멋드러지게. Tests first; no live run
- A live run after the levels change still gave no suggestions (4 model calls): the model kept searching and tried to search again in the last round instead of submitting. Fixed (tests first): search closes once any result fits above 일상, and the model is told to choose from the results. Not yet re-run with the model
- A live run then worked (3 model calls: 기진맥진하다 for 진짜 피곤했다, 흡족하다 for 너무 좋았다) but had no 멋드러지게 option. Added (tests first): if a phrase lacks one and the search found idioms or proverbs, the model is asked once to add any that fit, and the earlier choices are kept either way. No live run
- The app failed on a 6-sentence test text with 6 overused expressions: the model was given only a list of words, so it looked those words up, and one phrase without a higher option got the whole submission rejected. Reproduced with a fake model and fixed, no live calls: the code now picks up to 3 content phrases for the model to search, refuses searches for the overused word itself, lists the codes it may choose, drops only the phrases without a higher option (근데 and 것 같다 get just the 빼 보기 hint), and caps each button press at 3 model calls, retries included
- ask_question was rejected 3 times for quoting a sentence I did not write, probably because the model quoted my text with small changes. Fixed (tests first, no live calls): the model is told to quote only short exact fragments or not quote; the guard ignores differences in spacing and punctuation but still blocks changed words; blocked questions are shown in the decision log; and if no question gets through, a fixed one without quotes is asked
- Changed the suggestion layout, with wording I chose: my phrase is small and muted ("내 글: … → 이렇게 바꿔본다면?") and the suggested expressions are the main items. 일상 hints: "빼 보기" only for intensifiers; 것 같다 asks whether it is a guess or my own feeling, because dropping it can change the meaning (없을 것 같았다 ≠ 없었다); 근데 gets no hint, because dropping it can break the connection. Tests first, no live calls
- Known issue, not fixed now: "너무 맛있어서" got no option above 일상
- Fixed four problems with the suggestions (tests first, no live calls): each phrase has its own box with its hint and expressions; the code never gives the same expression to two phrases in a session, after 훌륭하다 was offered twice and did not fit 너무 맛있어서, and the model is told to match each phrase's meaning; full-sentence dictionary examples are shown first; and the rewrite box starts with my own sentence, unchanged, with no model call if I ask for a judgement without editing it
- Replaced the one-sentence rewrite box with a single box holding my whole draft, so I can edit anywhere in it, including several sentences, instead of one picked sentence at a time. The coach never inserts or changes anything. Only the sentences I changed are judged, in one model call, and code checks which suggested expressions I used; no change means no call. The revised text is saved apart from the first draft, which stays as is for R4/R5. Tests first, no live calls
- Fixed (tests first, no live calls): my answer to the coach's question is shown above the rewrite box and used as context for searching; a word already in the phrase is never suggested (너무 맛있어서 → 맛있다); slang comes first in the 3-phrase limit and is searched by meaning (nouns such as 압권 or 일품 are allowed there), with "어떤 점이 레전드였어요?" if nothing fits
- Added a 넣어 보기 toggle as a compromise. The coach must not write my sentences, but retyping an expression into my text was awkward. So the toggle only swaps my phrase for the dictionary headword in brackets, unconjugated, and a second click restores my words. I still fix the ending and the sentence myself
- Checked the NVIDIA free model's data policy: inputs are logged and used to improve NVIDIA products (not linked to identity). Most free models are similar, so I keep it but won't include identifying personal info, and skip the coach on days I don't want to share
- Exams (12/14–12/17): 12/13 is optional. Final drafts on days I can (min 3 by 12/17), coach only when I have time. PLAN.md will be updated on 12/17 evening

## 12/17
- Status check: 263 tests pass with no network. Built so far: find_overused, search_dictionary, ask_question, judge_sentence, pick_prompt, save_record, the agent loop, the Streamlit page. `data/prompts.json` exists with 50 prompts (emotion 13, experience 13, opinion 12, description 12). Not written yet: `judge_r3.py`, `check_r1.py`, `eval_r2.py` and `./score`, the R4 stats module and `measure_r4.py`, `make_r5.py`, `tally_r5.py`, `data/eval/`. The 12/11 plan listed `judge_r3.py`; it slipped
- What actually happened 12/12~12/17: exams made daily use impossible and 12/13 was optional. Final drafts were written on the days I could, and the coach was barely used. The "daily draft then coach" week did not happen, so it is reported as a limitation, not a completed plan
- Consequence for R1: real use gave very few distinct suggested expressions (far fewer than 30). If still short, run the coach on the 20 sample texts as planned
- New schedule: 12/17 R3 prep and run 1; 12/18 R3 run 2, R1 and R2 measurement, web design; 12/19 R3 run 3, R4, R5 survey, README draft; 12/20 R5 tally, README, video, submit. PLAN.md section 6 updated to match
- Not changed: REQUIREMENTS.md and CLAUDE.md still describe the final period as 12/13~12/17 with coach use. Needs a decision on how to word R4's final period (see the status report)
- Decision (later on 12/17): keep the final period 12/13–12/17. I wrote final drafts on 4 of 5 days (12/13, 12/15, 12/16, 12/17), same 4 categories as the baseline, but exams meant the coach app was barely used. Recorded as a limitation for R4/R5 in REQUIREMENTS.md and CLAUDE.md. Submission moved to 12/19: 12/17 R3 run 1; 12/18 R3 run 2, R2, R4, R5 survey out, R1 coach runs; 12/19 R3 run 3, R1 check, R5 tally, README, video, submit. PLAN.md and this log's earlier 12/17 schedule entry are superseded

## 12/17 (evening)
- Finished my own R3 judgments (`data/eval/r3_mine.json`, 30 items) before any judge model call. I mis-pressed item 13 (i13) and changed it from 괜찮음 to 과함 by editing the file before the first commit. This is the only change, made before I saw any AI judgment, and the commit message records it. After the commit the file is not changed
- While judging I found I dislike some dictionary expressions: 파김치가 되다 (I prefer 녹초가 되다) and 가슴에 멍이 들다 (feels odd). Plan for 12/18: a "내 기록" page where I can mark expressions I don't want, and the coach avoids them. This is a taste setting, not a change to R1: expressions still must match the dictionary
- R3 judge model decision (12/17): `google/gemma-4-31b-it:free` returned HTTP 429 on the first item in two tries (and on 12/11), and the fallback `meta/muse-ember-1.1:free` does not exist (HTTP 404). I retried gemma-4-31b once more as planned, it failed again, so the judge is `google/gemma-4-26b-a4b-it:free` for all three runs. Reasons: a different company from the agent (NVIDIA), Gemma's Korean ability (same family as the 31b), and stability (the 31b was rate-limited). The dead fallback was removed; a run stops if the model fails on the first item. The failed calls count toward today's 50
- R3 run 1 is still not done (12/17 evening): gemma-4-26b also returned HTTP 429 on the first item, so no response was saved and no run is recorded. 10 of today's 50 calls are used by the failures (nothing was sent but made-up items). Will retry later; 12/18's run 2 stays as planned only after run 1 succeeds
- Wrote, tests first and without live calls: `scripts/eval_r2.py` and `./score` (answer-key path in `.score_answers`, not committed; refuses on a hash mismatch), `coach/metrics/stats.py` with `scripts/measure_r4.py`, `scripts/make_r5.py`, `scripts/tally_r5.py`, `scripts/check_r1.py`. They have only been run on test data. 341 tests pass. `measure_r4.py` and `make_r5.py` read `my_writing/`, which the AI cannot see, so the file format (date in the file name, optional `---` frontmatter) is an assumption I could not check
- R3 judge model changed again (12/17): `z-ai/glm-5.3:free` for all three runs. Reason: Google's free tier kept returning HTTP 429 (gemma-4-31b on 12/11 and three times on 12/17, gemma-4-26b twice), and GLM is from a different company than both the agent (NVIDIA) and Google. It is on the free list of models that support tools; judging needs no tools. Before the run I make one probe call on item 1 and read the raw Korean answer myself
- R3 run 1 done (12/17, `z-ai/glm-5.3:free`): 30 of 30 answers saved in `data/eval/r3_judge/run1.json`, no failures. The probe on item 1 returned a clean `{"verdict": "괜찮음"}`. The first invocation hit my 595 s shell timeout after 23 answers (GLM is a reasoning model and slow), and the second invocation asked only the 7 missing items. 43 of today's 50 calls used, including the failed Google attempts. One run is indicative only; the 85% line applies to the majority of 3 runs

## 12/17 (R2)
- R2 scored by me with `./score`: 118 of 124 marks found (95.2%), 9 false hits. PASS (line 90%). Saved to `data/eval/r2_result.txt`
- Published the answer key as planned: copied `/home/user/r2-answers/answers.json` to `data/eval/answers.json`. Its SHA-256 (f2105389…e509) matches `data/examples/answers.sha256`, committed 12/6 before any detector code. Only `answers.json` was published; `marking.txt` stays outside the repo for now
- Misses (6): 폼미쳣다 and 미쳣다 (chat-style ㅅ for ㅆ spelling), 손님 once, 시간 three times (t18, t19 x2). False hits (9, all repeats): 빵 x3, 사다 forms (샀, 사, 살), 오다 forms (옴, 오, 옴). Listed in `data/eval/r2_details.txt` for the README. No fixes: the detector and slang list are frozen after scoring
- Published the marked `marking.txt` the same way: copied to `data/eval/marking.txt`. Its SHA-256 matches the marking.txt line in `data/examples/answers.sha256` (committed 12/6)

## 12/17 (R4)
- R4 measured by me: FAIL. First week: 28.87 slang/repeats per 100 eojeol, different-word share 0.615. Last week: 29.90 per 100, share 0.625. Both trimmed to 194 eojeol, 4 texts each. The per-100 number went up instead of down, so the rule "both must improve" fails. Saved to `data/eval/r4_result.txt`. No R4 rule is changed after seeing the result
- I wrote the 12/17 draft quickly without realizing it counts for R4. I keep it: removing data after seeing the result would be cherry-picking. It is a limitation to report with the exam-week one
- Added `--detail` to `scripts/measure_r4.py` (tests first): it prints, in the terminal only, the count per flagged expression for each period. Without the option nothing but numbers is printed. The output is not saved or committed

## 12/17 (first action)
- The model now chooses the first action instead of always asking: `ask_question` (default), `start_suggestions` (skip the question when the draft is already concrete), or `pass_draft` (nothing to change). All three are offered in the same first model call, so no extra call is spent. Code keeps two rules: pass is refused when the code found slang or repeated expressions, and start_suggestions is refused when it found none. Every choice and its reason go to the decision log (`choose_action`). If the model gives no usable choice, the default is to ask. The page shows a fixed message for the skipped question or the pass; the model's own words are never shown. Tests first, no live calls; one existing test was updated for the three offered tools
- Not tried with the real model yet: whether the free model picks sensibly between ask and suggest is unchecked

## 12/17 (내 기록 page)
- Added the "내 기록" page (`pages/1_내_기록.py`, tests first, no live calls): my habits over time (slang/repeats per 100 eojeol by day and the most repeated expressions, computed by code from saved drafts), the expressions I learned (added automatically when I use one in a rewrite that is not judged awkward, or by hand), and a list of expressions I don't want, which I can add to and remove from. The list starts with 파김치가 되다 and 가슴에 멍이 들다
- The coach never offers an expression on the don't-want list: results that match any spelling of a listed expression (including the `()` and `[]` forms) are dropped before the model can choose them, and the drop is logged. This is a taste setting, not a change to R1: every shown expression still matches the dictionary
- Privacy: the lists and the habits are saved to `records/memory.json` and `records/entries/` only on a local run with SAVE_RECORDS=1. On the deployed page nothing is written; the lists last for the session

## 12/17 (R5-추가)
- Added R5-추가 to REQUIREMENTS.md before any R5 survey went out and before any R5 result existed; the original R5 is unchanged. Pairs: my final draft vs my own rewrite of it after using the coach (entries 1-3), same blind method and majority rule. Reason: exams meant the coach was barely used in the final period, so the original R5 cannot show the coach's effect. This was a communication mistake during planning. Caveat to report: friends who answered both surveys may recognize the drafts
- Extended `make_r5.py` and `tally_r5.py` for R5-추가 (tests first, no live calls): `--kind rewrite` pairs the first three final drafts with my rewrite of each from `my_writing/rewrites/` (same file name; a missing rewrite stops the survey, pairs are never chosen by hand), same blind method, output in `records/r5_rewrite/`, same majority rule, output labelled R5-추가. The first survey's behavior and output are unchanged. `measure_r4.py` never reads the `rewrites/` subfolder, so rewrites do not enter R4. Not run on real files: I cannot see `my_writing/`

## 12/17 (chat spelling, added after R2 scoring)
- Added after R2 was scored (R2 stays 118 of 124, 95.2%; never re-score R2 with this): a separate check for chat-style spelling such as 미쳣다 (ㅅ for ㅆ in the final consonant), which `find_overused` does not find (it is one of the 6 R2 misses). `coach/metrics/chat_spelling.py` swaps ㅅ to ㅆ in each Hangul word and asks the detector's own slang matcher whether the result is slang. If so, the page asks "혹시 '미쳤다'를 쓰려던 거예요?" with 네/아니요. Yes: that word counts as that slang in the findings (the highlight, the suggestions). No: ignored, and not asked again for this draft. My text is never changed. The model is not called until I have answered
- Not touched: `find_overused`, `data/slang.json`, and `scripts/eval_r2.py`; a test checks that none of them mention the new module. Only the ㅅ-to-ㅆ swap is implemented; other chat spellings are not (the `SWAPS` table is where they would go). Tests first, no live calls; 401 tests pass

## 12/18 (user-testing feedback from my first real coach session)
- Item 1 (bug): the coach picked "게 친구들이" as a phrase, not slang or a repeat, and suggested 의지하다. Reproduced with a fake model, tests first: (a) `check_option` accepted any phrase copied from the draft when nothing was detected, and (b) a repeated noun (친구) counted as a detected word, so any phrase around it passed. Fixed: nothing detected means no model call and no suggestions; a repeated plain noun never makes a phrase (a noun cannot be swapped for a verb); a phrase must hold a detected slang, habit, or repeated verb/adjective together with the words it belongs to. Repeated nouns still show in the findings list
- Item 4 (noted, no fix now): few suggestions came up in the real session. Likely causes to look at later: the free model's search habits, the rule that every phrase needs an option above 일상, the one-word dictionary lookups, and now the removal of repeated-noun phrases. Not investigated
- Item 2: "진짜 건강이 최고인데" got 소중하다 as 어른스럽게, which changes the meaning (최고 is not 소중) and is an everyday word. Added two reminders to the suggestion instructions (tests first): a suggestion must keep the phrase's meaning, and common everyday words are 일상, not 어른스럽게. Prompt only; no code check, so the model can still get it wrong
- Item 3: two code-only hints, no model call (tests first): a sentence of more than 25 eojeol shows "이 문장은 N어절이에요. 나눠 보면 어때요?", and a parenthetical aside with Korean words inside, like "(핑계인가)", shows "괄호 속 혼잣말을 문장으로 풀거나 빼 보면 어때요?". Parentheses holding only numbers or abbreviations, like (3) or (KTX), are not asides. The hints show even on the deployed page, which has no model. Nothing is changed in my text
- Item 5: made the counts actionable (tests first, no live calls). (a) Next to 진짜, 너무, 완전, 되게 in the findings list there is a 빼 보기 toggle. It leaves every standalone occurrence (followed by a space) out of the rewrite box and marks each spot in the preview under the box; toggling again puts my exact words back. I decide which to keep. No toggle for slang (use suggestions) or for 것 같다 and 근데 (the meaning can change). The left-out words are replaced by invisible zero-width markers, which are removed before judging and saving. Words stuck to other text (진짜로) or at the very end are not touched. The rewrite box now also appears when I use the toggle without suggestions. (b) After judging, the page shows each expression's count before → after (e.g. 진짜 4번 → 1번), computed by code with the same detection and the same period, and saves it with the record; the 내 기록 page lists these changes
- Item 6: while the model works the page shows "내 코치", a small original mascot: a simple SVG pencil with a cute face (eyes, cheeks, smile), gently bobbing, with the three waiting lines I chose rotating: "사전 뒤적이는 중… 📖", "더 멋진 말 찾는 중!", "잠깐만, 거의 다 됐어!". No copyrighted or known characters. It is pure CSS (no Python loop or thread, so the server does nothing extra while it waits), under 6 KB, switched to one still line for users who prefer less motion, and removed as soon as the work ends, even on an error. It replaces the plain spinner. Tests first; I checked the HTML and the show/remove behavior but have not looked at it in a real browser, so the look and the animation still need my own eyes
- All of items 1-6 are from my first real coach session; none has been tried with the real model yet
- 첫 실사용 소감: 써 보면서 느낀 게, 확실히 내 글을 다시 보면서 수정하니까 글이 더 나아지는 것 같다. 코치가 대신 고쳐 주지 않고 다시 보게 만드는 게 도움이 됐다. (친구들한테 검증은 해 봐야 함)
- 한계: 추천 표현이 한 번에 2개 정도로 적게 나온다. 사전 예문, 뜻 일치, 반복 금지, 덩어리 3개 제한 때문에 많이 걸러진다. 엉뚱한 추천보다 적은 추천을 택한 셈이다.
- Item 7 (user-testing feedback): the page now shows "코치의 생각" (tests first, no live calls). `coach/thoughts.py` turns the decision log into short lines: the first-action reason (`choose_action`), the reason for each dictionary search, for the final choice of expressions, and for each judged sentence. Only steps where the model chose something are shown, and only reasons that are Korean text the guard let through; the code's English reasons, rejected steps, and withheld placeholders stay in the log (`코치의 판단 기록`, unchanged). Each line is cut at 150 characters
- Item 8 (user-testing feedback): an awkward judgement now teaches (tests first, no live calls). The judge call returns two more fields for awkward sentences: `part` (at most three eojeol, exactly as in my sentence) and `example` (one short sentence on an unrelated topic), and the instruction asks for the reason in plain Korean. Code checks: the part must be in the sentence and at most 3 eojeol; the example must be one statement of at most 60 characters, with no question mark, no offer or quote, and none of my content words or the suggested expressions' words (a few very common stems such as 하다, 있다, 되다 do not count). A rejected part or example is dropped alone, is logged as "part dropped" or "example dropped", and the reason is always shown. No extra model call
- This is a deliberate exception to "예시 문장도 만들지 않는다" in the instructions, decided by me: the example is on a different topic and is never my sentence rewritten. The word-overlap check is a heuristic: a synonym-only rewrite of my sentence would pass it. Not tried with the real model yet; it is untested whether the free model writes a good unrelated example or a part that is actually in the sentence
- Design change (12/18, user testing): the unrelated-topic example from item 8 felt too vague ("퀴즈도 아니고"), so it is replaced (tests first, no live calls). For an awkward sentence the page now shows the part, the plain-Korean reason, and 2-3 alternative frames for that part only, each with when to use it (e.g. "느끼는 건 … 때문이다 (이유를 말할 때)"). A frame must contain … for my words, be at most 40 characters, and share at most 2 content words with my writing; a bad frame is dropped alone. I still write the full sentence myself
- A "예시 문장 보기" button per awkward sentence shows one full example sentence labelled "코치 예시". It is made in the same judge call (no extra call), kept hidden until the click, and never put into the rewrite box. The example guard is looser than before: one statement of at most 150 characters, not my sentence again; it may use my words and topic. If the guard rejects the example, only the example is dropped
- Logging for the README: `show_example` entries "offered" (made, hidden) and "opened" (clicked, logged once) in the decision log, and `example_opened` on each saved judgement. `coach/example_use.py` counts offered and opened, so I can report honestly how often I opened them. Logs and records are written only on a local run with SAVE_RECORDS=1
- This changes the proposal's rule "never write sentences". Reason: in real use, hints alone were too vague to act on; I could see what was wrong but not what a better sentence could look like. What stays: the coach never edits my text by itself, nothing is inserted automatically, the example is hidden until I ask, and I write the final sentence. The change is recorded in CLAUDE.md and the guard tests, and R5-추가 is not affected (my rewrites are still mine). The README must say that examples exist and report how often I opened them. Not tried with the real model yet: whether the free model writes good frames with … and a usable example is unchecked
