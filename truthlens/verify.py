"""Verification: per-sub-claim verdicts, adversarial debate, grounding guard, aggregation."""
from .models import LABELS, SubResult

LANG_NAMES = {
    "en": "English", "hi": "Hindi (Devanagari script)", "pa": "Punjabi (Gurmukhi script)",
    "ur": "Urdu", "bn": "Bengali", "ta": "Tamil", "te": "Telugu", "mr": "Marathi",
    "gu": "Gujarati", "kn": "Kannada", "ml": "Malayalam",
}


def lang_name(code):
    return LANG_NAMES.get(code, "the same language as the claim")


def format_evidence(evidence):
    return "\n\n".join(
        f"[{i}] ({e.title or e.url} | {e.url} | credibility {e.credibility:.2f})\n{e.text}"
        for i, e in enumerate(evidence)
    )


def _clean_label(x):
    x = str(x).upper().strip().replace(" ", "_").replace("-", "_")
    return x if x in LABELS else "NOT_ENOUGH_INFO"


def _clamp(x):
    try:
        return max(0.0, min(1.0, float(x)))
    except (TypeError, ValueError):
        return 0.0


def _as_dict(data):
    if isinstance(data, list) and data and isinstance(data[0], dict):
        return data[0]
    return data if isinstance(data, dict) else {}


def parse_verification(data, subclaims, n_evidence, grounding_guard=True):
    """Turn the model's JSON into SubResults. Tolerates missing or malformed fields."""
    data = _as_dict(data)
    items = [i for i in (data.get("subclaims") or []) if isinstance(i, dict)]
    by_id = {}
    for item in items:
        try:
            by_id[int(item.get("id"))] = item
        except (TypeError, ValueError):
            pass
    subs = []
    for i, text in enumerate(subclaims):
        item = by_id.get(i)
        if item is None and len(subclaims) == 1 and len(items) == 1:
            item = items[0]
        if item is None:
            subs.append(SubResult(text=text))
            continue
        stances = {}
        raw = item.get("stances") or {}
        if isinstance(raw, dict):
            for k, v in raw.items():
                try:
                    idx = int(k)
                except (TypeError, ValueError):
                    continue
                v = str(v).lower().strip()
                if 0 <= idx < n_evidence and v in ("supports", "refutes"):
                    stances[idx] = v
        label = _clean_label(item.get("label"))
        reason = str(item.get("reason") or "").strip()
        # Grounding guard: a firm verdict must cite at least one evidence item that backs it.
        if grounding_guard:
            needed = {"SUPPORTED": "supports", "REFUTED": "refutes"}.get(label)
            if needed and needed not in stances.values():
                label = "NOT_ENOUGH_INFO"
                reason = ("[downgraded: no cited evidence backs this verdict] " + reason).strip()
        subs.append(SubResult(text=text, label=label, confidence=_clamp(item.get("confidence")),
                              stances=stances, reason=reason))
    return subs, str(data.get("explanation") or "").strip(), str(data.get("share_text") or "").strip()


def aggregate(subs):
    """Deterministic, explainable roll-up of sub-claim verdicts into one claim verdict."""
    if not subs:
        return "NOT_ENOUGH_INFO", 0.0
    refuted = [s for s in subs if s.label == "REFUTED"]
    if refuted:
        return "REFUTED", max(s.confidence for s in refuted)
    if all(s.label == "SUPPORTED" for s in subs):
        return "SUPPORTED", min(s.confidence for s in subs)
    return "NOT_ENOUGH_INFO", sum(s.confidence for s in subs) / len(subs)


def needs_debate(subs, label, conf, debate_below):
    """Uncertainty-triggered compute: only spend extra API calls when they can matter."""
    if not subs:
        return False
    stances = {v for s in subs for v in s.stances.values()}
    if label == "NOT_ENOUGH_INFO" and not stances:
        return False  # nothing in the evidence to argue about
    if conf < debate_below:
        return True
    return "supports" in stances and "refutes" in stances  # conflicting evidence


