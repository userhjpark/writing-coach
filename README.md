# writing-coach

## 출처

사전 데이터: 국립국어원 [우리말샘](https://opendict.korean.go.kr), [CC BY-SA 2.0 KR](https://creativecommons.org/licenses/by-sa/2.0/kr/). 출처가 표시된 용례와 멀티미디어 자료는 이 라이선스와 별도이며, 해당 저작권자의 조건을 따른다.

## Run

Locally: `pip install -r requirements.txt`, put `OPENROUTER_API_KEY` and `OPENDICT_KEY` in `.env`, then `streamlit run app.py`.

Streamlit Community Cloud: set the main file to `app.py` and paste the keys into the app's Secrets (see `.streamlit/secrets.toml.example`). The deployed app keeps writing only in the browser session and never saves it on the server.

## Notes

R5-추가 (final draft vs. my rewrite after using the coach): 4 of 5 friends chose the rewrite (pass). Four of the five had also answered the original R5; one had not seen the first survey and chose the rewrite in all 3 pairs. All five were asked to compare only the two texts in each pair.

## Known limitations

- The four friends who answered both surveys may have recognized the drafts from the original R5.
