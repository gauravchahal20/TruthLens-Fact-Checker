# TruthLens: Presentation Slide Deck Outline

**Title:** TruthLens: Multilingual Fact-Checking with Calibrated, Cost-Aware Verification  
**Presenters:** Gaurav Chahal (`CO24321`) & Divesh Thakur (`CO24319`)  
**Academic Context:** Final Research Project / Capstone Defense  
**Stack:** 100% Free-Tier Architecture (Google Gemini 3.1 Flash Lite, Wikipedia API, DuckDuckGo, Sentence-Transformers, Streamlit, SQLite)  

---

### Slide 1: Title & Overview
- **Header:** TruthLens: Multilingual Fact-Checking with Calibrated, Cost-Aware Verification
- **Subtitle:** An Agentic RAG System for Compound, Multilingual Misinformation under Zero-Cost API Constraints
- **Presenters:** Gaurav Chahal (`CO24321`) & Divesh Thakur (`CO24319`)
- **Key Highlights:**
  - Automated fact-checking in English, Hindi, and Punjabi
  - Claim decomposition & formal logic aggregation
  - Uncertainty-triggered Multi-Agent Debate
  - Post-hoc Platt Calibration (reducing test ECE from 0.297 to 0.003; lifting selective accuracy to 81.4% at 69% coverage)
  - Production-grade resilience under strict free-tier rate limits
- **Speaker Notes:**
  > "Good morning, members of the committee. We are Gaurav Chahal and Divesh Thakur, and today we are presenting TruthLens, an agentic fact-checking system designed to verify compound, multilingual rumors—specifically targeting digital misinformation in multilingual environments like India. This entire system was engineered to run on a 100% free-tier software stack without compromising scientific rigor or system reliability."

---

### Slide 2: The Real-World Misinformation Problem
- **Header:** Challenges in Modern Digital Misinformation
- **Key Challenges:**
  1. **Regional Language Asymmetry:** High-volume rumor circulation in Hindi and Punjabi, but factual web evidence is disproportionately written in English.
  2. **Compound "Half-Truths":** Viral WhatsApp forwards combine true statistics with fabricated falsehoods, rendering atomic binary classifiers ineffective.
  3. **The API Cost Barrier:** Modern multi-agent deliberation systems require dozens of LLM calls per claim, immediately exhausting academic budgets and free-tier rate limits.
  4. **The Overconfidence Trap:** Uncalibrated LLMs make assertive, wrong claims with 90%+ verbalized confidence without verifiable citations.
- **Speaker Notes:**
  > "Fact-checking in the real world is drastically different from standard academic benchmarks. In India, rumors spread on WhatsApp containing multiple clauses—half true, half false. Searching only in regional languages often fails because authoritative medical or scientific data lives in English. Furthermore, academic researchers rarely have thousands of dollars for API calls. If we run unconditional multi-agent debate on every claim, free-tier quotas die within minutes."

---

### Slide 3: Research Questions & Project Positioning
- **Header:** Research Objectives & Positioning
- **Research Questions:**
  - **RQ1 (Credibility Priors):** Does weighting evidence by publisher credibility improve stance verification accuracy?
  - **RQ2 (Cross-Lingual Retrieval):** Does expanding Hindi/Punjabi claims into English search queries improve evidence retrieval over monolingual baselines?
  - **RQ3 (Cost-Aware Debate):** Can uncertainty-triggered debate match the accuracy of unconditional debate while saving the majority of LLM API calls?
  - **RQ4 (Calibration):** Can post-hoc Platt scaling reliably correct LLM overconfidence and enable principled abstention?
- **Scientific Positioning:**
  - Novel synthesis: Integrating decomposition logic, cross-lingual retrieval, domain credibility priors, uncertainty-triggered debate, and Platt calibration into a unified zero-cost architecture.
- **Speaker Notes:**
  > "Rather than claiming to invent individual components like debate or calibration, our contribution is their novel combination and cost-aware engineering. We set out to answer four specific research questions regarding credibility weighting, cross-lingual search, selective debate, and post-hoc calibration."

---