def verify(llm, pc, evidence, debate=None):
    """One call: verdict for every sub-claim. With `debate`, acts as the judge."""
    subs_txt = "\n".join(f"{i}. {s}" for i, s in enumerate(pc.subclaims))
    debate_txt = ""
    if debate:
        debate_txt = (
            "\nA debate was held because the first assessment was uncertain or the evidence conflicts.\n"
            f"SUPPORTER (argues the claim is true): {debate['supporter'].get('argument', '')}\n"
            f"REFUTER (argues the claim is false): {debate['refuter'].get('argument', '')}\n"
            "Arguments are NOT evidence. Only the numbered evidence counts. Use the arguments to know what to check, "
            "and distrust any argument that cites evidence which does not actually say what it claims.\n"
        )
    lang = lang_name(pc.lang)
    prompt = f"""You are a rigorous, neutral fact-checker.

CLAIM: {pc.claim}
SUB-CLAIMS (verify each one separately):
{subs_txt}

EVIDENCE (numbered; each shows its source credibility from 0 to 1):
{format_evidence(evidence)}
{debate_txt}
Rules:
- Judge ONLY from the evidence above, never from your own memory.
- Weigh higher-credibility sources more heavily.
- Pay strict attention to negations, quantifiers, and semantic opposites (e.g., "wasn't", "never", "anything except", "far from", "refuses to", "disuse"): if evidence states X is true and the claim asserts X is NOT true (or the opposite), the verdict MUST be REFUTED — never SUPPORTED.
- Check entity categories and qualifiers accurately (e.g., an automobile manufacturer is NOT an automobile driver).
- SUPPORTED = evidence clearly confirms the sub-claim. REFUTED = evidence clearly contradicts it. NOT_ENOUGH_INFO = evidence is missing, unrelated or ambiguous. Prefer NOT_ENOUGH_INFO over guessing.
- "stances" lists ONLY the evidence items that clearly support or refute that sub-claim (omit neutral ones), for example {{"2": "supports", "4": "refutes"}}.
- confidence (0.0 to 1.0): calibrate carefully instead of defaulting to 0.90+:
  * 0.92–0.99: direct, explicit confirmation/refutation in high-credibility sources covering every detail.
  * 0.75–0.91: clear support/refutation with minor inference or medium-credibility snippets.
  * 0.50–0.74: partial, indirect, or conflicting evidence.
  * 0.15–0.49: weak or ambiguous clues (usually NOT_ENOUGH_INFO).
- explanation: 2-3 sentences in {lang}.
- share_text: at most 280 characters, a plain WhatsApp-style message in {lang} stating the verdict and the key fact. If NOT_ENOUGH_INFO, say it is unverified.

Return JSON only:
{{"subclaims": [{{"id": 0, "label": "SUPPORTED", "confidence": 0.85, "stances": {{"1": "supports"}}, "reason": "one sentence"}}], "explanation": "...", "share_text": "..."}}"""
    return llm.json(prompt, kind="judge" if debate else "verify")


def advocate(llm, pc, evidence, side):
    """side = 'supporter' | 'refuter'. Argues one side using only the evidence."""
    stance = "TRUE" if side == "supporter" else "FALSE"
    prompt = f"""You are the {side.upper()} in a fact-checking debate. Make the strongest honest case, using ONLY the numbered evidence, that the claim below is {stance}.
If the evidence does not really back your side, say so plainly and give a low strength. Never invent facts. Cite evidence by number.

CLAIM: {pc.claim}

EVIDENCE:
{format_evidence(evidence)}

Return JSON only:
{{"argument": "3-4 sentences", "cited": [0, 2], "strength": 0.0}}"""
    data = _as_dict(llm.json(prompt, kind="advocate"))
    cited = [i for i in (data.get("cited") or []) if isinstance(i, int) and 0 <= i < len(evidence)]
    return {"argument": str(data.get("argument") or ""), "cited": cited, "strength": _clamp(data.get("strength"))}
