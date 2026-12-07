"""Evidence retrieval (free, no API key): Wikipedia + DuckDuckGo, cross-lingual, credibility-aware reranking."""
import math
import re
import threading
import warnings
from urllib.parse import urlparse

from .cache import DiskCache
from .config import CREDIBILITY, DEFAULT_CREDIBILITY, TLD_PRIORS
from .models import Evidence

HEADERS = {"User-Agent": "TruthLens/1.0 (student research project)"}


def credibility_of(url, table=None):
    table = CREDIBILITY if table is None else table
    host = (urlparse(url).netloc or "").lower().split(":")[0]
    for domain, score in table.items():
        if host == domain or host.endswith("." + domain):
            return score
    for suffix, score in TLD_PRIORS.items():
        if host.endswith(suffix):
            return score
    return DEFAULT_CREDIBILITY


def _clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def _tokens(s):
    return set(re.findall(r"\w+", (s or "").lower()))


def lexical_similarity(a, b):
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / math.sqrt(len(ta) * len(tb))


_EMBED_LOCK = threading.Lock()
_ENCODE_LOCK = threading.Lock()
_SHARED_EMBEDDERS = {}


class Retriever:
    def __init__(self, cfg, cache, embedder=None):
        self.cfg = cfg
        self.cache = cache
        self._model = embedder
        self._warned = False

    # ------------------------------------------------------------------ sources
    def _wiki(self, query, lang):
        import requests

        lang = (lang or "en").strip().lower()[:2] or "en"
        key = DiskCache.key("wiki", lang, query)
        hit = self.cache.get(key)
        if hit is not None:
            return [Evidence.from_dict(d) for d in hit]
        api = f"https://{lang}.wikipedia.org/w/api.php"
        try:
            r = requests.get(api, params={"action": "query", "list": "search", "srsearch": query,
                                          "srlimit": 4, "format": "json"}, headers=HEADERS, timeout=15)
            titles = [h["title"] for h in r.json().get("query", {}).get("search", [])]
            if not titles:
                return []
            r = requests.get(api, params={"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1,
                                          "exchars": 1400, "exlimit": 4, "titles": "|".join(titles),
                                          "redirects": 1, "format": "json"}, headers=HEADERS, timeout=15)
            rank_of = {t.lower(): idx for idx, t in enumerate(titles)}
            pages = sorted(
                r.json().get("query", {}).get("pages", {}).values(),
                key=lambda p: rank_of.get((p.get("title") or "").lower(), 99),
            )
            out = []
            for page in pages:
                text = _clean(page.get("extract", ""))
                if text:
                    title = page.get("title", "")
                    url = f"https://{lang}.wikipedia.org/wiki/{title.replace(' ', '_')}"
                    out.append(Evidence(text=text[:2200], url=url, title=title, source="wikipedia", lang=lang))
        except Exception:
            return []  # network problems are not cached
        if out:
            self.cache.set(key, [e.to_dict() for e in out])
        return out

    def _web(self, query):
        key = DiskCache.key("ddg", query)
        hit = self.cache.get(key)
        if hit is not None:
            return [Evidence.from_dict(d) for d in hit]
        try:
            try:
                from ddgs import DDGS
            except ImportError:
                from duckduckgo_search import DDGS
            results = DDGS().text(query, max_results=8)
        except Exception as e:
            if "no results" in str(e).lower():
                return []
            self._warn(f"web search unavailable ({e.__class__.__name__}); continuing with Wikipedia only")
            return []
        _AD_PATTERNS = ("bing.com/aclick", "googleadservices.com", "doubleclick.net", "adservice.google")
        out = []
        for r in results or []:
            body = _clean(r.get("body") or r.get("snippet", ""))
            url = r.get("href") or r.get("link", "")
            if body and url and not any(ad in url.lower() for ad in _AD_PATTERNS):
                out.append(Evidence(text=body, url=url, title=r.get("title", ""), source="web"))
        if out:
            self.cache.set(key, [e.to_dict() for e in out])
        return out

    def _warn(self, msg):
        if not self._warned:
            warnings.warn(msg)
            self._warned = True

    # ------------------------------------------------------------------ search
    def search(self, claim, lang="en", queries_en=None, queries_orig=None):
        queries_en, queries_orig = list(queries_en or []), list(queries_orig or [])
        orig = lang if lang and lang != "en" else None
        if orig:
            qs_orig = [claim] + [q for q in queries_orig if q != claim]
            qs_en = queries_en
        else:
            qs_orig = []
            qs_en = [claim] + [q for q in queries_en if q != claim]
        if not self.cfg.crosslingual:
            qs_en = [] if orig else qs_en
            qs_orig = [claim] if orig else []

        pool = []
        if self.cfg.sources in ("both", "wiki"):
            for q in qs_en[:4]:
                pool += self._wiki(q, "en")
            if orig:
                for q in qs_orig[:3]:
                    pool += self._wiki(q, orig)
        if self.cfg.sources in ("both", "web"):
            seen = []
            for q in qs_orig + qs_en:
                if q not in seen:
                    seen.append(q)
            for q in seen[:3]:
                pool += self._web(q)
        return self.rerank(claim, pool)

    # ------------------------------------------------------------------ rerank
    def _embedder(self):
        if self._model is not None:
            return self._model
        model_name = self.cfg.embed_model
        with _EMBED_LOCK:
            if model_name not in _SHARED_EMBEDDERS:
                from sentence_transformers import SentenceTransformer

                try:
                    _SHARED_EMBEDDERS[model_name] = SentenceTransformer(model_name, local_files_only=True)
                except Exception:
                    _SHARED_EMBEDDERS[model_name] = SentenceTransformer(model_name)
            self._model = _SHARED_EMBEDDERS[model_name]
        return self._model

    def _similarities(self, claim, texts):
        if self.cfg.use_embeddings:
            try:
                embedder = self._embedder()
                with _ENCODE_LOCK:
                    vecs = embedder.encode([claim] + texts, normalize_embeddings=True)
                return [float(v @ vecs[0]) for v in vecs[1:]]
            except Exception as e:
                self._warn(f"embedding model unavailable ({e.__class__.__name__}); using lexical similarity")
        return [lexical_similarity(claim, t) for t in texts]

    def rerank(self, claim, pool):
        seen, uniq = set(), []
        for e in pool:
            k = (e.url, e.text[:80])
            if k not in seen:
                seen.add(k)
                uniq.append(e)
        if not uniq:
            return []
        sims = self._similarities(claim, [e.text for e in uniq])
        for e, s in zip(uniq, sims):
            e.credibility = credibility_of(e.url)
            bonus = self.cfg.cred_weight * e.credibility if self.cfg.use_credibility else 0.0
            e.score = s + bonus
        uniq.sort(key=lambda e: e.score, reverse=True)
        out, per_host = [], {}
        for e in uniq:
            host = urlparse(e.url).netloc
            if per_host.get(host, 0) >= self.cfg.max_per_domain:
                continue
            per_host[host] = per_host.get(host, 0) + 1
            out.append(e)
            if len(out) >= self.cfg.top_k:
                break
        return out
