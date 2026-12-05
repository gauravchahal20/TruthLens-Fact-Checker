"""TruthLens web app (glass theme).   streamlit run frontend/app.py
Set TRUTHLENS_DEMO=1 to preview the interface with a fake result (no API key needed)."""
import datetime
import os
import sys
from pathlib import Path

# Ensure project root and frontend directory are in sys.path
_ROOT = Path(__file__).resolve().parent.parent
_FRONTEND = Path(__file__).resolve().parent
for _p in (str(_ROOT), str(_FRONTEND)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st

_FAVICON = (_FRONTEND / "assets" / "favicon.png") if (_FRONTEND / "assets" / "favicon.png").exists() else (_ROOT / "frontend" / "assets" / "favicon.png")
st.set_page_config(page_title="TruthLens", page_icon=str(_FAVICON) if _FAVICON.exists() else "frontend/assets/favicon.png", layout="wide")

try:
    import frontend.theme as theme  # noqa: E402
except ImportError:
    import theme  # noqa: E402
from truthlens import Config, Pipeline  # noqa: E402
from truthlens.graph import to_dot  # noqa: E402
from truthlens.llm import QuotaExhausted  # noqa: E402
from truthlens.models import Evidence, Result, SubResult  # noqa: E402

DEMO = os.getenv("TRUTHLENS_DEMO") == "1"
PAGES = ["◎  Check a claim", "▣  From an image", "✦  How it works"]
EXAMPLES = [
    ("English myth", "The Great Wall of China is visible from space with the naked eye."),
    ("हिन्दी", "ताजमहल दिल्ली में स्थित है और इसे 1950 में बनवाया गया था।"),
    ("ਪੰਜਾਬੀ", "ਅੰਮ੍ਰਿਤਸਰ ਵਿੱਚ ਸ੍ਰੀ ਹਰਿਮੰਦਰ ਸਾਹਿਬ ਸਥਿਤ ਹੈ।"),
    ("WhatsApp forward", "Forwarded: Drinking hot water every morning cures diabetes completely. "
                         "Also, Chandigarh was designed by Le Corbusier. Share with everyone!"),
]

# state changes requested by a previous run must be applied before the widgets exist
if "_goto" in st.session_state:
    st.session_state["page"] = st.session_state.pop("_goto")
    st.session_state["text"] = st.session_state.pop("_text", "")

theme.apply()
theme.live_clock()


@st.cache_resource
def get_pipeline(use_debate, crosslingual, use_cred, decompose, use_calibration, use_abstention, sources):
    return Pipeline(Config(
        use_debate=use_debate, crosslingual=crosslingual, use_credibility=use_cred,
        decompose=decompose, use_calibration=use_calibration,
        abstain_below=None if use_abstention else 0.0, sources=sources,
    ))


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
    if "gemini only" in msg:
        st.error(str(ex))
    elif isinstance(ex, QuotaExhausted) or any(k in msg for k in ("quota", "perday", "per day", "resource_exhausted")):
        if allow_fallback_hint:
            st.error("Daily quota reached, try again after the reset or enable the fallback provider in .env.")
        else:
            st.error("Image input is supported on Gemini only; daily Gemini quota is reached. "
                     "Try again after reset or paste the claim as text.")
    elif any(k in msg for k in ("503", "unavailable", "high demand", "overloaded")):
        st.error("Gemini servers are temporarily busy (high demand / 503). Please try again in a few seconds.")
    elif any(k in msg for k in ("connection", "network", "getaddrinfo", "connecterror", "offline", "socket")):
        st.error("Network connection error: please check your internet connection and try again.")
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
    st.markdown('<div class="label">METHOD SWITCHES</div>', unsafe_allow_html=True)
    use_debate = st.toggle("Uncertainty-triggered debate", True)
    crosslingual = st.toggle("Cross-lingual retrieval", True)
    use_cred = st.toggle("Credibility weighting", True)
    decompose = st.toggle("Claim decomposition", True)
    use_calibration = st.toggle("Platt calibration", False,
                                help="Optional: rescales raw scores using historical dev accuracy (~67–69% when raw is 90–100%).")
    use_abstention = st.toggle("Abstention guard", False,
                               disabled=not use_calibration,
                               help="Withhold verdict as 'Not enough info' if calibrated confidence < dev threshold (requires Platt calibration).")
    sources = st.selectbox("Evidence sources", ["both", "wiki", "web"])
    max_claims = st.slider("Max claims to check", 1, 5, 3)
    if DEMO:
        st.caption("Demo mode: showing a sample result, no API calls.")

pipe = None if DEMO else get_pipeline(use_debate, crosslingual, use_cred, decompose, use_calibration, use_abstention and use_calibration, sources)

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
    up = st.file_uploader("Upload a meme or screenshot", type=["png", "jpg", "jpeg", "webp"],
                          label_visibility="collapsed")
    if up is not None:
        try:
            st.image(up, width="stretch")
        except TypeError:
            st.image(up, use_container_width=True)
        if st.button("Read claim from image", type="primary"):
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
