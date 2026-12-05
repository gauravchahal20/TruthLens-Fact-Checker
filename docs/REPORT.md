# Fact-Checking AI Using RAG (TruthLens)

**Authors:** Gaurav Chahal (`CO24321`), Divesh Thakur (`CO24319`)  
**Methods:** RAG + LLM + NLI + Information Retrieval  
**Date:** November 2026  
**Stack:** 100% Free Tier (Gemini 3.1 Flash Lite, Wikipedia API, DuckDuckGo `ddgs`, Sentence-Transformers, Streamlit, SQLite)  

---

## 1. Introduction

Online misinformation is increasingly multimodal, multilingual, and distributed through peer-to-peer messaging networks such as WhatsApp and Telegram. In multilingual societies like India, fact-checking systems face several compounding challenges:
1. **Low-Resource Language Sparsity:** Factual evidence in regional languages (Hindi, Punjabi, etc.) on the open web is sparse compared to English, often causing monolingual search systems to return poor evidence.
2. **Compound / Multi-Fact Claims:** Real-world rumors rarely consist of a single atomic assertion. A single WhatsApp forward often mixes accurate facts with health myths or political falsehoods.
3. **Severe Resource & API Budget Constraints:** Modern multi-agent debate pipelines rely on intensive iterative LLM calls, which quickly exhaust API budgets and rate limits on free or low-cost academic tiers (~10–15 requests per minute).
4. **Ungrounded Hallucinations & Overconfidence:** LLMs frequently produce self-assured verdicts without citing verifiable evidence or hallucinate supporting facts.

TruthLens addresses these challenges through a calibrated, cost-aware Agentic Retrieval-Augmented Generation (RAG) architecture. Rather than running multi-agent debates on every query, TruthLens uses uncertainty-triggered debate, claim decomposition, cross-lingual retrieval, source credibility priors, grounding guardrails, and Platt scaling calibration.

---

## 2. Related Work

- **FEVER (Thorne et al., 2018):** Established the benchmark paradigm for claim verification against Wikipedia evidence. However, FEVER claims are synthetic, English-only, and heavily biased toward Wikipedia text structures.
- **AVeriTeC (Schlichtkrull et al., 2023):** Extended fact-checking to real-world web claims requiring complex question answering and multi-source evidence synthesis.
- **Multi-Agent Debate (Liang et al., 2023; Du et al., 2023):** Demonstrated that adversarial debate between LLM agents (e.g., supporter vs. refuter) improves factual reasoning and error detection. However, standard formulations run debate unconditionally, multiplying API calls on every claim.
- **Confidence Calibration & Selective Classification (Guo et al., 2017; Geifman & El-Yaniv, 2017):** Modern neural networks and LLMs are notoriously uncalibrated, exhibiting overconfidence on incorrect predictions. Post-hoc temperature and Platt scaling adjust output confidence probabilities to reflect true empirical accuracy, enabling principled abstention ("I don't know") under uncertainty.

> **Positioning:** Individual techniques such as claim decomposition, multi-agent debate, and Platt scaling exist in prior literature. The contribution of TruthLens is their **novel combination**, the **uncertainty-triggered dynamic allocation of debate** under a strict free-tier budget, and the **systematic empirical evaluation on Hindi and Punjabi claims alongside standard English benchmarks**.

---

## 3. System Architecture & Method

TruthLens is structured as an end-to-end modular pipeline:

```
Input (Text / Image / WhatsApp Forward)
   │
   ▼
[1. Planning & Decomposition] ──► Extracts atomic sub-claims & multilingual search queries
   │
   ▼
[2. Multi-Source Retrieval]   ──► Wikipedia API + DuckDuckGo (English + Native language)
   │
   ▼
[3. Dense & Credibility Rerank]──► Sentence-Transformers cosine similarity + Credibility Priors
   │
   ▼
[4. Verification & Grounding]  ──► Sub-claim stance detection + Grounding Guardrail
   │
   ├── (Confidence < 0.75 OR Stances Conflict) ──► [5. Supporter / Refuter Debate] ──► [Judge]
   │
   ▼
[6. Rule-Based Aggregation]    ──► All supported -> SUPPORTED; Any refuted -> REFUTED; Else NEI
   │
   ▼
[7. Platt Calibration & Abstention] ──► Post-hoc calibrated probability & confidence gating
   │
   ▼
[8. Audit Output]              ──► Result object, WhatsApp share text, Graphviz Evidence Graph
```

