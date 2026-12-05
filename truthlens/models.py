from dataclasses import asdict, dataclass, field
from typing import Optional

LABELS = ("SUPPORTED", "REFUTED", "NOT_ENOUGH_INFO")


@dataclass
class Evidence:
    text: str
    url: str
    title: str
    source: str            # "wikipedia" | "web"
    lang: str = "und"
    score: float = 0.0
    credibility: float = 0.5

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


@dataclass
class SubResult:
    """Verdict for one atomic sub-claim."""
    text: str
    label: str = "NOT_ENOUGH_INFO"
    confidence: float = 0.0
    stances: dict = field(default_factory=dict)  # evidence index -> "supports" | "refutes"
    reason: str = ""


@dataclass
class PlannedClaim:
    claim: str
    lang: str = "en"
    subclaims: list = field(default_factory=list)
    queries_en: list = field(default_factory=list)
    queries_orig: list = field(default_factory=list)


@dataclass
class Result:
    claim: str
    lang: str
    label: str                 # SUPPORTED | REFUTED | NOT_ENOUGH_INFO
    confidence: float          # calibrated confidence
    raw_confidence: float      # model's own confidence (before calibration)
    abstained: bool            # True if calibrated confidence fell below the abstention threshold
    explanation: str
    share_text: str            # ready-to-forward correction (WhatsApp style)
    subclaims: list
    evidence: list
    debated: bool = False
    debate: Optional[dict] = None
    api_calls: int = 0
    provider: str = "gemini"
    calibrated: bool = True
    model: str = ""

    @property
    def effective_label(self) -> str:
        return "NOT_ENOUGH_INFO" if self.abstained else self.label