### Slide 4: System Architecture
- **Header:** End-to-End TruthLens Pipeline
- **Pipeline Stages:**
  1. **Input & OCR:** Text, URL, or image upload (Gemini multimodal extraction).
  2. **Planning & Decomposition:** Splits claim into 1–4 atomic propositions + multilingual queries (`truthlens/planner.py`).
  3. **Dual-Source Retrieval:** Concurrent queries across Wikipedia API + DuckDuckGo (`truthlens/retrieve.py`).
  4. **Dense & Credibility Reranking:** Multilingual Sentence-Transformers cosine similarity ($0.7$) + Credibility Priors ($0.3$) (`truthlens/config.py`).
  5. **Stance Verification & Grounding Guard:** Stance classification with automatic citation check (`truthlens/verify.py`).
  6. **Uncertainty-Triggered Debate:** Supporter, Refuter, and Judge agents activated *only* when confidence $< 0.75$ or stances conflict.
  7. **Aggregation Logic:** Formal logic roll-up across sub-claims (`truthlens/pipeline.py`).
  8. **Platt Calibration:** Sigmoidal probability re-mapping and confidence gating (`truthlens/metrics.py`).
- **Speaker Notes:**
  > "Here is our 8-stage architecture. When a claim enters, it is decomposed into atomic sub-claims. We search both native Wikipedia and DuckDuckGo in English and the source language. Candidate passages are reranked using dense embeddings combined with explicit domain credibility priors. Crucially, before final output, our Grounding Guard prevents hallucination, and Platt scaling adjusts the model's confidence."

---

### Slide 5: Core Technical Innovations
- **Header:** Key Architectural Guardrails & Mechanisms
- **1. Grounding Guardrail (`truthlens/verify.py`):**
  - Problem: LLMs hallucinate stances from parametric memory without reading evidence.
  - Fix: If stance is `SUPPORTED` or `REFUTED` but lacks valid evidence snippet citations, automatically downgrade to `NOT_ENOUGH_INFO` ($c \le 0.50$).
- **2. Uncertainty-Triggered Debate (`truthlens/verify.py`):**
  - Unconditional debate burns 4–6 calls per claim.
  - TruthLens debates dynamically: invoked on only **12.9% of claims** (8/62 in test set).
  - Keeps average API consumption to **2.39 calls per claim**.
- **3. Formal Logic Aggregation (`truthlens/pipeline.py`):**
  - $\exists \text{ Refuted} \implies \text{REFUTED}$; $\forall \text{ Supported} \implies \text{SUPPORTED}$; Weakest link confidence: $c_{\text{raw}} = \min(c_i)$.
- **Speaker Notes:**
  > "Three technical mechanisms protect system reliability. First, the Grounding Guard: if the model declares a claim false but cannot cite an exact snippet index, the verdict is stripped and downgraded to NOT_ENOUGH_INFO. Second, uncertainty-triggered debate: we only summon adversary agents when confidence is below 0.75 or evidence is contradictory. This cut our API footprint drastically while preserving reasoning power."

---

### Slide 6: Zero-Cost Engineering & Production Resilience
- **Header:** Engineering for Free-Tier Survival
- **Architectural Safeguards:**
  - **Token Bucket Rate Limiter (`truthlens/llm.py`):** Enforces $< 10$ requests per minute to stay under Gemini free-tier caps.
  - **SHA-256 SQLite Disk Cache (`truthlens/cache.py`):** Hashes `(provider, model, kind, prompt)`; cached 1,078 requests during testing, enabling instantaneous re-runs at 0 cost.
  - **OpenAI-Compatible Fallback (`LLM_FALLBACK=1`):** Retries quota-exhausted requests on Groq/Cerebras/Ollama; automatically probes Gemini after a 30-minute cooldown.
  - **Defensive Error Handling:** Friendly UI notifications for empty input, auto-trimming inputs $> 2,000$ chars, clean catch for network dropouts.
- **Speaker Notes:**
  > "To build a robust research prototype on free infrastructure, software engineering must be defensive. We implemented a client-side token bucket rate limiter, exponential backoff on HTTP 429, and a SHA-256 keyed SQLite persistent cache. We also built an isolated fallback provider with a 30-minute cooldown that skips calibration to prevent distribution mismatch."

