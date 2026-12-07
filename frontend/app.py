"""TruthLens web app (glass theme).   streamlit run frontend/app.py
Set TRUTHLENS_DEMO=1 to preview the interface with a fake result (no API key needed).
Set TRUTHLENS_PUBLIC_BYOK=1 to require every visitor to enter their own API key (recommended for 10k+ public deploys)."""
import datetime
import hashlib
import os
import sys
from pathlib import Path

# Ensure project root and frontend directory are in sys.path
_ROOT = Path(__file__).resolve().parent.parent
_FRONTEND = Path(__file__).resolve().parent
for _p in (str(_ROOT), str(_FRONTEND)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import requests
import streamlit as st

_FAVICON = (_FRONTEND / "assets" / "favicon.png") if (_FRONTEND / "assets" / "favicon.png").exists() else (_ROOT / "frontend" / "assets" / "favicon.png")
st.set_page_config(page_title="TruthLens", page_icon=str(_FAVICON) if _FAVICON.exists() else "frontend/assets/favicon.png", layout="wide")

try:
    import frontend.theme as theme  # noqa: E402
except ImportError:
    import theme  # noqa: E402
from truthlens import Config, Pipeline  # noqa: E402
from truthlens.cache import DiskCache  # noqa: E402
from truthlens.graph import to_dot  # noqa: E402
from truthlens.llm import QuotaExhausted  # noqa: E402
from truthlens.metrics import Calibrator  # noqa: E402
from truthlens.models import Evidence, Result, SubResult  # noqa: E402

DEMO = os.getenv("TRUTHLENS_DEMO") == "1"
PUBLIC_BYOK_ENV = os.getenv("TRUTHLENS_PUBLIC_BYOK") == "1"
PAGES = ["◎  Check a claim", "▣  From an image", "✦  How it works"]
EXAMPLES = [
    ("English myth", "The Great Wall of China is visible from space with the naked eye."),
    ("हिन्दी", "ताजमहल दिल्ली में स्थित है और इसे 1950 में बनवाया गया था।"),
    ("ਪੰਜਾਬੀ", "ਅੰਮ੍ਰਿਤਸਰ ਵਿੱਚ ਸ੍ਰੀ ਹਰਿਮੰਦਰ ਸਾਹਿਬ ਸਥਿਤ ਹੈ।"),
    ("WhatsApp forward", "Forwarded: Drinking hot water every morning cures diabetes completely. "
                         "Also, Chandigarh was designed by Le Corbusier. Share with everyone!"),
]

PROVIDER_PRESETS = {
    "Gemini": {
        "backend": "gemini",
        "base_url": "",
        "default_model": os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"),
        "placeholder": "Paste your Gemini API key (AIza...)",
        "key_optional": False,
        "help": "Free tier at https://aistudio.google.com/apikey — supports text claims & image OCR.",
    },
    "OpenAI": {
        "backend": "openai",
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
        "placeholder": "Paste your OpenAI API key (sk-...)",
        "key_optional": False,
        "help": "Standard OpenAI key from https://platform.openai.com/api-keys.",
    },
    "Anthropic (Claude)": {
        "backend": "anthropic",
        "base_url": "https://api.anthropic.com/v1",
        "default_model": "claude-3-5-haiku-latest",
        "placeholder": "Paste your Anthropic API key (sk-ant-...)",
        "key_optional": False,
        "help": "Claude Messages API key from https://console.anthropic.com/settings/keys.",
    },
    "Groq": {
        "backend": "openai",
        "base_url": "https://api.groq.com/openai/v1",
        "default_model": "llama-3.3-70b-versatile",
        "placeholder": "Paste your Groq API key (gsk_...)",
        "key_optional": False,
        "help": "Ultra-fast free & paid tier via https://console.groq.com/keys.",
    },
    "Cerebras": {
        "backend": "openai",
        "base_url": "https://api.cerebras.ai/v1",
        "default_model": "llama-3.3-70b",
        "placeholder": "Paste your Cerebras API key (csk-...)",
        "key_optional": False,
        "help": "Fast free & paid inference via https://cloud.cerebras.ai.",
    },
    "DeepSeek": {
        "backend": "openai",
        "base_url": "https://api.deepseek.com/v1",
        "default_model": "deepseek-chat",
        "placeholder": "Paste your DeepSeek API key (sk-...)",
        "key_optional": False,
        "help": "DeepSeek Chat & Reasoner via https://platform.deepseek.com/api_keys.",
    },
    "Mistral": {
        "backend": "openai",
        "base_url": "https://api.mistral.ai/v1",
        "default_model": "mistral-small-latest",
        "placeholder": "Paste your Mistral API key",
        "key_optional": False,
        "help": "Mistral models via https://console.mistral.ai/api-keys.",
    },
    "OpenRouter": {
        "backend": "openai",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "google/gemini-2.0-flash-001",
        "placeholder": "Paste your OpenRouter key (sk-or-...)",
        "key_optional": False,
        "help": "Access 100+ free & paid models via https://openrouter.ai/keys.",
    },
    "Together AI": {
        "backend": "openai",
        "base_url": "https://api.together.xyz/v1",
        "default_model": "meta-llama/Llama-3.3-70B-Instruct-Turbo",
        "placeholder": "Paste your Together API key",
        "key_optional": False,
        "help": "Open-weights inference via https://api.together.ai/settings/api-keys.",
    },
    "xAI (Grok)": {
        "backend": "openai",
        "base_url": "https://api.x.ai/v1",
        "default_model": "grok-3-mini",
        "placeholder": "Paste your xAI API key (xai-...)",
        "key_optional": False,
        "help": "Grok models via https://console.x.ai.",
    },
    "Hugging Face": {
        "backend": "openai",
        "base_url": "https://router.huggingface.co/v1",
        "default_model": "Qwen/Qwen2.5-72B-Instruct",
        "placeholder": "Paste your Hugging Face token (hf_...)",
        "key_optional": False,
        "help": "Hugging Face Inference Router via https://huggingface.co/settings/tokens.",
    },
    "NVIDIA NIM": {
        "backend": "openai",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "default_model": "meta/llama-3.1-70b-instruct",
        "placeholder": "Paste your NVIDIA NIM API key (nvapi-...)",
        "key_optional": False,
        "help": "Free developer credits via https://build.nvidia.com.",
    },
    "Fireworks AI": {
        "backend": "openai",
        "base_url": "https://api.fireworks.ai/inference/v1",
        "default_model": "accounts/fireworks/models/llama-v3p3-70b-instruct",
        "placeholder": "Paste your Fireworks API key (fw_...)",
        "key_optional": False,
        "help": "High-throughput inference via https://fireworks.ai/account/api-keys.",
    },
    "Perplexity": {
        "backend": "openai",
        "base_url": "https://api.perplexity.ai",
        "default_model": "sonar",
        "placeholder": "Paste your Perplexity API key (pplx-...)",
        "key_optional": False,
        "help": "Perplexity Sonar models via https://www.perplexity.ai/settings/api.",
    },
    "Custom (Ollama / vLLM / Other)": {
        "backend": "openai",
        "base_url": "http://localhost:11434/v1",
        "default_model": "llama3.1",
        "placeholder": "Paste API key (optional for local Ollama)",
        "key_optional": True,
        "help": "Any OpenAI-compatible /v1 endpoint (Ollama, LM Studio, vLLM, LocalAI, etc.).",
    },
}

# state changes requested by a previous run must be applied before the widgets exist
if "_goto" in st.session_state:
    st.session_state["page"] = st.session_state.pop("_goto")
    st.session_state["text"] = st.session_state.pop("_text", "")

theme.apply()
theme.live_clock()


@st.cache_resource
def get_shared_runtime():
    """Share stateless cache & calibration across all concurrent users (embeddings load once in retrieve.py)."""
    base_cfg = Config()
    return DiskCache(base_cfg.cache_path), Calibrator.load(base_cfg.calibration_path)


def _mask_key(key: str) -> str:
    k = (key or "").strip()
    if not k:
        return ""
    return f"••••{k[-4:]}" if len(k) > 6 else "••••"


def _on_provider_change():
    preset = PROVIDER_PRESETS[st.session_state["_ui_provider"]]
    st.session_state["_ui_base_url"] = preset["base_url"]
    st.session_state["_ui_model"] = preset["default_model"]


def _clear_byok():
    st.session_state["byok_active"] = False
    st.session_state["byok_key"] = ""
    st.session_state["edit_api_open"] = False
    st.session_state["_ui_api_key"] = ""
    st.session_state.pop("_user_pipe", None)
    st.session_state.pop("_user_pipe_sig", None)


def _verify_live_key(backend: str, key: str, base_url: str, model: str):
    """Run a lightweight connectivity check without wasting claim-verification calls."""
    if backend == "gemini":
        from google import genai
        client = genai.Client(api_key=key)
        next(iter(client.models.list(config={"page_size": 1})), None)
        return True, "Gemini API key verified."
    if backend == "anthropic":
        resp = requests.get(
            f"{base_url.rstrip('/')}/models",
            headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
            timeout=10,
        )
        if resp.status_code in (401, 403):
            raise RuntimeError("Anthropic API key rejected (401/403). Please verify your key.")
        if resp.status_code >= 400:
            raise RuntimeError(f"Anthropic returned HTTP {resp.status_code}. Check key or model name.")
        return True, f"Anthropic key verified (model: {model})."
    url = f"{base_url.rstrip('/')}/models"
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    resp = requests.get(url, headers=headers, timeout=10)
    if resp.status_code in (401, 403):
        raise RuntimeError("API key rejected (401/403). Please verify your key.")
    if resp.status_code in (404, 405):
        return True, f"Key saved for {base_url} (model: {model}; endpoint does not expose /models)."
    if resp.status_code >= 400:
        raise RuntimeError(f"Endpoint returned HTTP {resp.status_code}. Check Base URL and Model name.")
    return True, f"Connected to {base_url} (model: {model})."


def get_session_pipeline(backend, api_key, base_url, model, use_debate, crosslingual, use_cred, decompose,
                         use_calibration, use_abstention, sources):
    """Build or reuse an isolated per-session Pipeline so keys, rate limits, and call state never leak across users."""
    cache, shared_cal = get_shared_runtime()
    key_digest = hashlib.sha256((api_key or "").encode("utf-8")).hexdigest()[:16]
    sig = (backend, key_digest, base_url, model, use_debate, crosslingual, use_cred,
           decompose, use_calibration, use_abstention, sources)
    if st.session_state.get("_user_pipe_sig") == sig and st.session_state.get("_user_pipe") is not None:
        return st.session_state["_user_pipe"]

    cfg = Config(
        model=model if backend == "gemini" and model else Config.model,
        provider=backend,
        api_key=api_key if backend in ("gemini", "anthropic") else None,
        openai_api_key=api_key if backend == "openai" else None,
        openai_base_url=base_url if backend in ("openai", "anthropic") else None,
        openai_model=model if backend in ("openai", "anthropic") else None,
        allow_fallback=False if backend != "gemini" else None,
        min_gap=float(os.getenv("GEMINI_MIN_GAP", "6.5")) if backend == "gemini" else 0.5,
        use_debate=use_debate,
        crosslingual=crosslingual,
        use_credibility=use_cred,
        decompose=decompose,
        use_calibration=use_calibration,
        abstain_below=None if (use_abstention and use_calibration) else 0.0,
        sources=sources,
    )
    cal = shared_cal if (use_calibration and backend == "gemini") else Calibrator()
    pipe = Pipeline(cfg, cache=cache, calibrator=cal)
    st.session_state["_user_pipe_sig"] = sig
    st.session_state["_user_pipe"] = pipe
    return pipe


def demo_result(claim):
    ev = [Evidence("The Great Wall is not visible to the naked eye from low Earth orbit; astronauts have confirmed this.",
                   "https://en.wikipedia.org/wiki/Great_Wall_of_China", "Great Wall of China", "wikipedia", "en",
                   score=.71, credibility=.8),
          Evidence("NASA: the wall is too narrow to be seen from orbit without aid.", "https://www.nasa.gov/x",
                   "NASA - Great Wall myth", "web", "en", score=.66, credibility=.5)]
    sub = SubResult(claim, "REFUTED", .86, {0: "refutes", 1: "refutes"}, "Both sources say it cannot be seen unaided.")
    debate = {"supporter": {"argument": "Some sources claim the wall is long enough to see, but none say it is visible unaided.",
                            "cited": [], "strength": .2},
              "refuter": {"argument": "Evidence [0] and [1] directly state it is not visible to the naked eye.",
                          "cited": [0, 1], "strength": .9}}
    return Result(claim=claim, lang="en", label="REFUTED", confidence=.87, raw_confidence=.93, abstained=False,
                  explanation="Astronauts and space agencies report that the Great Wall cannot be seen with the naked "
                              "eye from orbit, because it is far too narrow. The claim is a long-standing myth.",
                  share_text="❌ FALSE: The Great Wall of China can't be seen from space with the naked eye. "
                             "It's far too narrow - astronauts confirm. (Checked by TruthLens)",
                  subclaims=[sub], evidence=ev, debated=True, debate=debate, api_calls=5)


def set_example(text):
    st.session_state["text"] = text


def _show_error(ex, prefix, allow_fallback_hint=True):
    """Display user-friendly errors instead of raw tracebacks."""
    msg = str(ex).lower()
    if "gemini only" in msg or "api key is required" in msg or "api key not added" in msg:
        st.error(str(ex))
    elif any(k in msg for k in ("api_key_invalid", "api key is invalid", "unauthorized", "401", "403")):
        st.error("API key is invalid or unauthorized. Please check your key in the top bar and try again.")
    elif isinstance(ex, QuotaExhausted) or any(k in msg for k in ("quota", "perday", "per day", "resource_exhausted", "429")):
        if allow_fallback_hint:
            st.error("Rate limit or daily quota reached for this key. Switch API provider in the top bar or try again after reset.")
        else:
            st.error("Image input is supported on Gemini only; daily Gemini quota is reached. "
                     "Try again after reset or paste the claim as text.")
    elif any(k in msg for k in ("503", "unavailable", "high demand", "overloaded")):
        st.error("Provider servers are temporarily busy (high demand / 503). Please try again in a few seconds.")
    elif any(k in msg for k in ("connection", "network", "getaddrinfo", "connecterror", "offline", "socket")):
        st.error("Network connection error: please check your internet connection and endpoint URL.")
    else:
        st.error(f"{prefix}: {ex}")


def render(r):
    st.markdown(theme.verdict_card(r), unsafe_allow_html=True)
    if r.explanation:
        st.markdown(f'<div class="glass" style="margin-top:1rem"><b>Why</b><p style="margin:.4rem 0 0">'
                    f"{theme.esc(r.explanation)}</p></div>", unsafe_allow_html=True)
    if r.share_text:
        st.markdown("&nbsp;**Forward-ready correction** · copy and send", unsafe_allow_html=True)
        st.code(r.share_text, language=None)
    st.markdown("&nbsp;**Evidence graph**", unsafe_allow_html=True)
    try:
        st.graphviz_chart(to_dot(r), width="stretch")
    except TypeError:
        st.graphviz_chart(to_dot(r), use_container_width=True)
    if r.subclaims:
        with st.expander("Sub-claims"):
            st.markdown(theme.subclaims_html(r.subclaims), unsafe_allow_html=True)
    if r.debate:
        with st.expander("Debate (triggered by uncertainty or conflicting evidence)"):
            st.markdown(theme.debate_html(r.debate), unsafe_allow_html=True)
    with st.expander("All retrieved evidence"):
        st.markdown(theme.evidence_html(r.evidence), unsafe_allow_html=True)


# ----------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown(theme.brand(), unsafe_allow_html=True)
    st.markdown('<div class="label">GENERAL</div>', unsafe_allow_html=True)
    page = st.radio("Navigation", PAGES, key="page", label_visibility="collapsed")
    st.markdown('<div class="label">CHECK OPTIONS</div>', unsafe_allow_html=True)
    use_debate = st.toggle("Double-check uncertain claims", True,
                           help="Runs a quick pro-vs-con review when sources conflict or confidence is low.")
    crosslingual = st.toggle("Search English sources too", True,
                             help="Helps verify Hindi, Punjabi, and non-English claims using English facts.")
    use_cred = st.toggle("Prefer trusted sources", True,
                         help="Ranks official sites (.gov, WHO, Reuters, Wikipedia) above random blogs.")
    decompose = st.toggle("Break into smaller facts", True,
                          help="Splits long posts or WhatsApp forwards into separate claims.")
    _SOURCE_LABELS = {"both": "Both", "wiki": "Wikipedia", "web": "Web"}
    sources = st.selectbox("Evidence sources", ["both", "wiki", "web"],
                           format_func=lambda s: _SOURCE_LABELS.get(s, s.title()))
    max_claims = st.slider("Max claims per check", 1, 5, 3)

    with st.expander("Advanced settings"):
        use_calibration = st.toggle("Conservative confidence score", False,
                                    help="Applies statistical Platt calibration fitted on benchmark data.")
        use_abstention = st.toggle("Say 'Not sure' when uncertain", False,
                                   disabled=not use_calibration,
                                   help="Withholds firm verdicts when the conservative score is below threshold.")
        strict_byok = st.toggle("Require personal API key", value=PUBLIC_BYOK_ENV, key="strict_byok",
                                help="Public multi-user mode: ignore any server key and require each user's own API key.")
    if DEMO:
        st.caption("Demo mode: showing a sample result, no API calls.")

# ----------------------------------------------------------------------------- resolve API key state & top-line bar
host_env_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
if host_env_key == "your_key_here":
    host_env_key = ""

if "_ui_provider" not in st.session_state:
    st.session_state["_ui_provider"] = "Gemini"
if "_ui_base_url" not in st.session_state:
    st.session_state["_ui_base_url"] = PROVIDER_PRESETS["Gemini"]["base_url"]
if "_ui_model" not in st.session_state:
    st.session_state["_ui_model"] = PROVIDER_PRESETS["Gemini"]["default_model"]

byok_active = bool(st.session_state.get("byok_active"))
if byok_active:
    active_provider_name = st.session_state.get("byok_provider", "Gemini")
    active_backend = PROVIDER_PRESETS[active_provider_name]["backend"]
    active_key = st.session_state.get("byok_key", "").strip()
    active_base_url = st.session_state.get("byok_base_url", "").strip()
    active_model = st.session_state.get("byok_model", PROVIDER_PRESETS[active_provider_name]["default_model"]).strip()
    key_state = "byok"
elif host_env_key and not strict_byok and not PUBLIC_BYOK_ENV:
    active_provider_name = "Gemini"
    active_backend = "gemini"
    active_key = host_env_key
    active_base_url = ""
    active_model = Config.model
    key_state = "host"
else:
    active_provider_name = st.session_state.get("_ui_provider", "Gemini")
    active_backend = PROVIDER_PRESETS[active_provider_name]["backend"]
    active_key = ""
    active_base_url = ""
    active_model = ""
    key_state = "missing"

def _toggle_api_drawer():
    st.session_state["api_drawer_open"] = not st.session_state.get("api_drawer_open", False)


drawer_open = bool(st.session_state.get("api_drawer_open", False))

if key_state == "byok":
    top_cols = st.columns([5.6, 1.3, 1.3, 1.3], gap="small")
    top_cols[0].markdown(
        theme.api_status_bar("byok", active_provider_name, active_model, _mask_key(active_key)),
        unsafe_allow_html=True,
    )
    top_cols[1].button("Close" if drawer_open else "Change key", key="btn_toggle_drawer",
                       on_click=_toggle_api_drawer, use_container_width=True)
    if top_cols[2].button("Test key", key="btn_test_top", use_container_width=True):
        try:
            with st.spinner("Testing key…"):
                _, ok_msg = _verify_live_key(active_backend, active_key, active_base_url, active_model)
            st.toast(ok_msg)
        except Exception as ex:
            _show_error(ex, "Key check failed")
    top_cols[3].button("Clear key", key="btn_clear_top", on_click=_clear_byok, use_container_width=True)
else:
    top_cols = st.columns([6.4, 1.6], gap="small")
    top_cols[0].markdown(
        theme.api_status_bar(key_state, active_provider_name, active_model, _mask_key(host_env_key)),
        unsafe_allow_html=True,
    )
    top_cols[1].button("Close" if drawer_open else "Add API Key",
                       key="btn_toggle_drawer",
                       type="secondary" if drawer_open else "primary",
                       on_click=_toggle_api_drawer,
                       use_container_width=True)

if drawer_open:
    c1, c2, c3 = st.columns([1.8, 3.2, 1.4], gap="small")
    sel_name = c1.selectbox("Provider", list(PROVIDER_PRESETS.keys()), key="_ui_provider",
                            on_change=_on_provider_change, label_visibility="collapsed")
    preset = PROVIDER_PRESETS[sel_name]
    entered_key = c2.text_input("API Key", type="password", placeholder=preset["placeholder"],
                                key="_ui_api_key", label_visibility="collapsed")
    save_clicked = c3.button("Apply", key="btn_save_key", type="primary", use_container_width=True)

    if preset["backend"] == "openai":
        m1, m2 = st.columns([2.2, 1.8], gap="small")
        entered_url = m1.text_input("Base URL", key="_ui_base_url", placeholder="https://api.groq.com/openai/v1")
        entered_model = m2.text_input("Model name", key="_ui_model", placeholder=preset["default_model"])
        st.caption(preset["help"])
    else:
        entered_url = preset["base_url"]
        m1, m2 = st.columns([1.6, 3.4], gap="small")
        entered_model = m1.text_input("Model", key="_ui_model", placeholder=preset["default_model"])
        m2.caption(preset["help"])

    if save_clicked:
        cleaned_key = (entered_key or "").strip()
        cleaned_url = (entered_url or "").strip()
        cleaned_model = (entered_model or preset["default_model"]).strip()
        if any(ch.isspace() for ch in cleaned_key):
            st.error("API key cannot contain whitespace.")
        elif not cleaned_key and not preset["key_optional"]:
            st.warning(f"Please paste your {sel_name} API key first.")
        elif preset["backend"] == "openai" and (not cleaned_url or not cleaned_model):
            st.warning("Please provide both Base URL and Model name.")
        else:
            st.session_state["byok_active"] = True
            st.session_state["byok_provider"] = sel_name
            st.session_state["byok_key"] = cleaned_key
            st.session_state["byok_base_url"] = cleaned_url
            st.session_state["byok_model"] = cleaned_model
            st.session_state["api_drawer_open"] = False
            st.session_state.pop("_user_pipe", None)
            st.rerun()

pipe = (None if (DEMO or key_state == "missing") else
        get_session_pipeline(active_backend, active_key, active_base_url, active_model,
                             use_debate, crosslingual, use_cred, decompose,
                             use_calibration, use_abstention, sources))

# ----------------------------------------------------------------------------- pages
if page == PAGES[0]:
    hour = datetime.datetime.now().hour
    greeting = ("Good morning" if 5 <= hour < 12 else
                "Good afternoon" if 12 <= hour < 17 else
                "Good evening" if 17 <= hour < 21 else "Good night")
    st.markdown(theme.hero(greeting, "What claim is on your mind?", "Paste a claim or a forwarded message, in any language.", greet=True),
                unsafe_allow_html=True)
    st.write("")
    cols = st.columns(4, gap="medium")
    for i, (label, text) in enumerate(EXAMPLES):
        try:
            cols[i].button(label, key=f"ex_{i}", on_click=set_example, args=(text,), width="stretch")
        except TypeError:
            cols[i].button(label, key=f"ex_{i}", on_click=set_example, args=(text,), use_container_width=True)
    st.write("")
    text = st.text_area("Claim", key="text", height=130, label_visibility="collapsed",
                        placeholder="Ask anything… e.g. “Drinking hot water cures diabetes”")
    go = st.button("Check claim", type="primary")
    if go:
        cleaned_text = (text or "").strip()
        if not cleaned_text:
            st.warning("Please enter a claim or forwarded message to check.")
        elif not DEMO and key_state == "missing":
            st.error("API key is required — please add your API key in the top bar above before checking a claim.")
        else:
            if len(cleaned_text) > 2000:
                st.info("Input was very long. Trimmed to the first 2,000 characters for analysis.")
                cleaned_text = cleaned_text[:2000]
            try:
                if DEMO:
                    results = [demo_result(cleaned_text)]
                else:
                    with st.spinner("Planning claims…"):
                        planned = pipe._plan(cleaned_text, True, max_claims)
                    results = []
                    for pc in planned:
                        with st.spinner(f"Checking: {pc.claim}"):
                            results.append(pipe._check(pc))
                for res in results:
                    st.write("")
                    render(res)
            except Exception as ex:
                _show_error(ex, "Unable to process claim", allow_fallback_hint=True)

elif page == PAGES[1]:
    st.markdown(theme.hero("Seen it on a meme?", "Upload a screenshot", "TruthLens will read the claim from the image."),
                unsafe_allow_html=True)
    st.write("")
    if not DEMO and key_state == "missing":
        st.info("Add a Gemini API key in the top bar above to extract claims from images.")
    elif not DEMO and active_backend != "gemini":
        st.info("Image OCR uses Gemini Vision. Switch provider to Gemini in the top bar or paste text on Check a claim.")
    up = st.file_uploader("Upload a meme or screenshot", type=["png", "jpg", "jpeg", "webp"],
                          label_visibility="collapsed")
    if up is not None:
        try:
            st.image(up, width="stretch")
        except TypeError:
            st.image(up, use_container_width=True)
        if st.button("Read claim from image", type="primary"):
            if not DEMO and key_state == "missing":
                st.error("Gemini API key is required to read claims from images.")
            else:
                try:
                    with st.spinner("Reading the image…"):
                        extracted = ("The Great Wall of China is visible from space." if DEMO
                                     else pipe.extract_from_image(up.getvalue(), up.type or "image/png"))
                    if not extracted.strip():
                        st.warning("No readable text or claims were found in the uploaded image.")
                    else:
                        st.session_state["_goto"] = PAGES[0]
                        st.session_state["_text"] = extracted
                        st.rerun()
                except Exception as ex:
                    _show_error(ex, "Unable to read image", allow_fallback_hint=False)

else:
    st.markdown(theme.hero("How TruthLens works", "Cheap when sure, careful when unsure", "Five steps from claim to calibrated verdict."),
                unsafe_allow_html=True)
    steps = [
        ("1 · Plan", "Detects the language, splits the claim into atomic sub-claims and writes English and native search queries."),
        ("2 · Retrieve", "Searches Wikipedia and the web in both languages, then reranks by relevance and source credibility."),
        ("3 · Verify", "Each sub-claim gets a verdict that must cite evidence (the grounding guard blocks uncited verdicts)."),
        ("4 · Debate", "Only if confidence is low or evidence conflicts: a supporter and a refuter argue and a judge decides."),
        ("5 · Calibrate", "Confidence is recalibrated on a dev set, and the system can abstain instead of guessing."),
    ]
    for title, body in steps:
        st.markdown(f'<div class="glass" style="margin-top:.9rem;padding:1.1rem 1.5rem"><b>{title}</b>'
                    f'<p style="margin:.3rem 0 0;color:#82798a">{body}</p></div>', unsafe_allow_html=True)
