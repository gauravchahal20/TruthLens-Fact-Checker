# Brief for the coding agent

**Project:** TruthLens, a multilingual (English/Hindi/Punjabi) fact-checking system for a college/research project. Must stay 100% free: the only key available is a Gemini free-tier key in `.env` (`GEMINI_API_KEY`). Read `README.md` first; it explains the method, the research questions and the experiment protocol.

## State
All logic is implemented and covered by 17 offline unit tests (`python -m unittest discover -s tests -v`, all passing with fakes). **Nothing has been run against the live Gemini API, Wikipedia or DuckDuckGo yet** (the original sandbox had no network). Your first job is to run it live and fix what breaks.

## Do these in order
1. Create a venv, `pip install -r requirements.txt`, copy `.env.example` to `.env`, set `GEMINI_API_KEY`.
2. Run the unit tests. They must pass.
3. Smoke-test live: `python evaluate.py data/mini_multilingual.csv --limit 5`. Fix model-name errors (set `GEMINI_MODEL` to a Flash model the key can use), JSON parsing problems, DuckDuckGo package issues (`ddgs`) or Wikipedia failures. Keep the changes small and add a test for each bug fixed.
4. Run `streamlit run app.py` and try an English claim, a Hindi claim, a Punjabi claim and the WhatsApp-forward example. Fix any UI errors. Check that the evidence graph renders.
5. Check the image tab with a screenshot of a claim.
6. Build `data/eval.csv` (see README: `convert_fever.py`, plus 40-100 hand-written Hindi/Punjabi claims with a `lang` column).
7. Run the experiment protocol from the README (fit calibration on `--split dev`, report on `--split test --suite`). Do not tune on the test split.
8. Write `REPORT.md`: method, dataset, results table from `results/summary.md`, what each ablation shows, honest limitations.

## Rules
- Free only. No paid APIs, no new paid services.
- Free tier is about 10 requests/minute; keep the rate limiter and the cache. Never remove caching.
- Never commit `.env`. Keep dependencies minimal.
- Keep the code simple and readable: the student must be able to explain every part.
- Do not change the evaluation protocol after seeing test results.
- If a result is bad, report it honestly rather than tuning toward it.