### Key Mechanisms:
1. **Claim Decomposition (`truthlens/pipeline.py`):** Splits compound statements into 1–4 atomic claims. Each is verified separately and rolled up via formal logic.
2. **Cross-Lingual Retrieval (`truthlens/retrieve.py`):** For Hindi/Punjabi claims, generates search queries in both the native language and English. English Wikipedia and global sources rescue regional claims where local-language web pages are thin.
3. **Credibility Prior Reranking (`truthlens/config.py`):** Implements an explicit credibility table (`.gov.in`, `who.int`, `reuters.com`, `wikipedia.org` = 0.8–1.0; unverified blogs = 0.5) combined with dense multilingual embeddings (`paraphrase-multilingual-MiniLM-L12-v2`).
4. **Grounding Guard (`truthlens/verify.py`):** If an LLM returns `SUPPORTED` or `REFUTED` but cites no valid evidence item backing that stance, the verdict is automatically downgraded to `NOT_ENOUGH_INFO`.
5. **Uncertainty-Triggered Debate (`truthlens/verify.py`):** Invokes debate calls (supporter, refuter, judge) *only* when the initial assessment confidence is below 0.75 or when evidence sources directly conflict.
6. **Calibration & Abstention (`truthlens/metrics.py`):** Learns Platt scaling parameters $P(Y=1|s) = \frac{1}{1 + \exp(-(as + b))}$ on the development split.
7. **SQLite Persistence Cache (`truthlens/cache.py`):** All LLM generations and retrieval responses are hashed (SHA-256) and saved in `.cache/truthlens.sqlite`, guaranteeing reproducibility and preventing repeated API usage.

---

## 4. Experimental Setup & Dataset

