# Fact-Checking AI Using RAG (TruthLens)

**Project Title:** Fact-Checking AI Using RAG — A Multilingual, Calibrated Fact-Checking Workbench  
**Authors:** Gaurav Chahal (`CO24321`) & Divesh Thakur (`CO24319`)  
**Domain & Methods:** `RAG` · `LLM` · `NLI (Natural Language Inference)` · `Information Retrieval`  
**Languages Supported:** English, Hindi (हिन्दी), Punjabi (ਪੰਜਾਬੀ), and more  
**Tech Stack (100% Free):** Python 3.12, Google Gemini Free Tier (`gemini-3.1-flash-lite`), Wikipedia MediaWiki API, DuckDuckGo Search (`ddgs`), Sentence-Transformers, SQLite, Graphviz, Streamlit  

---

## Table of Contents

- **1. [Introduction & Problem Statement](#1-introduction--problem-statement)**
  - 1.1 Why Manual Verification Fails at Scale
  - 1.2 Five Technical Challenges in Automated Fact-Checking
- **2. [Project Title & Requirements Compliance Matrix](#2-project-title--requirements-compliance-matrix)**
  - 2.1 Mapping Every Condition (`RAG + LLM + NLI + Information Retrieval`)
- **3. [Our Solution: What TruthLens Does](#3-our-solution-what-truthlens-does)**
- **4. [Technology Stack & Why We Chose Each Tool](#4-technology-stack--why-we-chose-each-tool)**
- **5. [Clean Project Folder Structure](#5-clean-project-folder-structure)**
- **6. [System Architecture — Step-by-Step Pipeline Walkthrough](#6-system-architecture--step-by-step-pipeline-walkthrough)**
  - 6.1 End-to-End 8-Stage Pipeline Flow
  - 6.2 Module-by-Module Explanation (Claim ID $\rightarrow$ IR $\rightarrow$ NLI $\rightarrow$ Calibration)
- **7. [Live Application Walkthrough (With UI Screenshots)](#7-live-application-walkthrough-with-ui-screenshots)**
  - 7.1 Landing Page & Method Controls
  - 7.2 Live Verdict Card, Calibrated Confidence & Evidence Strength
  - 7.3 Interactive Graphviz Evidence Graph & Audit Trail
- **8. [Engineering for Free-Tier Reliability](#8-engineering-for-free-tier-reliability)**
- **9. [Dataset, Evaluation Setup & No-Leakage Split](#9-dataset-evaluation-setup--no-leakage-split)**
- **10. [Experimental Results & Graphs Explained Simply](#10-experimental-results--graphs-explained-simply)**
  - 10.1 Held-Out Test Split Summary ($n = 62$)
  - 10.2 Key Takeaways (Credibility, Calibration vs. Discrimination, Error Analysis)
- **11. [Real Bugs Found and Fixed During Testing](#11-real-bugs-found-and-fixed-during-testing)**
- **12. [Honest Limitations & Future Work](#12-honest-limitations--future-work)**
- **13. [How to Run & Reproduce the Project](#13-how-to-run--reproduce-the-project)**

---

## 1. Introduction & Problem Statement

### 1.1 Why Manual Verification Fails at Scale
Manually verifying claims requires searching through multiple reliable sources, cross-reading encyclopedias, news archives, and official government portals, and checking whether each detail is supported or contradicted. In everyday life, millions of messages circulate on WhatsApp, Instagram, and social media claiming medical cures, historical "facts," or viral quotes — for example:

- *"Drinking hot water every morning cures diabetes completely. Also, Chandigarh was designed by Le Corbusier."*
- *"ताजमहल दिल्ली में स्थित है और इसे 1950 में बनवाया गया था।"*
- *"The Great Wall of China is visible from space with the naked eye."*

### 1.2 Five Technical Challenges in Automated Fact-Checking
Simply pasting a claim into a standard chatbot without live retrieval fails because of **five core technical challenges**:

1. **Compound "Half-Truth" Messages:**  
   Real-world forwards often mix one accurate fact (*"Chandigarh was designed by Le Corbusier"*) with one false myth (*"drinking hot water cures diabetes"*). A single True/False label breaks on multi-part statements.
2. **Hallucinations Without Citations:**  
   Without Retrieval-Augmented Generation (RAG), LLMs answer from memory and can invent confident claims without linking any reliable source.
3. **The Regional Language Gap (English vs. Hindi & Punjabi):**  
   Rumors circulate heavily in Hindi and Punjabi, while detailed scientific or historical sources are much richer in English. Searching only in one language misses evidence.
4. **Severe Overconfidence ("Confidently Wrong"):**  
   LLMs routinely output `90%`, `95%`, or `100%` confidence even when making mistakes, misleading users unless properly calibrated.
5. **API Rate Limits & Multi-Agent Cost:**  
   Running adversarial supporter/refuter debates on every claim multiplies API calls by 4–5×, quickly exhausting a **100% free API tier** (~10 requests/minute).

---

## 2. Project Title & Requirements Compliance Matrix

### 2.1 Mapping Every Condition (`RAG + LLM + NLI + Information Retrieval`)
This project strictly fulfills the approved specification (**Project Title: *Fact-Checking AI Using RAG***) across every required component:

| Project Requirement | Specification Condition | How TruthLens Fulfills It (Code & Output) |
|---|---|---|
| **Project Title** | *Fact-Checking AI Using RAG* | End-to-end Retrieval-Augmented Generation pipeline (`truthlens/pipeline.py`) that grounds every verdict strictly in retrieved web and encyclopedic evidence. |
| **Problem Addressed** | *Manually verifying claims requires searching through multiple reliable sources* | Automates querying across **Wikipedia** (multilingual) and **DuckDuckGo** (`ddgs`), weighted by a source credibility table (`who.int`, `nih.gov`, `pib.gov.in`, `reuters.com`, `wikipedia.org`, `.gov`, `.edu`). |
| **Objective 1: Claim Identification** | *Automatically identify claims* | `_plan()` extracts `1–4` checkable factual claims from noisy forwards/paragraphs (filtering opinions/questions), splits compound claims into atomic sub-claims, and `extract_from_image()` extracts claims from meme/screenshot images. |
| **Objective 2: Evidence Retrieval** | *Retrieve supporting (and counter) evidence* | `Retriever.search()` (`truthlens/retrieve.py`) performs cross-lingual query generation, ad-spam filtering, dense vector similarity reranking (`paraphrase-multilingual-MiniLM-L12-v2`), and domain diversity capping. |
| **Objective 3: Stance Verification** | *Determine whether claims are supported or contradicted* | `verify()` & `aggregate()` (`truthlens/verify.py`) perform 3-way **NLI** classification (`SUPPORTED` / entailed, `REFUTED` / contradicted, `NOT_ENOUGH_INFO` / neutral) with evidence citations and a deterministic Grounding Guardrail. |
| **Method Pillar: `RAG`** | Retrieval-Augmented Generation | Verifier prompts explicitly forbid parametric memory (*"Judge ONLY from the evidence above"*) and enforce citation backing via `grounding_guard`. |
| **Method Pillar: `LLM`** | Large Language Model | Google Gemini Free Tier (`gemini-3.1-flash-lite`) with rate limiting, `503` failover, and optional OpenAI-compatible fallback (`LLM_FALLBACK=1`). |
| **Method Pillar: `NLI`** | Natural Language Inference | Evidence-to-subclaim stance inference (`"supports"` vs. `"refutes"` per snippet index), 3-label NLI output (`SUPPORTED`, `REFUTED`, `NOT_ENOUGH_INFO`) matching FEVER standards, plus conflict-triggered debate. |
| **Method Pillar: `Information Retrieval`** | Multi-Source IR & Reranking | MediaWiki API + DuckDuckGo search, cross-lingual query expansion, cosine similarity + credibility scoring (`sim + 0.15 * cred`), and top-`6` selection. |

---

## 3. Our Solution: What TruthLens Does

We built **TruthLens** to automate multi-source fact checking cleanly on a **zero-cost stack**:

- **Extracts & decomposes claims** from raw text, WhatsApp forwards, or uploaded images/screenshots.
- **Searches across languages** (generating both English and native-language search queries) on **Wikipedia** and **DuckDuckGo**.
- **Reranks evidence** using dense multilingual semantic similarity plus a domain **Credibility Table** while filtering out search ad spam.
- **Enforces a Grounding Guardrail**: if the model outputs `SUPPORTED` or `REFUTED` without citing an actual retrieved evidence index supporting that stance, Python downgrades it to `NOT_ENOUGH_INFO`.
- **Uses Uncertainty-Triggered Debate**: invokes a 3-agent debate (*Supporter*, *Refuter*, *Judge*) **only** when initial confidence falls below `0.75` or when evidence conflicts — saving API quota on clear claims while deliberating carefully on ambiguous ones.
- **Calibrates probability & exposes Evidence Strength**: applies **Platt Scaling**, displays an **Evidence Strength** score, renders a visual **Evidence Graph**, and produces a copy-ready **WhatsApp correction**.

---

## 4. Technology Stack & Why We Chose Each Tool

Every dependency in [requirements.txt](file:///c:/Users/MSII/TruthLens-Fact-Checker/requirements.txt) is free and open:

| Component | Technology Used | Role in TruthLens |
|---|---|---|
| **LLM & Multimodal OCR** | Google Gemini Free Tier (`gemini-3.1-flash-lite`) | Claim identification/decomposition, meme OCR, NLI stance verification, and multi-agent debate. |
| **Encyclopedic IR** | Wikipedia MediaWiki API | Fast, key-free retrieval across English, Hindi, and Punjabi Wikipedia (`credibility = 0.80`). |
| **Open Web IR** | DuckDuckGo (`ddgs`) | Live web snippets for breaking news, health myths, and non-Wikipedia topics without paid search APIs. |
| **Dense Retrieval / NLI Ranking** | `sentence-transformers` (`paraphrase-multilingual-MiniLM-L12-v2`) | Matches Hindi/Punjabi claims directly against English evidence; automatically falls back to lexical similarity if absent. |
| **Persistence Cache** | SQLite (`.cache/truthlens.sqlite`) | Caches every LLM and retrieval call by SHA-256 hash so repeat checks and resumed runs consume zero quota. |
| **Visualization** | Graphviz (`st.graphviz_chart`) | Renders the Claim $\rightarrow$ Sub-claims $\leftarrow$ Evidence graph directly in the browser. |
| **Web Interface** | Streamlit + Custom Glassmorphism CSS | Interactive UI with frosted-glass cards, sidebar switches, and a live browser clock. |
| **Testing** | Python `unittest` | **44 offline automated tests** using fake LLMs/retrievers so logic verifies in ~3 seconds. |

---

## 5. Clean Project Folder Structure

We organized the codebase cleanly into dedicated packages and directories:

```text
TruthLens-Fact-Checker/
├── data/                        # Benchmark and evaluation datasets
│   ├── eval.csv                 # 130 claims (120 English FEVER + 6 Hindi + 4 Punjabi)
│   ├── my_claims.csv            # 10 starter Hindi & Punjabi claims
│   ├── mini_multilingual.csv    # 34-claim quick multilingual smoke test
│   └── labelled_dev.jsonl       # Raw FEVER dev source dataset
├── docs/                        # Documentation, reports, and presentation prep
│   ├── TruthLens_Project_Report.pdf  # Complete print-ready PDF project report
│   ├── FULL_PROJECT_REPORT.md   # Complete step-by-step report (source markdown)
│   ├── REPORT.md                # Concise academic research summary
│   ├── VIVA_QA.md               # 26 oral defense questions & defensible answers
│   └── PRESENTATION_OUTLINE.md  # 12-slide presentation deck outline
├── frontend/                    # Streamlit web application & visual styling
│   ├── app.py                   # Main Streamlit web interface
│   ├── theme.py                 # Frosted-glass CSS, verdict cards, evidence strength, live clock
│   └── assets/                  # Brand logo (logo.svg) & browser icon (favicon.png)
├── results/                     # Saved experiment logs, calibration & figures
│   ├── summary.md               # Quantitative comparison table across variants
│   ├── full.csv                 # 62 test-split predictions for 'full'
│   ├── no_credibility.csv       # 62 test-split predictions for 'no_credibility'
│   ├── calibration.json         # Learned Platt scaling parameters (a, b, abstain_below)
│   ├── risk_coverage_full.csv   # Tie-block selective accuracy curve points
│   ├── error_analysis.md        # Detailed review of all 19 errors on 'full'
│   └── figures/                 # UI screenshots + matplotlib evaluation charts
├── scripts/
│   └── convert_fever.py         # Converts FEVER JSONL into balanced CSV format
├── tests/
│   └── test_offline.py          # 44 offline automated unit tests
├── truthlens/                   # Core Python RAG + NLI verification package
│   ├── config.py                # Ablation switches, timeouts & domain credibility table
│   ├── models.py                # Dataclasses: Evidence, SubResult, PlannedClaim, Result
│   ├── cache.py                 # Thread-safe SQLite disk cache
│   ├── llm.py                   # Gemini wrapper, rate limiter, 503 failover & OpenAI-compatible fallback
│   ├── retrieve.py              # Wikipedia + DuckDuckGo retrieval, ad filter & reranking
│   ├── verify.py                # NLI verification, Grounding Guard, debate & logic aggregation
│   ├── metrics.py               # Accuracy, Macro-F1, ECE, AUROC, Brier, McNemar & Platt scaling
│   ├── graph.py                 # Graphviz DOT evidence graph builder
│   ├── pipeline.py              # End-to-end pipeline orchestrator
│   └── __main__.py              # CLI interface (`python -m truthlens "..."`)
├── evaluate.py                  # Automated benchmark evaluation & calibration fitter
├── README.md                    # Quickstart guide
└── requirements.txt             # Minimal Python dependencies
```

---

## 6. System Architecture — Step-by-Step Pipeline Walkthrough

### 6.1 End-to-End 8-Stage Pipeline Flow

```
Input (Text / WhatsApp Forward / Meme Screenshot)
   │
   ▼
[1. Input Guard & OCR]         ──► Rejects empty text, trims >2,000 chars, or reads image via Gemini Vision
   │
   ▼
[2. Plan & Polarity Guard]     ──► Identifies claims, splits 1–4 atomic sub-claims, keeps negations intact,
   │                               generates English + Native search queries
   ▼
[3. Cross-Lingual Retrieval]   ──► Searches Wikipedia (en + native) & DuckDuckGo (filters ad links)
   │
   ▼
[4. Credibility + Dense Rerank]──► Score = cosine_similarity + 0.15 * credibility; max 3/domain, top 6 kept
   │
   ▼
[5. NLI Verify & Grounding]    ──► Determines SUPPORTED / REFUTED / NEI per sub-claim with citations;
   │                               downgrades uncited verdicts to NOT_ENOUGH_INFO
   ▼
[6. Uncertainty Debate]        ──► Fires ONLY if confidence < 0.75 OR evidence conflicts:
   │                               Supporter vs. Refuter arguments ──► Judge re-verifies
   ▼
[7. Formal Logic Roll-Up]      ──► Any REFUTED -> REFUTED; All SUPPORTED -> SUPPORTED; Else -> NEI
   │
   ▼
[8. Calibration & Output]      ──► Platt calibration + Evidence Strength + Graphviz DAG + WhatsApp summary
```

### 6.2 Module-by-Module Explanation (Claim ID $\rightarrow$ IR $\rightarrow$ NLI $\rightarrow$ Calibration)

1. **Input Guard & Image OCR ([frontend/app.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/frontend/app.py), [truthlens/pipeline.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/pipeline.py)):**  
   - Blank or whitespace-only inputs are caught immediately with a friendly warning. Inputs longer than `2,000` characters are trimmed cleanly with an alert so long forwards never overflow prompts.
   - Image uploads go through `extract_from_image()`, prompting Gemini Vision to transcribe all text and factual claims verbatim before passing them to the verification pipeline.

2. **Claim Identification, Decomposition & Polarity Guard ([truthlens/pipeline.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/pipeline.py)):**  
   - `_plan()` detects the language code (`en`, `hi`, `pa`, etc.), extracts atomic checkable sub-claims, and builds up to 2 English queries (`queries_en`) plus 2 native queries (`queries_orig`).
   - **Polarity Guard (`_has_negation()`):** Early live testing showed that LLM planners sometimes strip negative words when simplifying claims (turning *"Pythagoras wasn't a philosopher"* into *"Pythagoras was a philosopher"*). Our explicit prompt rule and deterministic Python polarity guard ensure negative sentences preserve exact meaning and polarity.

3. **Cross-Lingual Information Retrieval & Ad Filtering ([truthlens/retrieve.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/retrieve.py)):**  
   - Queries Wikipedia (fetching up to 2,200 characters per article via `exchars=2500` across top 4 hits) in both English and the native language, plus DuckDuckGo (`max_results=8`).
   - Filters out paid ad/redirect links (`bing.com/aclick`, `googleadservices.com`, `doubleclick.net`) so search ad spam cannot pollute retrieved context.

4. **Dense Semantic + Credibility Reranking ([truthlens/retrieve.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/retrieve.py), [truthlens/config.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/config.py)):**  
   - Each passage receives a domain credibility score (`1.00` for `who.int`, `nih.gov`, `pib.gov.in`, `.gov.in`; `0.90–0.95` for `reuters.com`, `apnews.com`, `nature.com`; `0.80–0.85` for `wikipedia.org`, `bbc.com`, `altnews.in`, `boomlive.in`; `0.50` default).
   - Final ranking computes `score = similarity + 0.15 * credibility`, enforces `max_per_domain = 3` so one website cannot monopolize evidence, and returns the top `6` passages. Local embeddings load with `local_files_only=True` first to avoid unnecessary network hangs.

5. **Grounded NLI Verification ([truthlens/verify.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/verify.py)):**  
   - Evaluates Natural Language Inference between retrieved passages and each sub-claim (`SUPPORTED` = entailed, `REFUTED` = contradicted, `NOT_ENOUGH_INFO` = neutral), citing exact snippet indices (`stances`) and grading confidence using a 4-tier rubric (`0.15–0.99`).
   - `parse_verification()` enforces the **Grounding Guard**: any `SUPPORTED` or `REFUTED` verdict that fails to cite a matching `"supports"` or `"refutes"` evidence index is downgraded to `NOT_ENOUGH_INFO`.

6. **Uncertainty-Triggered Multi-Agent Debate ([truthlens/verify.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/verify.py)):**  
   - `needs_debate()` triggers debate only when `conf < 0.75` or when `"supports"` and `"refutes"` both appear among citations.
   - Only when triggered do `advocate("supporter")` and `advocate("refuter")` argue their sides strictly from the numbered snippets, followed by a `judge` re-verification.

7. **Deterministic Aggregation & Platt Calibration ([truthlens/verify.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/verify.py), [truthlens/metrics.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/metrics.py)):**  
   - `aggregate()` combines sub-claims deterministically: any `REFUTED` $\rightarrow$ `REFUTED`; all `SUPPORTED` $\rightarrow$ `SUPPORTED`; else `NOT_ENOUGH_INFO`.
   - Platt scaling $\hat{p} = \sigma(as + b)$ calibrates raw confidence using parameters learned on the dev split, while an optional **Abstention guard** lets users withhold uncertain verdicts.

---

## 7. Live Application Walkthrough (With UI Screenshots)

Below are actual screenshots captured from the live Streamlit app running at `http://localhost:8501`.

### 7.1 Landing Page & Method Controls
The home view features a frosted-glass sidebar with navigation tabs (*Check a claim*, *From an image*, *How it works*), live toggle switches for every research feature (including **Platt calibration** and **Abstention guard**), a live browser clock in the top-right corner, and four one-click example tiles (*English myth*, *हिन्दी*, *ਪੰਜਾਬੀ*, and *WhatsApp forward*):

![TruthLens Landing Page](../results/figures/ui_home.png)
*Figure 1: TruthLens landing page showing the frosted-glass interface, live corner clock, example tiles, and sidebar ablation controls.*

### 7.2 Live Verdict Card, Calibrated Confidence & Evidence Strength
Clicking **English myth** (`"The Great Wall of China is visible from space with the naked eye."`) and pressing **Check claim** runs the full pipeline. Because Wikipedia mentions *artificial structures* while NASA and multiple articles explicitly refute naked-eye visibility, TruthLens triggers **Debate** (`Gemini calls: 4`) and produces a clear **Refuted** verdict:

![TruthLens Live Result Card](../results/figures/ui_result.png)
*Figure 2: Live verdict card displaying calibrated confidence (`68%`), raw model confidence (`95%`), Evidence strength (`64%`), debate status, explanation, and a copy-ready correction.*

### 7.3 Interactive Graphviz Evidence Graph & Audit Trail
Scrolling down reveals the **Evidence graph** built with Graphviz (`truthlens/graph.py`) alongside expandable audit panels (*Sub-claims*, *Debate*, and *All retrieved evidence*). Notice how the graph clearly shows Wikipedia (`credibility 0.80`) supporting the weaker sub-claim (`visible from space`) while NASA (`credibility 0.95`) and web sources refute the exact claim (`visible with the naked eye`), rolling up cleanly to **REFUTED**:

![TruthLens Evidence Graph](../results/figures/ui_evidence_graph.png)
*Figure 3: Visual Evidence Graph tracing sources, credibility scores, sub-claim verdicts, and final verdict aggregation.*

---

## 8. Engineering for Free-Tier Reliability

Because free-tier APIs enforce strict limits (~10 RPM and daily caps), we built four layers of protection in [truthlens/llm.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/llm.py) and [truthlens/cache.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/cache.py):

1. **SHA-256 Disk Cache:** Every LLM call (`provider, model, kind, prompt, image`) and retrieval query is stored in `.cache/truthlens.sqlite`, making repeated runs instantaneous and zero-cost.
2. **Client-Side Rate Limiter:** Waits `min_gap = 6.5` seconds between network calls to stay comfortably below ~10 requests/minute.
3. **Resilient Retries & `503` Failover:** Uses a `45s` HTTP client timeout so hung sockets cannot freeze the UI, immediately switches to `FALLBACK_MODELS` (`gemini-3.5-flash-lite`) on `503 UNAVAILABLE` spikes, and cleanly raises `QuotaExhausted` when daily caps hit.
4. **Optional OpenAI-Compatible Fallback (`LLM_FALLBACK=1`):** Supports Groq, Cerebras, OpenRouter, or local Ollama when `OPENAI_BASE_URL` and `OPENAI_MODEL` are explicitly set. Fallback results skip Gemini's Platt calibrator, display an explicit *"Answered by fallback model, uncalibrated"* badge in the UI, isolate their cache keys by provider/model, and automatically re-try Gemini after 30 minutes.

---

## 9. Dataset, Evaluation Setup & No-Leakage Split

1. **Dataset ([data/eval.csv](file:///c:/Users/MSII/TruthLens-Fact-Checker/data/eval.csv) — 130 Claims):**
   - **120 English claims** sampled evenly from FEVER's `labelled_dev.jsonl` (`40 SUPPORTED`, `40 REFUTED`, `40 NOT_ENOUGH_INFO`) via [scripts/convert_fever.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/scripts/convert_fever.py).
   - **10 regional starter examples** from [data/my_claims.csv](file:///c:/Users/MSII/TruthLens-Fact-Checker/data/my_claims.csv) (**6 Hindi**, **4 Punjabi**; unverified starter examples).
2. **Deterministic MD5 Dev/Test Partitioning ([evaluate.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/evaluate.py)):**
   - Every claim is split using `int(md5(claim), 16) % 2`:
     - **Dev Split (`68` claims):** Used exclusively to fit Platt scaling parameters and threshold (`--fit-calibration --target-acc 0.75`).
     - **Test Split (`62` claims):** Held out separately (`57` English, `4` Hindi, `1` Punjabi).

---

## 10. Experimental Results & Graphs Explained Simply

*(The benchmark metrics below reflect the frozen evaluation logged in [results/summary.md](file:///c:/Users/MSII/TruthLens-Fact-Checker/results/summary.md) and [results/calibration.json](file:///c:/Users/MSII/TruthLens-Fact-Checker/results/calibration.json), captured prior to the latest planner-negation and prompt updates.)*

### 10.1 Held-Out Test Split Summary ($n = 62$)

| Variant | N | Accuracy (95% CI) | Binary Acc (S/R Only) | Macro-F1 | Rec (Sup / Ref / NEI) | ECE (Raw $\rightarrow$ Cal) | AUROC | Brier (Cal / Base) | McNemar vs Full | Coverage | Selective Acc | Avg Calls | Debate Rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **`full`** | 62 | **69.4%** [57.9%, 80.8%] | **66.7%** | **0.694** | 73.9% / 57.9% / 75.0% | 0.297 $\rightarrow$ **0.003** | **0.693** | 0.210 / 0.213 | — | 69% | **81.4%** | 2.29 | 10% |
| **`no_credibility`** | 62 | **61.3%** [49.2%, 73.4%] | 57.1% | 0.616 | 60.9% / 52.6% / 70.0% | 0.278 $\rightarrow$ 0.013 | 0.687 | 0.239 / 0.237 | b=8, c=3 | 68% | 76.2% | 2.34 | 11% |

![Variant Comparison](../results/figures/variants_comparison.png)
*Figure 4: Test accuracy (with 95% confidence intervals) and Macro-F1 across completed variants.*

### 10.2 Key Takeaways (Credibility, Calibration vs. Discrimination, Error Analysis)

1. **Credibility Weighting (`full` vs `no_credibility`):**  
   `full` scored **69.4%** (43/62) vs **61.3%** (38/62) without credibility priors (McNemar discordant counts $b=8, c=3$, exact $p \approx 0.227$). Because $n=62$ gives a $\pm 11.5\%$ margin of error, the confidence intervals overlap, making the 8.1-point improvement promising directionally but not yet statistically significant.
2. **Why Platt Calibration Reduced Error from `29.7%` to `0.3%` — And Why Numbers Clustered Near `67–69%`:**  
   - Raw Gemini outputs clustered around `0.90–1.00`, creating a huge **29.7% Expected Calibration Error (ECE)**.
   - Fitting Platt parameters on dev ($\hat{a} = 0.802, \hat{b} = 0.005$) compressed `0.90–1.00` down to **`67%–69%`**, cutting test ECE to **0.003 (0.3%)**!
   - **Important insight:** Platt scaling fixed *reliability* (matching the percentage to empirical accuracy), **not** *discrimination* (ranking right vs. wrong predictions). Calibrated Brier score (**0.210**) nearly matched a constant baseline (**0.213**), and raw AUROC was **0.693**.
   - With dev-chosen cutoff $\tau = 0.691$ (`--target-acc 0.75`), selective classification lifted accuracy to **81.4%** on the `69%` answered claims (note: the test risk-coverage curve had already been observed in earlier exploration). Because leaving $\tau = 0.691$ always-on in the interactive web app abstained on `<100%` raw claims, we made **Abstention guard** a sidebar toggle (OFF by default) and added **Evidence strength**.

![Reliability Diagram](../results/figures/reliability_diagram.png)
*Figure 5: Reliability diagram showing how Platt scaling eliminates raw Gemini overconfidence.*

![Risk-Coverage Step Curve](../results/figures/risk_coverage_curve.png)
*Figure 6: Risk-coverage step curve plotted strictly at the end of each confidence tie block.*

3. **Error Analysis Findings ([results/error_analysis.md](file:///c:/Users/MSII/TruthLens-Fact-Checker/results/error_analysis.md)):**  
   Reviewing all 19 errors in `results/full.csv` revealed:
   - **FEVER Closed-World Mismatch:** FEVER labeled claims `NOT_ENOUGH_INFO` if a 2017 Wikipedia intro omitted a detail. Searching the live web uncovered real facts (e.g., finding Edgar Wright's April 18 birth date to refute *"Edgar Wright is a Gemini"*), causing FEVER's frozen ground truth to penalize truthful live answers.
   - **Short Snippets / Grounding Guard:** Truncated search snippets triggered conservative `NOT_ENOUGH_INFO` downgrades.
   - **Negation Flipping:** 3 test errors (*"Pythagoras wasn't a philosopher"*, *"Republic of Macedonia is far from the Balkan Peninsula"*, *"American Library Association is anything except a library association"*) stemmed from negation handling — fixed in Section 11.
4. **Pending Ablations (`monolingual` & `no_debate`):**  
   `monolingual` and `no_debate` remain **not yet tested** on the full test split due to daily quota caps (`no_debate` reached claim 56/62). As preliminary observations, `full` answered all 5 regional test examples correctly and invoked debate on `10%` of test claims (e.g., row 24 *"Middle-earth was created by a Canadian writer"*, correctly refuted in 5 calls).

---

## 11. Real Bugs Found and Fixed During Testing

During end-to-end live verification and UI inspection, we uncovered and fixed several subtle bugs (all protected by new regression tests in [tests/test_offline.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/tests/test_offline.py)):

1. **Planner Negation Stripping ([truthlens/pipeline.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/pipeline.py)):** Fixed the planner rewriting negative claims into positive sub-claims by adding explicit polarity rules plus a deterministic `_has_negation()` guard. Live re-tests confirmed *"Pythagoras wasn't a philosopher."* and *"The Republic of Macedonia is far from the Balkan Peninsula."* flipped from `SUPPORTED` to **`REFUTED`**.
2. **List-Wrapped JSON Responses Discarded ([truthlens/verify.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/verify.py), [truthlens/pipeline.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/pipeline.py)):** Gemini occasionally wraps JSON inside a 1-element list (`[{"subclaims": ...}]`). Added `_as_dict()` unwrapping so valid verdicts are never silently dropped to `0% NOT_ENOUGH_INFO`.
3. **Dark-Mode Text Contrast Bug ([frontend/theme.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/frontend/theme.py)):** Forced crisp dark ink (`#2b2730`) across sidebar controls, select boxes, and code blocks so light frosted-glass surfaces stay sharp even when browser dark mode is enabled.
4. **Unexpected Abstentions & Calibrated vs. Raw Clarity ([frontend/app.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/frontend/app.py), [frontend/theme.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/frontend/theme.py)):** Added the **Abstention guard** toggle (default OFF in interactive mode), added per-claim **Evidence strength**, fixed `Result.calibrated` when calibration is toggled OFF, and restricted fallback badges strictly to non-Gemini providers.
5. **Ad Spam Filtering, Richer Wiki Context & `503` Recovery ([truthlens/retrieve.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/retrieve.py), [truthlens/llm.py](file:///c:/Users/MSII/TruthLens-Fact-Checker/truthlens/llm.py)):** Blocked Bing/Google ad URLs, expanded Wikipedia extracts to `2,200` chars (`exchars=2500`), added a `45s` HTTP timeout, enabled immediate `503` failover to `FALLBACK_MODELS`, and replaced deprecated `st.components.v1.html` with `st.iframe`.

---

## 12. Honest Limitations & Future Work

1. **FEVER vs. Live Web Differences:** FEVER penalizes true open-web discoveries that weren't present in 2017 Wikipedia intros. Evaluating on open-web benchmarks like **AVeriTeC** would give a cleaner real-world signal.
2. **Small Unverified Regional Corpus:** `data/my_claims.csv` only contains 10 starter Hindi/Punjabi claims (5 in test). Expanding this to `50–100` verified regional fact-checks (e.g., from AltNews, BoomLive, Vishvas News) is needed to evaluate cross-lingual gains rigorously.
3. **Remaining Ablations:** Completing `monolingual` and `no_debate` on the test split (and re-evaluating `full` after our latest pipeline/prompt improvements) will finalize [results/summary.md](file:///c:/Users/MSII/TruthLens-Fact-Checker/results/summary.md).
4. **Human-in-the-Loop Design:** No automated LLM fact-checker is 100% infallible; TruthLens is built to assist human verification by surfacing clickable sources and visual reasoning trails.

---

## 13. How to Run & Reproduce the Project

### 1. Environment Setup
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env            # Add your free GEMINI_API_KEY
```

### 2. Run All 44 Offline Tests
```bash
python -m unittest discover -s tests -v
```

### 3. Launch the Frosted-Glass Web App
```bash
streamlit run frontend/app.py
```

### 4. Verify Claims from the Command Line (CLI)
```bash
python -m truthlens "The Earth orbits the Sun."
```

### 5. Run Evaluation & Calibration Fitting
```bash
# Convert FEVER dev JSONL to balanced CSV
python scripts/convert_fever.py data/labelled_dev.jsonl data/eval.csv --per-label 40

# Fit Platt calibration on DEV split only
python evaluate.py data/eval.csv --split dev --fit-calibration --target-acc 0.75

# Evaluate on held-out TEST split
python evaluate.py data/eval.csv --split test --variants full,no_credibility,no_debate,monolingual
```
