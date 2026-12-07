"""Gemini wrapper + OpenAI-compatible fallback: rate limiting, retries, disk cache, optional image input."""
import hashlib
import json
import os
import re
import threading
import time

import requests

from .cache import DiskCache

FALLBACK_COOLDOWN = 1800  # 30 minutes in seconds


class QuotaExhausted(RuntimeError):
    """Daily free-tier quota is used up. Progress is cached; re-run tomorrow."""


def parse_json(text):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text).strip()
    try:
        return json.loads(text, strict=False)
    except json.JSONDecodeError:
        pass
    m = re.search(r"(\{.*\}|\[.*\])", text, flags=re.DOTALL)
    if m:
        candidate = m.group(0)
        try:
            return json.loads(candidate, strict=False)
        except json.JSONDecodeError:
            cleaned = re.sub(r",\s*([\}\]])", r"\1", candidate)
            try:
                return json.loads(cleaned, strict=False)
            except json.JSONDecodeError:
                pass
    raise ValueError(f"Could not parse JSON from: {text[:200]}")


FALLBACK_MODELS = {
    "gemini-3.1-flash-lite": "gemini-2.5-flash-lite",
    "gemini-2.5-flash-lite": "gemini-2.5-flash",
    "gemini-2.5-flash": "gemini-3.5-flash-lite",
    "gemini-3.5-flash-lite": "gemini-2.5-flash",
}

_RATE_LOCK = threading.Lock()
_KEY_LAST_CALL = {}
_MAX_TRACKED_KEYS = 10000


def _reserve_slot(provider: str, secret: str, min_gap: float) -> float:
    """Thread-safe per-API-key rate limiter slot reservation (supports 10,000+ concurrent keys)."""
    if min_gap <= 0:
        return 0.0
    rk = hashlib.sha256(f"{provider}:{secret}".encode("utf-8")).hexdigest()[:24]
    with _RATE_LOCK:
        now = time.time()
        prev = _KEY_LAST_CALL.get(rk, 0.0)
        scheduled = max(now, prev + min_gap)
        if len(_KEY_LAST_CALL) >= _MAX_TRACKED_KEYS and rk not in _KEY_LAST_CALL:
            oldest = min(_KEY_LAST_CALL, key=_KEY_LAST_CALL.get)
            _KEY_LAST_CALL.pop(oldest, None)
        _KEY_LAST_CALL[rk] = scheduled
        return max(0.0, scheduled - now)


