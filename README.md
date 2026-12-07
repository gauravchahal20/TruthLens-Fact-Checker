# TruthLens: multilingual fact-checking with calibrated, cost-aware verification

100% free stack: **Gemini free tier** (reasoning) + **Wikipedia + DuckDuckGo** (evidence) + **local embeddings** (reranking) + **Streamlit** (UI).

## What is different from a plain "retrieve and ask an LLM" fact-checker

| # | Idea | Where | Why it matters |
|---|---|---|---|
| 1 | **Claim decomposition**: a claim becomes atomic sub-claims, each verified separately and rolled up by an explicit rule (any refuted -> refuted, all supported -> supported, else not enough info) | `verify.aggregate` | Compound claims ("X was built in 1631 in Agra") are where single-shot LLM judges fail |
| 2 | **Uncertainty-triggered debate**: a supporter and a refuter argue from the evidence, then a judge decides. Only runs when confidence is low or evidence conflicts | `verify.needs_debate`, `advocate` | Spends the scarce free-tier calls only where they can change the answer; the evaluation reports accuracy *per API call* |
| 3 | **Cross-lingual retrieval**: Hindi/Punjabi claims are searched in the original language *and* English | `retrieve.Retriever.search` | Indian-language evidence is thin; English evidence rescues it |
| 4 | **Credibility-weighted reranking** (.gov.in, WHO, Reuters, fact-checkers rank above random blogs) | `retrieve.rerank`, `config.CREDIBILITY` | Measurable with `no_credibility` ablation |
| 5 | **Grounding guard**: a SUPPORTED/REFUTED verdict that cites no matching evidence is downgraded to NOT_ENOUGH_INFO | `verify.parse_verification` | Cuts hallucinated verdicts |
| 6 | **Calibration + abstention**: Platt scaling of model confidence, plus a threshold chosen to hit a target selective accuracy (risk-coverage curve, ECE) | `metrics.py`, `evaluate.py --fit-calibration` | The system knows when to say "I am not sure" |
| 7 | **Evidence graph** (claim -> sub-claims <- evidence, edges coloured by stance) | `graph.py`, app | Explanations a human can audit |
| 8 | **Multimodal input** (meme or screenshot -> claim) and **forward-ready correction text** in the claim's language | `Pipeline.extract_from_image`, `share_text` | Matches how misinformation actually spreads (WhatsApp) |
| 9 | **Reproducible, resumable experiments**: all Gemini calls and retrievals are cached in SQLite | `cache.py` | Ablations are free to re-run; the free quota is never wasted |

> **Positioning (be honest in your report):** claim decomposition, multi-agent debate and calibration each exist in the literature. The contribution here is the *combination*, the *uncertainty-triggered, cost-aware* use of debate, and the *systematic evaluation on Hindi/Punjabi claims under a free-tier budget*. Say that, cite related work (FEVER, AVeriTeC, SciFact, "Self-RAG", multi-agent debate papers) and do not claim more.

## Research questions (each has a ready-made ablation)

- **RQ1** Does credibility-weighted reranking improve accuracy? -> `full` vs `no_credibility`
- **RQ2** Does cross-lingual retrieval help Hindi/Punjabi claims? -> `full` vs `monolingual` (look at the `lang` column in `results/*.csv`)
- **RQ3** Is uncertainty-triggered debate worth its extra API calls? -> `full` vs `no_debate` (accuracy, avg calls, debate rate)
- **RQ4** Does calibration + abstention give reliable selective accuracy? -> `ece_raw` vs `ece_cal`, `results/risk_coverage_full.csv`
- Also: decomposition (`no_decompose`), grounding guard (`no_grounding_guard`), Wikipedia vs web (`wiki_only`, `web_only`), embeddings vs lexical (`lexical_only`).

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then paste your free key from https://aistudio.google.com/apikey
```

If `sentence-transformers` is too heavy to install, remove it from `requirements.txt`; TruthLens falls back to lexical similarity automatically (use the `lexical_only` variant to compare).

## Run

```bash
python -m unittest discover -s tests -v          # offline test suite (no key, no network)
streamlit run frontend/app.py                     # the frosted-glass web app
python -m truthlens "The Earth orbits the Sun."  # CLI fact-check (prints verdict, confidence, share text)
python evaluate.py data/mini_multilingual.csv     # quick sanity run (34 claims: English, Hindi, Punjabi)
```

### Command-Line Interface (CLI)

Verify any claim directly from your terminal:
```bash
python -m truthlens "Paris is the capital of France."
```

Example CLI output:
```text
Claim: Paris is the capital of France.
Verdict: SUPPORTED
Confidence (Calibrated): 91.2%
Raw Confidence: 95.0%

Forward-ready text:
Paris is the official capital of France according to official government and encyclopedic records.
```
When an uncalibrated fallback model answers, the CLI indicates `(Uncalibrated)` and prints the provider and model name.

## The proper experiment (what goes in the report)

```bash
# 1. Build a real evaluation set (FEVER dev from https://fever.ai/dataset/fever.html), plus add your own Hindi/Punjabi claims
python scripts/convert_fever.py data/labelled_dev.jsonl data/eval.csv --per-label 40

