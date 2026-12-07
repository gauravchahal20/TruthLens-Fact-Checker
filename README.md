# TruthLens — Multilingual Fact-Checking AI Using RAG

[![Live App](https://img.shields.io/badge/Live%20Web%20App-truthlens--verify.netlify.app-f0876e?style=flat-square)](https://truthlens-verify.netlify.app/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square)](requirements.txt)

**TruthLens** is a multilingual Retrieval-Augmented Generation (RAG) fact-checking platform supporting **English**, **Hindi (`हिन्दी`)**, and **Punjabi (`ਪੰਜਾਬੀ`)**. It verifies claims, news snippets, WhatsApp forwards, and uploaded screenshots against live encyclopedic and web evidence, with source credibility weighting, atomic claim decomposition, grounding guards, calibrated confidence scoring, and multi-provider BYOK (Bring Your Own Key) support.

---

## Live Deployments

- **Production Web App & Serverless API:** [https://truthlens-verify.netlify.app/](https://truthlens-verify.netlify.app/)
- **Interactive Streamlit Research UI:** [https://truthlens-factchecker.streamlit.app/](https://truthlens-factchecker.streamlit.app/)

---

## Key Capabilities

| Feature | Module | Description |
|---|---|---|
| **Atomic Claim Decomposition** | `truthlens/pipeline.py` | Splits multi-part claims or WhatsApp forwards into atomic sub-claims while preserving negation polarity, then aggregates verdicts explicitly (`REFUTED` overrides, else all `SUPPORTED`, else `NOT_ENOUGH_INFO`). |
| **Cross-Lingual Retrieval** | `truthlens/retrieve.py` | Searches Wikipedia and web sources in both the claim's native script and English, rescuing sparse regional-language coverage. |
| **Credibility-Weighted Reranking** | `truthlens/config.py`, `truthlens/retrieve.py` | Ranks official/authoritative domains (`.gov.in`, `who.int`, `nih.gov`, `reuters.com`, `apnews.com`, `altnews.in`, `boomlive.in`, `wikipedia.org`) above unverified sources using multilingual embeddings (with automatic lexical fallback). |
| **Grounding Guard** | `truthlens/verify.py` | Blocks unsupported hallucinations by downgrading verdicts that fail to cite valid retrieved evidence indices to `NOT_ENOUGH_INFO`. |
| **Uncertainty-Triggered Debate** | `truthlens/verify.py` | Runs a supporter vs. refuter advocate review only when initial confidence is uncertain or evidence conflicts, optimizing API cost. |
| **Platt Calibration & Abstention** | `truthlens/metrics.py` | Fits temperature/Platt scaling on a dev split (`results/calibration.json`) and supports selective abstention via risk-coverage thresholding. |
| **Multi-Provider BYOK (15+ Providers)** | `truthlens/llm.py`, `public/app.js`, `netlify/functions/api.mjs` | Supports **Gemini**, **OpenAI**, **Anthropic (Claude)**, **Groq**, **Cerebras**, **DeepSeek**, **Mistral**, **OpenRouter**, **Together AI**, **xAI (Grok)**, **Hugging Face**, **NVIDIA NIM**, **Fireworks AI**, **Perplexity**, and **Custom (Ollama / vLLM)** with session-scoped keys and per-key rate limiting. |
| **Multimodal OCR & Forwardable Replies** | `truthlens/pipeline.py`, `frontend/app.py` | Extracts factual claims from uploaded meme/screenshot images via Gemini Vision and produces concise forward-ready corrections in the user's language. |
| **Concurrent WAL Disk Cache** | `truthlens/cache.py` | Thread-safe SQLite WAL cache ensures deterministic reproducible evaluations and safe multi-user concurrency. |

---

## Architecture

```text
User Input (Text / Image / Forward)
        │
        ▼
  1. Plan & Decompose   ──► Language detection + atomic sub-claims + EN/native queries
        │
        ▼
  2. Cross-Lingual RAG  ──► Wikipedia + Web search ──► Credibility + semantic reranking
        │
        ▼
  3. Grounded Verify    ──► Per-sub-claim citations + Grounding Guard
        │
        ├──► (Low confidence / conflict) ──► Supporter vs. Refuter Debate ──► Judge
        │
        ▼
  4. Calibrate & Output ──► Verdict + Confidence + Evidence Grounding + Shareable Correction
```

---

## Quickstart

### 1. Clone & Install

```bash
git clone https://github.com/gauravchahal20/TruthLens-Fact-Checker.git
cd TruthLens-Fact-Checker

python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
```

*(Optional: If you omit `sentence-transformers` for lightweight serverless deploys, TruthLens automatically falls back to multilingual lexical similarity.)*

### 2. Run Locally

```bash
# Offline test suite (52 unit, UI & SEO tests — no network or API key required)
python -m unittest discover -s tests -v

# Zero-Streamlit production web app + Python REST API (http://localhost:8000)
python server.py

# Streamlit dashboard (http://localhost:8501)
streamlit run frontend/app.py

# CLI fact-check
python -m truthlens "The Great Wall of China is visible from space with the naked eye."
```

### 3. Deploy to Netlify (Production Web App + Serverless API)

This repository includes [netlify.toml](netlify.toml), static SEO assets in [public/](public/), and a zero-dependency Node serverless API in [netlify/functions/api.mjs](netlify/functions/api.mjs) serving `/api/verify`, `/api/ocr`, and `/api/health`.

```bash
npx netlify deploy --prod
```

---

## Evaluation & Research Benchmarks

Deterministic split evaluation & ablation runner (`evaluate.py`):

```bash
# 1. Convert FEVER benchmark data (plus multilingual claims)
python scripts/convert_fever.py data/labelled_dev.jsonl data/eval.csv --per-label 40

# 2. Fit Platt calibration on the dev split only
python evaluate.py data/eval.csv --split dev --fit-calibration --target-acc 0.9

# 3. Run full evaluation & ablation suite on the held-out test split
python evaluate.py data/eval.csv --split test --suite
```

Experimental tables, calibration parameters, error analysis, and plots are saved in [`results/summary.md`](results/summary.md), [`results/figures/`](results/figures/), [`docs/REPORT.md`](docs/REPORT.md), and [`docs/TruthLens_Project_Report.pdf`](docs/TruthLens_Project_Report.pdf).

---

## Repository Structure

```text
TruthLens-Fact-Checker/
├── truthlens/                 Core Python RAG verification package
│   ├── pipeline.py            End-to-end orchestration (plan, retrieve, verify, debate, calibrate)
│   ├── llm.py                 Gemini, Anthropic & OpenAI-compatible client with per-key rate limiter
│   ├── retrieve.py            Cross-lingual Wikipedia & DuckDuckGo search + credibility reranking
│   ├── verify.py              Sub-claim grounding guard, debate orchestration & label aggregation
│   ├── metrics.py             Platt scaling, ECE, AUROC, Brier score & risk-coverage evaluation
│   ├── cache.py               Thread-safe WAL-mode SQLite disk cache
│   ├── graph.py               Graphviz evidence graph builder
│   └── config.py              Central configuration & credibility priors
├── public/                    Production zero-Streamlit SEO web app (Netlify / static CDN)
│   ├── index.html             Semantic HTML5, Schema.org JSON-LD, OpenGraph & BYOK UI
│   ├── app.js                 Multi-provider client & serverless API integration
│   ├── styles.css             Frosted-glass responsive design
│   ├── robots.txt             Crawler directives
│   └── sitemap.xml            XML sitemap
├── netlify/functions/         Serverless API routes (/api/verify, /api/ocr, /api/health)
├── frontend/                  Streamlit interactive dashboard & visual evidence graph
├── data/                      Evaluation datasets (FEVER subset + English/Hindi/Punjabi claims)
├── results/                   Calibration params, summary metrics, error analysis & plots
├── docs/                      Research reports, viva Q&A, slides & compiled PDF report
├── scripts/                   Dataset preparation scripts (convert_fever.py)
├── tests/                     Automated offline test suite (52 tests)
├── server.py                  Standalone multi-threaded HTTP + JSON API server
├── evaluate.py                Benchmark & ablation suite runner
├── netlify.toml               Netlify build, functions & security headers config
├── requirements.txt           Python dependencies
└── LICENSE                    MIT License
```

---

## Environment Variables

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | — | Gemini API key for CLI / `evaluate.py` / optional local server fallback |
| `GEMINI_MODEL` | `gemini-3.1-flash-lite` | Default Gemini Flash model |
| `GEMINI_MIN_GAP` | `6.5` | Minimum per-key seconds between Gemini calls |
| `TRUTHLENS_PUBLIC_BYOK` | `0` | Set to `1` in Streamlit web deploys to strictly require visitor BYOK keys |
| `LLM_FALLBACK` | `0` | Set to `1` with `OPENAI_BASE_URL` & `OPENAI_MODEL` for automatic quota failover |

---

## Author & License

Built by **Gaurav Chahal** · Licensed under the [MIT License](LICENSE).
