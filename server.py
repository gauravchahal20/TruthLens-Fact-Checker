"""Lightweight zero-Streamlit SEO web server & REST API for TruthLens.

Run locally or on any Python host (Render / Hugging Face Spaces / VPS):
    python server.py
"""
import base64
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from truthlens import Config, Pipeline
from truthlens.cache import DiskCache
from truthlens.llm import QuotaExhausted

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "public"
SHARED_CACHE = DiskCache(Config().cache_path)


def _serialize_result(r):
    ev = [e.to_dict() for e in (r.evidence or [])]
    cited = {idx for s in (r.subclaims or []) for idx in (s.stances or {}).keys()}
    strength = 0.0
    if ev:
        if cited:
            items = [ev[i] for i in cited if 0 <= i < len(ev)]
            avg_c = sum(x.get("credibility", 0.5) for x in items) / max(1, len(items))
            strength = round(min(0.99, 0.5 + 0.45 * avg_c), 3)
        else:
            strength = 0.35
    return {
        "claim": r.claim,
        "lang": r.lang,
        "label": r.effective_label,
        "confidence": r.confidence,
        "raw_confidence": r.raw_confidence,
        "abstained": r.abstained,
        "explanation": r.explanation,
        "share_text": r.share_text,
        "subclaims": [{"text": s.text, "label": s.label, "confidence": s.confidence,
                       "stances": s.stances, "reason": s.reason} for s in (r.subclaims or [])],
        "evidence": ev,
        "evidence_strength": strength,
        "debated": r.debated,
        "api_calls": r.api_calls,
        "provider": r.provider,
    }


class TruthLensHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PUBLIC), **kwargs)

    def _send_json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        if self.path == "/api/health":
            return self._send_json(200, {"status": "ok"})
        return super().do_GET()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(min(length, 5_000_000))
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            return self._send_json(400, {"error": "Invalid JSON body."})

        provider = (data.get("provider") or "gemini").strip().lower()
        api_key = (data.get("api_key") or "").strip()
        model = (data.get("model") or "").strip()
        base_url = (data.get("base_url") or "").strip()
        opts = data.get("options") or {}

        cfg = Config(
            model=model if provider == "gemini" and model else Config.model,
            provider=provider,
            api_key=api_key if provider in ("gemini", "anthropic") else None,
            openai_api_key=api_key if provider == "openai" else None,
            openai_base_url=base_url if provider in ("openai", "anthropic") else None,
            openai_model=model if provider in ("openai", "anthropic") else None,
            allow_fallback=False,
            use_calibration=False,
            use_debate=bool(opts.get("debate", True)),
            crosslingual=bool(opts.get("en", True)),
            use_credibility=bool(opts.get("trust", True)),
            decompose=bool(opts.get("split", True)),
            sources=opts.get("sources", "both"),
            min_gap=float(os.getenv("GEMINI_MIN_GAP", "6.5")) if provider == "gemini" else 0.5,
        )
        pipe = Pipeline(cfg, cache=SHARED_CACHE)

        try:
            if self.path == "/api/search":
                claim = (data.get("claim") or "").strip()
                if not claim:
                    return self._send_json(400, {"error": "claim is required."})
                ev = pipe.retriever.search(
                    claim,
                    lang=data.get("lang") or "en",
                    queries_en=data.get("queries_en") or [claim],
                    queries_orig=data.get("queries_orig") or [],
                )
                return self._send_json(200, {"evidence": [e.to_dict() for e in ev]})

            if self.path == "/api/verify":
                text = (data.get("text") or "").strip()
                if not text:
                    return self._send_json(400, {"error": "Claim text is required."})
                results = pipe.analyze(text, max_claims=3)
                return self._send_json(200, {"results": [_serialize_result(r) for r in results]})

            if self.path == "/api/ocr":
                b64 = data.get("image_b64") or ""
                mime = data.get("mime") or "image/png"
                if not b64:
                    return self._send_json(400, {"error": "image_b64 is required."})
                text = pipe.extract_from_image(base64.b64decode(b64), mime=mime)
                return self._send_json(200, {"text": text})

            return self._send_json(404, {"error": "Unknown API endpoint."})
        except QuotaExhausted as ex:
            return self._send_json(429, {"error": str(ex)})
        except Exception as ex:
            msg = str(ex)
            code = 401 if any(k in msg.lower() for k in ("invalid", "unauthorized", "required")) else 500
            return self._send_json(code, {"error": msg})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), TruthLensHandler)
    print(f"TruthLens web app running on http://localhost:{port}")
    server.serve_forever()