# 2. Fit calibration + abstention on the DEV half only
python evaluate.py data/eval.csv --split dev --fit-calibration --target-acc 0.9

# 3. Report on the held-out TEST half, with all ablations
python evaluate.py data/eval.csv --split test --suite
```

Results land in `results/summary.md` (one row per variant), `results/<variant>.csv` (per claim) and `results/risk_coverage_full.csv`.
The dev/test split is deterministic (hash of the claim text), so there is no leakage between calibration and reporting.

**Free-tier budget:** about 10 requests/minute, so roughly 2-5 Gemini calls per claim means 100 claims take 30-60 minutes per variant. The first run is slow; everything is cached, so the same claims under another variant reuse retrieval, and an interrupted run resumes. If you hit the daily quota the runner stops cleanly: run the same command again later. Use `--limit 30` while developing.

## Project layout

```
TruthLens-Fact-Checker/
├── data/                   Evaluation and benchmark datasets (eval.csv, my_claims.csv, labelled_dev.jsonl)
├── docs/                   Project documentation & research reports
│   ├── TruthLens_Project_Report.pdf  Complete print-ready PDF report (with UI & eval figures)
│   ├── FULL_PROJECT_REPORT.md        Complete beginner-friendly step-by-step project report
│   ├── REPORT.md           Empirical research report & experimental findings
│   ├── VIVA_QA.md          Viva examination preparation (26 defensible Q&As)
│   └── PRESENTATION_OUTLINE.md  10-12 slide defense presentation outline
├── frontend/               Streamlit web application, UI styling, and assets
│   ├── app.py              Main Streamlit web app (frosted-glass theme)
│   ├── theme.py            Frosted-glass styling, brand components, and dynamic clock
│   └── assets/             Brand logo (SVG) and browser favicon (PNG)
├── results/                Experimental logs, Platt calibration parameters, summary table, figures
├── scripts/                Data processing & conversion tools (convert_fever.py)
├── tests/                  Offline test suite (test_offline.py)
├── truthlens/              Core Python package (pipeline, models, llm, retrieve, verify, metrics, graph)
├── evaluate.py             Evaluation runner & ablation benchmark suite
├── README.md               Project overview & quickstart guide
├── AGENTS.md               Agent instructions & specification
└── requirements.txt        Minimal Python dependencies
```

## Settings (`.env` or environment)

`GEMINI_MODEL` (default `gemini-3.1-flash-lite`; set to any Flash model your key can use in AI Studio), `GEMINI_MIN_GAP` (seconds between calls, default 6.5), `TRUTHLENS_CACHE`, `EMBED_MODEL`.

### Optional Fallback & Multi-User Web Deployment (BYOK)

In the Streamlit web app ([`frontend/app.py`](frontend/app.py)), visitors can bring **their own API key** from **15+ LLM providers** right in the top bar:
- **Gemini** (Google AI Studio — text claims + image OCR)
- **OpenAI**, **Anthropic (Claude)**
- **Groq**, **Cerebras**, **DeepSeek**, **Mistral**, **OpenRouter**, **Together AI**, **xAI (Grok)**, **Hugging Face**, **NVIDIA NIM**, **Fireworks AI**, **Perplexity**
- **Custom OpenAI-compatible** (Ollama, LM Studio, vLLM, LocalAI, etc.)

Keys stay strictly inside each visitor's browser session (`st.session_state`), with per-API-key rate limiting, thread-safe WAL SQLite caching, and shared read-only embedding weights so one server handles many independent users safely. For public hosting (e.g. Streamlit Community Cloud with entrypoint `frontend/app.py`), leave `.env` unset or set `TRUTHLENS_PUBLIC_BYOK=1` to require every user to supply their own key.

When `LLM_FALLBACK=1` is set in `.env`, if Gemini raises `QuotaExhausted`, TruthLens retries the call once with an OpenAI-compatible provider (e.g. Groq, Cerebras, OpenRouter, Ollama) and keeps using it for the rest of the session:
- `LLM_FALLBACK`: Set to `1` to enable fallback.
- `OPENAI_BASE_URL`: Base URL (e.g. `https://api.groq.com/openai/v1`, `https://openrouter.ai/api/v1`, `http://localhost:11434/v1`).
- `OPENAI_API_KEY`: API key for the provider (optional for local Ollama).
- `OPENAI_MODEL`: Model name to query (e.g. `llama-3.1-8b-instant`, `gpt-4o-mini`).

*Evaluation Isolation:* `evaluate.py` disables fallback by default so experiment results remain strictly on a single model. Pass `--allow-fallback` to permit fallback during evaluations (prints a warning if fallback was used).
*Multimodal Note:* Image input (`extract_from_image`) remains Gemini-only and displays a clear error if the Gemini quota is exhausted.

## Limitations (put these in the report)

- Web snippets are short; retrieval quality caps accuracy.
- Gemini's confidence is self-reported; calibration improves it but does not make it exact, and small dev sets give noisy thresholds.
- The mini dataset is a smoke test written by hand. Use FEVER/AVeriTeC for headline numbers and add your own Hindi/Punjabi set.
- FEVER is Wikipedia-based, so Wikipedia retrieval is advantaged on it; report this.
- An LLM judge can be wrong or biased; this tool assists a human fact-checker, it does not replace one.
