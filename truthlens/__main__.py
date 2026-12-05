"""TruthLens CLI entry point.

Run via:
    python -m truthlens "Paris is the capital of France."
"""
import argparse
import sys
from typing import Optional

from .config import Config
from .pipeline import Pipeline


def main(args: Optional[list] = None, pipeline: Optional[Pipeline] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m truthlens",
        description="TruthLens: Multilingual Fact-Checking CLI",
    )
    parser.add_argument(
        "claim",
        nargs="+",
        help="Claim text to verify (in English, Hindi, or Punjabi)",
    )
    parsed = parser.parse_args(args)
    claim_text = " ".join(parsed.claim).strip()
    if not claim_text:
        print("Error: Empty claim provided.", file=sys.stderr)
        return 1

    pipe = pipeline or Pipeline(Config())
    res = pipe.check_claim(claim_text)

    # Print clean formatted summary to stdout
    print(f"Claim: {res.claim}")
    print(f"Verdict: {res.effective_label}")
    if res.calibrated:
        print(f"Confidence (Calibrated): {res.confidence:.1%}")
        print(f"Raw Confidence: {res.raw_confidence:.1%}")
    else:
        print(f"Confidence: {res.raw_confidence:.1%} (Uncalibrated)")
    if res.abstained:
        print("Status: Abstained (low confidence)")
    if getattr(res, "provider", "gemini") != "gemini":
        print(f"Provider: {res.provider} ({getattr(res, 'model', '') or 'fallback'})")

    print("\nForward-ready text:")
    forward_text = res.share_text.strip() if res.share_text else res.explanation.strip()
    print(forward_text or "No summary available.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