---

### Slide 7: UI & User Experience: The Frosted-Glass Interface
- **Header:** Explainability & Actionable Output
- **Interface Features (`frontend/app.py` & `frontend/theme.py`):**
  - **Modern Pastel Frosted-Glass Design:** Premium CSS glassmorphism, responsive sidebar, gradient example claim cards.
  - **Verdict Card & Confidence Ring:** Color-coded verdict with calibrated confidence percentage.
  - **Interactive Evidence Graph (`truthlens/graph.py`):** Visual Graphviz DAG tracing root claim $\to$ sub-claims $\to$ cited source domains.
  - **One-Click WhatsApp Counter-Forward:** Pre-formatted, emoji-tagged factual summary with primary source links ready to forward back into family group chats.
- **Speaker Notes:**
  > "A fact-checker is useless if non-technical users cannot understand or share its results. Our Streamlit UI presents a frosted-glass visual layout. When a verdict is rendered, the user sees an interactive evidence graph tracing exactly why a sub-claim was accepted or refuted, and can click one button to copy a pre-formatted counter-message directly into WhatsApp."

---

### Slide 8: Experimental Setup & Deterministic Split
- **Header:** Experimental Protocol & Benchmark Design
- **Dataset Composition (`data/eval.csv` — 130 Claims):**
  - **120 English Claims:** Sampled from the FEVER dev set (`shared_task_dev.jsonl`) via `scripts/convert_fever.py` (balanced: 40 Supported, 40 Refuted, 40 NEI).
  - **10 Regional Claims:** Starter set of 6 Hindi and 4 Punjabi claims from `data/my_claims.csv`.
- **Deterministic Content-Based Split:**
  - MD5 hash of claim text modulo 2:
    - **Dev Split (68 claims):** 63 English, 2 Hindi, 3 Punjabi (used for tuning & calibration fitting).
    - **Test Split (62 claims):** 57 English, 4 Hindi, 1 Punjabi (strictly held out).
- **Zero Leakage:** Calibration parameters and prompt templates frozen prior to test evaluation.
- **Speaker Notes:**
  > "To ensure rigorous evaluation, we sampled 120 balanced claims from FEVER and added 10 regional Hindi and Punjabi claims. We split the data deterministically using an MD5 hash of the claim text. 68 claims were used exclusively on the dev set to fit calibration parameters; 62 claims were strictly held out for final evaluation, guaranteeing zero data leakage."

---

### Slide 9: Experimental Results & Ablation Analysis
- **Header:** Quantitative Test Set Performance ($n = 62$)
- **Evaluation Table (`results/summary.md`):**
  | Variant | N | Accuracy (95% CI) | Bin-Acc (S/R) | Macro-F1 | ECE (Raw) | ECE (Cal) | AUROC | Brier (Cal/Base) | Coverage | Sel. Acc | Avg Calls | Debate Rate |
  |---|---|---|---|---|---|---|---|---|---|---|---|---|
  | **full (test)** | 62 | **69.4%** [57.9%, 80.8%] | **66.7%** | **0.694** | 0.297 | **0.003** | **0.693** | 0.210 / 0.213 | 69% | **81.4%** | 2.29 | 10% |
  | **no_credibility** | 62 | **61.3%** [49.2%, 73.4%] | 57.1% | 0.616 | 0.278 | 0.013 | 0.687 | 0.239 / 0.237 | 68% | 76.2% | 2.34 | 11% |
- **Statistical Significance Discussion:**
  - On $n = 62$ ($43/62$ correct for `full` vs $38/62$ for `no_credibility`), McNemar discordant counts are $b=8, c=3$ ($p \approx 0.227$).
  - Confidence intervals overlap substantially ($\pm 11.5\%$ margin of error), so the directional 8.1-point gain is not statistically significant at $\alpha = 0.05$.