### Dataset Construction
The evaluation dataset was constructed as [data/eval.csv](file:///c:/Users/MSII/TruthLens-Fact-Checker/data/eval.csv) (130 claims total):
- **FEVER Development Set Sample:** 120 balanced English claims (40 `SUPPORTED`, 40 `REFUTED`, 40 `NOT_ENOUGH_INFO`) sampled from FEVER's `shared_task_dev.jsonl` using `scripts/convert_fever.py`.
- **Multilingual Example Claims:** 10 regional claims (6 Hindi, 4 Punjabi) from [data/my_claims.csv](file:///c:/Users/MSII/TruthLens-Fact-Checker/data/my_claims.csv), covering geography, history, and science. Crucially, these are unverified example claims (each marked `"EXAMPLE - verify before use"`) provided as a starter set until the author verifies and replaces them.

### Deterministic Dev / Test Split
To prevent data leakage, claims were partitioned deterministically using the MD5 hash of the claim text modulo 2 (`int(hashlib.md5(claim.encode("utf-8")).hexdigest(), 16) % 2 == 0` for dev):
- **Dev Split (68 claims):** 63 English, 2 Hindi, 3 Punjabi (used exclusively to evaluate baseline behavior and fit calibration parameters).
- **Test Split (62 claims):** 57 English, 4 Hindi, 1 Punjabi (held-out split used exclusively for final evaluation and ablation testing). Exactly 5 of the 10 unverified regional example claims fell into the test split.

---

## 5. Experimental Results

### 5.1 Dev Split Calibration Results
The calibration fitting was executed on the 68 dev claims with `--target-acc 0.75`:
- **Baseline Accuracy:** 67.6% (46/68)
- **Macro-F1:** 0.646
- **Binary Gold Accuracy (S/R only):** 81.2%
- **Average API Calls per Claim:** 2.53 calls
- **Debate Trigger Rate:** 18%
- **Fitted Platt Scaling Parameters:**
  $$\hat{a} = 0.802, \quad \hat{b} = 0.005, \quad \text{abstain\_below} = 0.691$$
  Saved to [results/calibration.json](file:///c:/Users/MSII/TruthLens-Fact-Checker/results/calibration.json).
- **Methodological Transparency:** The threshold $\tau = 0.691$ was chosen on the development split to target 75% selective accuracy. In the interest of full scientific transparency, we disclose that the test set risk-coverage curve had already been observed during earlier exploratory analysis, so this operating point serves as a calibrated validation rather than a blind pre-registered trial.

### 5.2 Held-Out Test Split Results

The evaluation on the held-out test split (62 claims) yielded the following metrics (copied directly from [results/summary.md](file:///c:/Users/MSII/TruthLens-Fact-Checker/results/summary.md)):

| Variant | N | Accuracy (95% CI) | Bin-Acc (S/R) | Macro-F1 | Rec(Sup) | Rec(Ref) | Rec(NEI) | ECE (Raw) | ECE (Cal) | AUROC | Brier (Cal / Base) | McNemar vs Full | Coverage | Selective Acc | Avg Gemini Calls | Debate Rate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **full (test)** | 62 | **69.4%** [57.9%, 80.8%] | **66.7%** | **0.694** | **73.9%** | **57.9%** | **75.0%** | 0.297 | **0.003** | **0.693** | 0.210 / 0.213 | — | 69% | **81.4%** | 2.29 | 10% |
| **no_credibility (test)** | 62 | **61.3%** [49.2%, 73.4%] | 57.1% | 0.616 | 60.9% | 52.6% | 70.0% | 0.278 | 0.013 | 0.687 | 0.239 / 0.237 | b=8, c=3 | 68% | 76.2% | 2.34 | 11% |

![Ablation Comparison](../results/figures/variants_comparison.png)  
*Figure: Test-set accuracy (with 95% confidence intervals) and Macro-F1 across completed variants.*

*Statistical Note:* On a sample size of $n = 62$ ($43/62$ correct for `full`), the 95% confidence interval for accuracy is $[57.9\%, 80.8\%]$ by normal approximation ($[57.0\%, 79.4\%]$ by Wilson score interval). For `no_credibility` ($38/62$ correct), the 95% CI is $[49.2\%, 73.4\%]$. While `full` outperforms `no_credibility` by 8.1 percentage points (McNemar discordant counts: $b=8, c=3$), the confidence intervals overlap substantially and McNemar's exact binomial test yields $p \approx 0.227$. Because the margin of error on $n=62$ is approximately $\pm 11.5\%$, differences of a few claims between variants are not statistically significant at $\alpha = 0.05$.

*Note on Quota & Ablations:* During the test suite evaluation, over 1,078 live requests were executed and cached in `.cache/truthlens.sqlite`. The Google Gemini free-tier daily quota was reached during the `no_debate` ablation run (at claim 56/62). In accordance with the project rules, execution stopped cleanly without retry loops. Consequently, only `full` and `no_credibility` completed the full test split; other ablations (`no_debate`, `monolingual`, etc.) are not yet available.

---

## 6. Analysis of Research Questions

### RQ1: Does credibility-weighted reranking improve accuracy?
- **Finding:** Overall accuracy on the held-out test split is **69.4%** (43/62) for `full` and **61.3%** (38/62) for `no_credibility`, with macro-F1 of 0.694 vs. 0.616 and binary accuracy on SUPPORTED/REFUTED gold claims of 66.7% vs. 57.1%.
- **Explanation:** While `full` correctly classified 5 more claims than `no_credibility` (McNemar discordant counts: $b=8, c=3$), this difference is not statistically significant ($p \approx 0.227$ on McNemar's exact binomial test). With $n = 62$, the 95% confidence intervals ([57.9%, 80.8%] for `full` vs [49.2%, 73.4%] for `no_credibility`) overlap substantially. Furthermore, FEVER claims are derived from English Wikipedia articles where candidate evidence passages share the same baseline credibility rating (0.80), offering limited variance for credibility weighting to act on. While domain credibility helps prioritize trusted news wires and government sources over blogs on open-web rumors, its measurable advantage on standard Wikipedia-centric benchmarks remains within sampling noise for $n=62$.

### RQ2: Does cross-lingual retrieval help Hindi and Punjabi claims?
- **Finding:** **Not yet tested.** The comparative ablation (`monolingual` vs `full`) was not executed before the daily free-tier quota was reached.
- **Preliminary Observation:** In the `full (test)` run, cross-lingual retrieval was active for the 5 regional claims that fell into the test split. All 5 were predicted correctly:
  - `[hi] ताजमहल आगरा में स्थित है।` (Gold: `SUPPORTED`, Pred: `SUPPORTED`)
  - `[hi] सूर्य एक तारा है।` (Gold: `SUPPORTED`, Pred: `SUPPORTED`)
  - `[hi] माउंट एवरेस्ट अफ्रीका में स्थित है।` (Gold: `REFUTED`, Pred: `REFUTED`)
  - `[hi] चंद्रमा पृथ्वी से बड़ा है।` (Gold: `REFUTED`, Pred: `REFUTED`)
  - `[pa] ਅੰਮ੍ਰਿਤਸਰ ਵਿੱਚ ਸ੍ਰੀ ਹਰਿਮੰਦਰ ਸਾਹਿਬ ਸਥਿਤ ਹੈ।` (Gold: `SUPPORTED`, Pred: `SUPPORTED`)
  However, because these 5 claims were unverified simple examples from `my_claims.csv` and the monolingual baseline was not completed, no definitive claim can be made about whether cross-lingual retrieval improved accuracy until the formal ablation is run.

### RQ3: Is uncertainty-triggered debate worth its extra API calls?
- **Finding:** **Not yet tested.** The `no_debate` ablation was interrupted at claim 56/62 when the Gemini daily free-tier quota was exhausted, so a direct test-set comparison between `full` and `no_debate` is not available.
- **Preliminary Observation:** For `full (test)`, debate was triggered on **10% of claims** (6 out of 62 claims), with an average of **2.29 Gemini API calls per claim**. Claims where debate was invoked were those with low initial confidence or conflicting evidence. For instance, in row 24 of `results/full.csv`:
  ```
  claim: "Middle-earth was created by a Canadian writer."
  gold: REFUTED | pred: REFUTED | cal_conf: 0.6914 | debated: 1 | calls: 5
  ```
  The supporter and refuter agents argued the evidence, enabling the judge to correctly refute the claim. While triggering debate selectively rather than unconditionally on every claim aligns with the design goal of keeping total API calls low under free-tier limits, measuring the exact accuracy trade-off requires completing the `no_debate` baseline run.

### RQ4: Calibration
- **Finding:** Platt scaling effectively eliminated Gemini's severe raw overconfidence (reducing test ECE from 29.7% to 0.3%), and the dev-selected threshold $\tau = 0.691$ lifted selective accuracy to **81.4%** at 69% coverage. However, calibration repaired reliability without improving discrimination: the calibrated Brier score (0.210) closely tracked the uninformative constant-prediction baseline (0.213).
- **Explanation:** 
  1. **Calibration vs. Discrimination:** Raw self-reported confidence from Gemini suffered from an Expected Calibration Error (ECE) of **0.297 (29.7%)**, clustering around uncalibrated values of 0.90–1.00. Applying Platt scaling parameters ($\hat{a} = 0.802, \hat{b} = 0.005$) fitted on dev reduced test ECE to **0.003 (0.3%)** for `full` and **0.013 (1.3%)** for `no_credibility`. However, Brier score analysis shows that post-hoc scaling only repaired *reliability* (aligning predicted probabilities with empirical frequencies), not *discrimination* (ranking correct claims above errors). The calibrated Brier score is **0.210**, essentially matching the constant-prediction baseline $\bar{y}(1-\bar{y}) = 0.6935 \times 0.3065 \approx 0.213$. The AUROC of raw confidence for correctness is **0.693**, confirming that self-reported LLM confidence provides only modest discriminative ranking power.
  2. **Selective Classification & Step Curve:** On the development set, searching for an operating threshold targeting 75% selective accuracy yielded $\tau = \text{abstain\_below} = 0.691$ (see [results/calibration.json](file:///c:/Users/MSII/TruthLens-Fact-Checker/results/calibration.json)). When applied to the test split, TruthLens abstained on 19 low-confidence claims (**69% coverage**). On answered claims, selective accuracy reached **81.4%** (35/43 correct), successfully exceeding the 75% target. As depicted in Figure 2, the risk-coverage curve is evaluated strictly at the end of each tie block of equal confidence, plotting a true step curve that avoids arbitrary tie-ordering artifacts.

![Reliability Diagram](../results/figures/reliability_diagram.png)  
*Figure 1: Reliability diagram comparing raw Gemini confidence vs. Platt-calibrated confidence on the test split ($n=62$).*

![Risk-Coverage Curve](../results/figures/risk_coverage_curve.png)  
*Figure 2: Risk-coverage step curve across tie-block confidence thresholds on the test split ($n=62$).*

---

## 7. Honest Limitations

1. **Wikipedia-Centric Benchmark Bias:** Because the majority of claims in `eval.csv` originate from FEVER, evidence retrieval is biased toward Wikipedia. Performance on open-web rumors with no Wikipedia footprint relies entirely on DuckDuckGo snippets.
2. **FEVER Closed-World Label Mismatch:** As documented in [results/error_analysis.md](file:///c:/Users/MSII/TruthLens-Fact-Checker/results/error_analysis.md), FEVER gold labels are defined strictly against introductory sentences of a frozen 2017 Wikipedia snapshot. Because TruthLens performs live open-web and full Wikipedia retrieval, it frequently discovers valid, verifiable real-world facts that contradict the artificial FEVER gold label. For example, for *"Edgar Wright is a Gemini"* (FEVER gold: `NOT_ENOUGH_INFO`), live retrieval surfaced his birth date (April 18, 1974), correctly determining his astrological sign is Aries and refuting the claim. This creates an apparent benchmark penalty for systems performing truthful, live-web retrieval.
3. **NOT_ENOUGH_INFO Weakness & Retrieval Sparsity:** While recall on `NOT_ENOUGH_INFO` is 75.0%, the conservative Grounding Guard frequently forces borderline claims to NEI when web snippets are truncated (~200–300 characters) or noisy. Conversely, open-world gold NEI claims are vulnerable to being refuted or supported when incidental web facts are discovered.
4. **Daily Free-Tier Quota Constraints:** The free tier of Gemini limits throughput to ~10–15 RPM and daily volume caps. While SQLite caching prevents any duplicate spending, full 9-variant ablation suites on large datasets require multi-day accumulation.
5. **Unverified Multilingual Example Set:** The 10 Hindi and Punjabi claims currently in `data/my_claims.csv` (5 in test, 5 in dev) are unverified starter examples. The system requires expansion with 50–100 author-verified regional claims from Indian fact-checking organizations (e.g., AltNews, BoomLive) to draw statistically sound conclusions for regional languages.
6. **Human-in-the-Loop Requirement:** An automated LLM judge is not infallible. TruthLens is designed as an investigative workbench for human journalists and students, not an autonomous censor.

---

## 8. Conclusion

TruthLens demonstrates the feasibility of building a calibrated, explainable, and multilingual fact-checking workbench within the constraints of a completely free API tier. On a held-out test split of 62 claims, the system achieved **69.4% accuracy** (95% CI: [57.9%, 80.8%]), while Platt scaling reduced Expected Calibration Error from **0.297 to 0.003**. Selective classification with a dev-fitted threshold ($\tau = 0.691$) achieved **81.4% selective accuracy** at 69% coverage.

Brier score (0.210 vs 0.213 baseline) and AUROC (0.693) demonstrate that post-hoc calibration repaired probability reliability without improving discrimination. Ablation comparisons show directionally higher accuracy for `full` over `no_credibility` (69.4% vs 61.3%, $b=8, c=3$), though the difference is within sampling variation on $n=62$. Key ablations for cross-lingual retrieval (`monolingual`) and debate (`no_debate`) were interrupted by daily quota limits and remain not yet tested. Future work will complete these ablations once the quota resets and evaluate a broader, author-verified corpus of regional claims.
