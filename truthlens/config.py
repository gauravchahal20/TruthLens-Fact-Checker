"""Central configuration.

Every ablation in the report is just a different Config, so experiments stay reproducible.
"""
import os
from dataclasses import dataclass, field, replace
from typing import Optional

try:  # load GEMINI_API_KEY etc. from a .env file if python-dotenv is installed
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# Source-credibility prior (edit/extend: this table IS part of the contribution).
CREDIBILITY = {
    "pib.gov.in": 1.0, "who.int": 1.0, "nih.gov": 1.0, "un.org": 0.95,
    "nature.com": 0.95, "sciencedirect.com": 0.9, "reuters.com": 0.9, "apnews.com": 0.9,
    "factcheck.org": 0.9, "bbc.com": 0.85, "bbc.co.uk": 0.85, "altnews.in": 0.85,
    "boomlive.in": 0.85, "snopes.com": 0.85, "thehindu.com": 0.8, "wikipedia.org": 0.8,
}
# Suffix rules, checked after the table. Order matters (most specific first).
TLD_PRIORS = {".gov.in": 1.0, ".nic.in": 1.0, ".gov": 0.95, ".edu": 0.85, ".ac.in": 0.85}
DEFAULT_CREDIBILITY = 0.5


@dataclass
class Config:
    # --- models / infrastructure -------------------------------------------------
    model: str = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")  # change if Google renames models
    embed_model: str = os.getenv("EMBED_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
    min_gap: float = float(os.getenv("GEMINI_MIN_GAP", "6.5"))  # free tier ~10 requests/minute
    cache_path: str = os.getenv("TRUTHLENS_CACHE", ".cache/truthlens.sqlite")
    calibration_path: str = "results/calibration.json"
    allow_fallback: Optional[bool] = None  # None -> read LLM_FALLBACK env var; bool -> override
    provider: str = "gemini"  # "gemini" | "openai" (OpenAI-compatible: Groq, OpenAI, OpenRouter, Ollama, etc.)
    api_key: Optional[str] = field(default=None, repr=False)
    openai_api_key: Optional[str] = field(default=None, repr=False)
    openai_base_url: Optional[str] = None
    openai_model: Optional[str] = None

    # --- method switches (these are the ablations) -------------------------------
    sources: str = "both"          # "both" | "wiki" | "web"
    use_credibility: bool = True   # credibility-weighted reranking
    cred_weight: float = 0.15
    use_embeddings: bool = True    # False -> lexical similarity only
    crosslingual: bool = True      # also search in English for non-English claims
    decompose: bool = True         # split claims into atomic sub-claims
    use_debate: bool = True        # uncertainty-triggered supporter/refuter debate
    debate_below: float = 0.75     # debate if confidence is below this, or evidence conflicts
    grounding_guard: bool = True   # SUPPORTED/REFUTED must cite at least one matching evidence item
    use_calibration: bool = True   # apply Platt scaling from results/calibration.json if present
    abstain_below: Optional[float] = None  # None -> use threshold stored in calibration file

    # --- retrieval size -----------------------------------------------------------
    top_k: int = 6
    max_per_domain: int = 3

    def variant(self, **changes) -> "Config":
        return replace(self, **changes)