- **Ablation Quota Note:** `no_debate` and `monolingual` hit the Gemini free-tier daily cap at claim 56/62 and remain not yet tested.
- **Speaker Notes:**
  > "Here are our empirical results on the held-out test set. The full pipeline achieved 69.4% accuracy (43 out of 62) compared to 61.3% without credibility weighting (McNemar b=8, c=3, p=0.227). With n=62, our confidence intervals overlap, so differences are within sampling variation. Also, when our daily API quota was reached during the no_debate ablation, we cleanly halted execution rather than guessing numbers."

---

### Slide 10: Calibration & Uncertainty Modeling
- **Header:** Reliability vs. Discrimination with Platt Scaling
- **The Empirical Challenge:**
  - Raw Gemini self-reported confidence had an **ECE of 0.297 (29.7%)**.
  - The model regularly claimed 90–100% confidence on incorrect assertions.
- **The Solution: Platt Logistic Scaling:**
  - Learned parameters on Dev ($n=68$, `--target-acc 0.75`): $\hat{a} = 0.802, \hat{b} = 0.005, \tau = 0.691$.
  - Slashed Test Set ECE from **0.297 down to 0.003 (0.3%)**!
- **Selective Classification & Brier Findings:**
  - Abstaining below $\tau = 0.691$ gave **81.4% selective accuracy at 69% coverage**.
  - However, calibrated Brier score (`0.210`) matched the constant baseline (`0.213`) with AUROC `0.693`: calibration repaired reliability, not discrimination.
- **Speaker Notes:**
  > "Slide 10 highlights one of our most important analytical findings. Raw LLM confidence is severely overconfident, showing a 29.7% Expected Calibration Error. By applying Platt scaling fitted on dev, we cut test calibration error down to 0.3% and achieved 81.4% selective accuracy at 69% coverage. At the same time, Brier score analysis proves calibration repaired probability reliability without changing underlying ranking discrimination."

---

### Slide 11: Honest Limitations & Threats to Validity
- **Header:** Limitations & Scientific Constraints
- **Key Limitations:**
  1. **Sample Size & Benchmark Bias:** Evaluation on $n=62$ held-out claims provides an 11.5% margin of error; FEVER is Wikipedia-centric and lacks real-world web noise.
  2. **Starter Regional Claims:** The 10 Hindi/Punjabi claims are unverified factual examples; all 5 in the test split passed, but a larger formal corpus is required to substantiate cross-lingual claims.
  3. **Daily Quota Boundaries:** Free-tier rate limits prevented completion of all ablations in a single evaluation window.
  4. **Dynamic Web Drift:** Live search queries on DuckDuckGo can change over time as web pages update.
- **Speaker Notes:**
  > "As researchers, we must be completely transparent about our limitations. Our sample size of 62 yields an 11.5% margin of error, meaning we cannot overclaim minor percentage point differences. Furthermore, while all 5 regional claims in the test split were predicted correctly, they represent simple starter examples. A definitive cross-lingual claim requires hundreds of verified claims."

---

### Slide 12: Conclusion & Future Roadmap
- **Header:** Conclusion & Future Horizons
- **Summary of Contributions:**
  - Built an end-to-end, multilingual agentic fact-checker running 100% on free-tier infrastructure.
  - Implemented uncertainty-triggered debate, cutting unnecessary API calls (firing on only 10% of test claims, avg 2.29 calls/claim).
  - Proven Platt calibration dramatically reduces overconfidence (ECE 0.297 $\to$ 0.003) and lifts selective accuracy to 81.4% at 69% coverage.
- **Future Directions:**
  - Scale evaluation to 1,000+ expert-annotated regional claims across 8 Indian languages.
  - Distill pipeline into an offline 8B quantized Small Language Model (SLM) for edge deployment.
  - Integrate multimodal reverse image search and video transcript alignment.
- **Speaker Notes:**
  > "To conclude: TruthLens demonstrates that reliable, calibrated, multilingual fact-checking is achievable on zero-cost infrastructure using intelligent architectural guardrails. In future work, we plan to partner with fact-checking organizations to build an extensive multilingual corpus and distill these agentic reasoning patterns into offline 8B models. Thank you, and I look forward to your questions."