class LLM:
    def __init__(self, cfg, cache):
        self.cfg = cfg
        self.cache = cache
        self.calls = 0           # logical calls (cache hits included) -> reproducible cost metric
        self.network_calls = 0   # real requests sent to LLM providers
        self.cache_hits = 0
        self.provider = (getattr(cfg, "provider", None) or "gemini").strip().lower()
        self.fallback_used = False
        self._fallback_time = 0.0
        self.fallback_cooldown = FALLBACK_COOLDOWN
        allow_fb = getattr(cfg, "allow_fallback", None)
        self.allow_fallback = (os.getenv("LLM_FALLBACK") == "1") if allow_fb is None else bool(allow_fb)
        self._client = None
        self._client_key = None
        self._client_lock = threading.Lock()
        self._last = 0.0

    @property
    def current_model(self):
        if self.provider == "gemini":
            return self.cfg.model
        if self.provider == "anthropic":
            return (getattr(self.cfg, "openai_model", None) or os.getenv("ANTHROPIC_MODEL") or "claude-3-5-haiku-latest").strip()
        return (getattr(self.cfg, "openai_model", None) or os.getenv("OPENAI_MODEL") or "").strip()

    def _resolve_gemini_key(self):
        cfg_key = getattr(self.cfg, "api_key", None) if getattr(self.cfg, "provider", "gemini") == "gemini" else None
        return (cfg_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()

    def _get_client(self):
        key = self._resolve_gemini_key()
        with self._client_lock:
            if self._client is not None and (self._client_key is None or self._client_key == key):
                return self._client
            from google import genai
            from google.genai import types

            if not key or key == "your_key_here":
                raise RuntimeError("Gemini API key is required. Add your API key in the top bar (free key: https://aistudio.google.com/apikey).")
            try:
                self._client = genai.Client(api_key=key, http_options=types.HttpOptions(timeout=45000))
            except TypeError:
                self._client = genai.Client(api_key=key)
            self._client_key = key
            return self._client

    def json(self, prompt, kind="generic", image=None):
        """Return parsed JSON. image = (bytes, mime_type) for multimodal input."""
        self.calls += 1

        # Re-try Gemini after 30 minutes if currently on fallback
        if self.provider != "gemini" and self._fallback_time > 0 and (time.time() - self._fallback_time >= self.fallback_cooldown):
            self.provider = "gemini"
            self._fallback_time = 0.0

        provider = self.provider
        model = self.current_model

        # Include provider and model name in cache key so different models never mix
        key = DiskCache.key(provider, model, kind, prompt, image[0] if image else "")
        hit = self.cache.get(key)
        if hit is None and provider == "gemini":
            # Backwards compatibility: check legacy cache key (model without provider prefix) ONLY for Gemini
            legacy_key = DiskCache.key(model, kind, prompt, image[0] if image else "")
            hit = self.cache.get(legacy_key)
            if hit is not None:
                self.cache.set(key, hit)

        if hit is not None:
            self.cache_hits += 1
            return hit

        data = self._call(prompt, image)
        # Cache under the active provider and model
        final_key = DiskCache.key(self.provider, self.current_model, kind, prompt, image[0] if image else "")
        self.cache.set(final_key, data)
        return data

    def _call(self, prompt, image):
        if self.provider == "gemini":
            try:
                return self._call_gemini(prompt, image)
            except QuotaExhausted as e:
                if self.allow_fallback:
                    if image:
                        raise RuntimeError(
                            "Multimodal image input (extract_from_image) is supported on Gemini only; "
                            "Gemini free-tier daily quota is exhausted."
                        ) from e
                    # Switch to OpenAI-compatible provider and record timestamp for 30m re-try
                    self.provider = "openai"
                    self.fallback_used = True
                    self._fallback_time = time.time()
                    return self._call_openai_compatible(prompt)
                raise
        elif self.provider == "anthropic":
            if image:
                raise RuntimeError(
                    "Multimodal image input (extract_from_image) is supported on Gemini only; "
                    "switch provider to Gemini or paste the claim as text."
                )
            return self._call_anthropic(prompt)
        else:
            if image:
                raise RuntimeError(
                    "Multimodal image input (extract_from_image) is supported on Gemini only; "
                    "switch provider to Gemini or paste the claim as text."
                )
            return self._call_openai_compatible(prompt)

    def _call_gemini(self, prompt, image, retries=3):
        from google.genai import types

        contents = prompt
        if image:
            contents = [types.Part.from_bytes(data=image[0], mime_type=image[1]), prompt]
        model = self.cfg.model
        rate_secret = self._resolve_gemini_key() or "default"
        for attempt in range(retries):
            client = self._get_client()
            wait = _reserve_slot("gemini", rate_secret, self.cfg.min_gap)
            if wait > 0:
                time.sleep(wait)
            try:
                self._last = time.time()
                self.network_calls += 1
                resp = client.models.generate_content(
                    model=model,
                    contents=contents,
                    config=types.GenerateContentConfig(temperature=0.0, response_mime_type="application/json"),
                )
                return parse_json(resp.text)
            except Exception as e:
                msg = str(e).lower()
                if "perday" in msg or "per day" in msg:
                    raise QuotaExhausted("Daily Gemini quota reached. Progress is cached; re-run later.") from e
                if "api_key_invalid" in msg or "api key not valid" in msg:
                    raise RuntimeError("Gemini API key is invalid. Please check your API key in the top bar (ensure it is active in Google AI Studio without restrictions).") from e
                if "not found" in msg and "model" in msg:
                    raise RuntimeError(f"Model '{model}' not found. Set GEMINI_MODEL to a supported Flash model (e.g. gemini-3.1-flash-lite) in .env.") from e
                if any(k in msg for k in ("connection", "forcibly closed", "10054", "reset", "connecterror")):
                    with self._client_lock:
                        self._client = None
                        self._client_key = None
                is_unavailable = any(k in msg for k in ("503", "unavailable", "overloaded"))
                if is_unavailable and model in FALLBACK_MODELS:
                    model = FALLBACK_MODELS[model]
                if attempt == retries - 1:
                    if "quota" in msg or "resource_exhausted" in msg or "429" in msg:
                        raise QuotaExhausted("Gemini quota or rate limit exceeded after retries. Progress is cached; re-run later.") from e
                    raise
                if is_unavailable:
                    time.sleep(2 * (attempt + 1))
                elif any(k in msg for k in ("429", "quota", "rate limit", "rate_limit", "resource_exhausted")):
                    time.sleep(min(15, 6 * (attempt + 1)))
                else:
                    time.sleep(2)

    def _call_openai_compatible(self, prompt):
        base_url = (getattr(self.cfg, "openai_base_url", None) or os.getenv("OPENAI_BASE_URL") or "").strip().rstrip("/")
        model = (getattr(self.cfg, "openai_model", None) or os.getenv("OPENAI_MODEL") or "").strip()
        if not base_url or not model:
            msg = "LLM fallback is enabled, but OPENAI_BASE_URL and OPENAI_MODEL must both be set in .env."
            print(f"[ERROR] {msg}")
            raise RuntimeError(msg)

        url = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
        api_key = (getattr(self.cfg, "openai_api_key", None) or os.getenv("OPENAI_API_KEY") or "").strip()

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
        }

        wait = _reserve_slot(f"openai:{base_url}", api_key or base_url, min(self.cfg.min_gap, 1.0))
        if wait > 0:
            time.sleep(wait)
        self.network_calls += 1
        resp = requests.post(url, json=payload, headers=headers, timeout=60)
        # If provider/model does not support response_format json_object, retry without it
        if resp.status_code == 400 and "response_format" in resp.text.lower():
            del payload["response_format"]
            resp = requests.post(url, json=payload, headers=headers, timeout=60)

        if resp.status_code in (401, 403):
            raise RuntimeError("API key is invalid or unauthorized for this provider. Check your key in the top bar.")
        if resp.status_code == 429:
            raise QuotaExhausted("Provider rate limit or quota exceeded (429). Wait a moment or check your key quota.")
        if resp.status_code == 404:
            raise RuntimeError(f"Model '{model}' or endpoint not found at {base_url}. Check provider model name.")
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        return parse_json(content)

    def _call_anthropic(self, prompt):
        base_url = (getattr(self.cfg, "openai_base_url", None) or "https://api.anthropic.com/v1").strip().rstrip("/")
        model = self.current_model
        api_key = (getattr(self.cfg, "api_key", None) or getattr(self.cfg, "openai_api_key", None)
                   or os.getenv("ANTHROPIC_API_KEY") or "").strip()
        if not api_key:
            raise RuntimeError("Anthropic API key is required. Add your key in the top bar.")

        url = base_url if base_url.endswith("/messages") else f"{base_url}/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        }
        payload = {
            "model": model,
            "max_tokens": 2048,
            "temperature": 0.0,
            "system": "Respond with strictly valid JSON only, no markdown fences or extra text.",
            "messages": [{"role": "user", "content": prompt}],
        }
        wait = _reserve_slot(f"anthropic:{base_url}", api_key, min(self.cfg.min_gap, 1.0))
        if wait > 0:
            time.sleep(wait)
        self.network_calls += 1
        resp = requests.post(url, json=payload, headers=headers, timeout=60)
        if resp.status_code in (401, 403):
            raise RuntimeError("API key is invalid or unauthorized for Anthropic. Check your key in the top bar.")
        if resp.status_code == 429:
            raise QuotaExhausted("Anthropic rate limit or quota exceeded (429). Wait a moment or check your key quota.")
        if resp.status_code == 404:
            raise RuntimeError(f"Model '{model}' not found on Anthropic. Check the model name.")
        resp.raise_for_status()
        data = resp.json()
        blocks = data.get("content") or []
        text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
        return parse_json(text)
