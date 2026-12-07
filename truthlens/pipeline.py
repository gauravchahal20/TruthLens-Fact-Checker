"""TruthLens pipeline.

plan  ->  retrieve (cross-lingual, credibility-aware)  ->  verify sub-claims
      ->  [uncertainty-triggered debate]  ->  aggregate  ->  calibrate / abstain  ->  Result
"""
from .cache import DiskCache
from .config import Config
from .llm import LLM
from .metrics import Calibrator
from .models import PlannedClaim, Result, SubResult
from .retrieve import Retriever
from .verify import advocate, aggregate, needs_debate, parse_verification, verify


def _strs(x):
    return [str(s).strip() for s in x if str(s).strip()] if isinstance(x, list) else []


class Pipeline:
    def __init__(self, cfg=None, llm=None, retriever=None, cache=None, calibrator=None, embedder=None):
        self.cfg = cfg or Config()
        self.cache = cache or DiskCache(self.cfg.cache_path)
        self.llm = llm or LLM(self.cfg, self.cache)
        self.retriever = retriever or Retriever(self.cfg, self.cache, embedder=embedder)
        self.calibrator = (calibrator if calibrator is not None else
                           (Calibrator.load(self.cfg.calibration_path)
                            if self.cfg.use_calibration else Calibrator()))

    # ------------------------------------------------------------------ public API
    def analyze(self, text, max_claims=3):
        """Free text (e.g. a WhatsApp forward) -> one Result per extracted claim."""
        return [self._check(pc) for pc in self._plan(text, True, max_claims)]

    def check_claim(self, claim):
        """Check ONE given claim exactly as written (used by the evaluation)."""
        before = self.llm.calls
        pc = self._plan(claim, False, 1)[0]
        pc.claim = claim
        res = self._check(pc)
        res.api_calls = self.llm.calls - before
        return res

    def extract_from_image(self, data, mime="image/png"):
        """Multimodal: read the text / claim out of a meme or screenshot."""
        prompt = ("Read ALL text in this image (OCR). If it is a meme, forward or screenshot, write the factual "
                  "claim(s) it makes as plain text in the language of the image. Return JSON only: "
                  '{"text": "...", "lang": "en"}')
        try:
            out = self.llm.json(prompt, kind="image", image=(data, mime))
        except Exception as e:
            msg = str(e).lower()
            if "quota" in msg or "perday" in msg or "per day" in msg:
                raise RuntimeError("Image input (extract_from_image) is supported on Gemini only; "
                                   "Gemini free-tier daily quota is exhausted. Try again tomorrow or paste claim as text.") from e
            raise
        if isinstance(out, list) and out and isinstance(out[0], dict):
            out = out[0]
        return str(out.get("text", "")).strip() if isinstance(out, dict) else ""

    # ------------------------------------------------------------------ steps
    def _plan(self, text, extract, max_claims):
        text = (text or "").strip()
        if len(text) > 2000:
            text = text[:2000]
        task = (f"Extract up to {max_claims} checkable factual claims. Ignore opinions, questions and vague "
                "statements. Resolve pronouns so each claim stands alone." if extract
                else "Treat the whole input as ONE claim. Do not change its meaning.")
        decomp = ("Split each claim into 1-4 atomic sub-claims, each a single verifiable fact."
                  if self.cfg.decompose else "Use the claim itself as its only sub-claim.")
        prompt = f"""You are the planning step of a fact-checking system.

INPUT TEXT:
{text}

Tasks:
1. Detect the language of the input (ISO 639-1 code such as en, hi, pa).
2. {task}
3. {decomp}
4. NEVER drop, invert, or remove negations, quantifiers, or opposites (such as "not", "wasn't", "never", "no", "except", "far from", "without", "refuses"). Every claim and sub-claim MUST preserve the exact meaning and polarity of the input.
5. For each claim give "queries_en": up to 2 short English web-search queries (translate if the input is not English) and "queries_orig": up to 2 short search queries in the input language (empty list if the input is English).
Keep every claim and sub-claim in the language of the input.

Return JSON only:
{{"lang": "en", "claims": [{{"claim": "...", "subclaims": ["..."], "queries_en": ["..."], "queries_orig": []}}]}}"""
        return self._parse_plan(self.llm.json(prompt, kind="plan"), text, extract, max_claims)

    @staticmethod
    def _has_negation(s):
        low = f" {s.lower()} "
        return any(tok in low for tok in (
            " not ", "n't ", " never ", " no ", " none ", " neither ", " nor ",
            " without ", " except ", " far from ", " refuse", " disuse", " unable ",
        ))

    def _parse_plan(self, data, text, extract, max_claims):
        if isinstance(data, list) and data and isinstance(data[0], dict):
            data = data[0] if "claims" in data[0] else {"claims": data}
        if not isinstance(data, dict):
            data = {}
        lang = str(data.get("lang") or "en").lower()[:2]
        out = []
        for c in (data.get("claims") or [])[: max_claims if extract else 1]:
            if isinstance(c, str):
                c = {"claim": c}
            if not isinstance(c, dict):
                continue
            claim = str(c.get("claim") or "").strip()
            if not claim:
                continue
            subs = _strs(c.get("subclaims"))[:4] if self.cfg.decompose else []
            if not extract and len(subs) == 1:
                subs = [text.strip()]  # preserve exact wording/polarity for single-claim checks
            elif len(subs) == 1 and self._has_negation(claim) and not self._has_negation(subs[0]):
                subs = [claim]  # guard against planner stripping negation
            out.append(PlannedClaim(claim=claim, lang=lang, subclaims=subs or [claim],
                                    queries_en=_strs(c.get("queries_en"))[:2],
                                    queries_orig=_strs(c.get("queries_orig"))[:2]))
        return out or [PlannedClaim(claim=text.strip(), lang=lang, subclaims=[text.strip()])]

    def _check(self, pc):
        before = self.llm.calls
        evidence = self.retriever.search(pc.claim, pc.lang, pc.queries_en, pc.queries_orig)
        if not evidence:
            provider = getattr(self.llm, "provider", "gemini")
            model = getattr(self.llm, "current_model", "")
            return Result(claim=pc.claim, lang=pc.lang, label="NOT_ENOUGH_INFO", confidence=0.0,
                          raw_confidence=0.0, abstained=False,
                          explanation="No evidence could be retrieved for this claim.", share_text="",
                          subclaims=[SubResult(text=s) for s in pc.subclaims], evidence=[],
                          api_calls=self.llm.calls - before, provider=provider,
                          calibrated=False, model=model)

        guard = self.cfg.grounding_guard
        data = verify(self.llm, pc, evidence)
        subs, explanation, share = parse_verification(data, pc.subclaims, len(evidence), guard)
        label, conf = aggregate(subs)

        debate = None
        if self.cfg.use_debate and needs_debate(subs, label, conf, self.cfg.debate_below):
            debate = {"supporter": advocate(self.llm, pc, evidence, "supporter"),
                      "refuter": advocate(self.llm, pc, evidence, "refuter")}
            data = verify(self.llm, pc, evidence, debate=debate)
            subs, explanation, share = parse_verification(data, pc.subclaims, len(evidence), guard)
            label, conf = aggregate(subs)

        provider = getattr(self.llm, "provider", "gemini")
        model = getattr(self.llm, "current_model", "")
        if provider != "gemini":
            calibrated_conf = conf
            abstained = False
            is_calibrated = False
        else:
            calibrated_conf = self.calibrator(conf)
            threshold = self.cfg.abstain_below if self.cfg.abstain_below is not None else self.calibrator.abstain_below
            abstained = label != "NOT_ENOUGH_INFO" and calibrated_conf < threshold
            is_calibrated = bool(self.cfg.use_calibration and self.calibrator.a is not None)

        return Result(claim=pc.claim, lang=pc.lang, label=label, confidence=calibrated_conf, raw_confidence=conf,
                      abstained=abstained, explanation=explanation, share_text=share, subclaims=subs,
                      evidence=evidence, debated=debate is not None, debate=debate,
                      api_calls=self.llm.calls - before, provider=provider, calibrated=is_calibrated,
                      model=model)
