"""Frosted-glass theme for the TruthLens Streamlit app (pastel gradient, glass cards, glowing orb)."""
import base64
import html
import os
from pathlib import Path

import streamlit as st

_DIR = Path(__file__).resolve().parent
_LOGO = (_DIR / "assets" / "logo.svg") if (_DIR / "assets" / "logo.svg").exists() else Path("frontend/assets/logo.svg")
LOGO_URI = ("data:image/svg+xml;base64," + base64.b64encode(_LOGO.read_bytes()).decode()) if _LOGO.exists() else ""

VERDICT = {  # label -> (display text, text colour, soft background)
    "SUPPORTED": ("Supported", "#2f7d57", "rgba(120,200,160,.28)"),
    "REFUTED": ("Refuted", "#c0475e", "rgba(240,130,150,.28)"),
    "NOT_ENOUGH_INFO": ("Not enough info", "#b9741f", "rgba(245,190,110,.34)"),
}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600&display=swap');
:root{
  --ink:#2b2730; --muted:#82798a; --glass:rgba(255,255,255,.52); --edge:rgba(255,255,255,.95);
  --shadow:0 12px 40px rgba(130,95,150,.14); --coral:#f0876e; --pink:#e0668f;
}
html, body, .stApp, [class*="css"], button, input, textarea{font-family:'Poppins',system-ui,sans-serif !important;}
.stApp{
  color:var(--ink) !important;
  background:
    radial-gradient(900px 520px at 0% 0%, rgba(245,225,215,.95) 0%, transparent 62%),
    radial-gradient(900px 700px at 100% 100%, rgba(200,176,240,.95) 0%, transparent 62%),
    linear-gradient(165deg,#e7e5e8 0%,#f3dde0 58%,#dccbef 100%);
  background-attachment:fixed;
}
[data-testid="stSidebar"], [data-testid="stSidebar"] p, [data-testid="stSidebar"] label,
[data-testid="stSidebar"] span, .brand b, [data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p { color:var(--ink) !important; }
.label{color:var(--muted) !important;}
.hero p{color:var(--muted) !important;}
[data-testid="stSelectbox"] div[data-baseweb="select"] > div{
  background:rgba(255,255,255,.85) !important; color:var(--ink) !important;
  border:1.5px solid #fff !important; border-radius:14px !important;
}
[data-testid="stSelectbox"] svg{fill:var(--ink) !important;}
header[data-testid="stHeader"]{background:transparent;}
#MainMenu, footer, [data-testid="stToolbar"]{visibility:hidden;}
.block-container{padding-top:2.2rem; padding-bottom:4rem; max-width:1080px;}
h1,h2,h3,h4{font-weight:500 !important; letter-spacing:-.01em;}

/* ---------- sidebar = one tall glass card ---------- */
[data-testid="stSidebar"]{background:transparent; min-width:290px; max-width:290px;}
[data-testid="stSidebar"] > div:first-child{
  background:var(--glass); backdrop-filter:blur(22px); -webkit-backdrop-filter:blur(22px);
  border:1.5px solid var(--edge); border-radius:34px; margin:14px 0 14px 14px;
  height:calc(100vh - 28px); box-shadow:var(--shadow);
}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding:1.2rem .9rem;}
[data-testid="stSidebarHeader"]{display:none;}
.brand{display:flex; align-items:center; gap:.8rem; margin:.3rem .4rem 1.4rem;}
.brand b{font-size:1.45rem; font-weight:500;}
.label{font-size:.68rem; letter-spacing:.12em; color:var(--muted); margin:1rem .6rem .5rem; font-weight:500;}

/* radio -> nav pills */
[data-testid="stSidebar"] [role="radiogroup"]{gap:.3rem;}
[data-testid="stSidebar"] [role="radiogroup"] label{
  width:100%; padding:.7rem 1.1rem; border-radius:999px; cursor:pointer; transition:all .2s;
}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child{display:none;}
[data-testid="stSidebar"]{border-right:none !important;}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:rgba(255,255,255,.5);}
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"], [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){
  background:rgba(255,255,255,.92); box-shadow:0 4px 16px rgba(130,95,150,.14); font-weight:600;
}
[data-testid="stSidebar"] [role="radiogroup"] p{font-size:.95rem; margin:0;}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p, [data-testid="stSidebar"] label p{font-size:.88rem;}
[data-testid="stWidgetLabel"] p, [data-testid="stCaptionContainer"] p{color:var(--ink) !important;}

/* ---------- glass cards ---------- */
.glass{
  background:var(--glass); backdrop-filter:blur(18px); -webkit-backdrop-filter:blur(18px);
  border:1.5px solid var(--edge); border-radius:32px; padding:1.5rem 1.8rem; box-shadow:var(--shadow);
}
.orb{
  width:var(--s,56px); height:var(--s,56px); border-radius:50%; flex:none;
  background:radial-gradient(circle at 32% 28%, #ffd8c4 0%, #f2886f 46%, #d95a86 100%);
  box-shadow:0 10px 26px rgba(224,100,110,.38), inset 0 -6px 12px rgba(160,40,80,.22);
}
.hero{text-align:center; padding:2rem 1.5rem 1.6rem;}
.hero h2{font-size:1.9rem; line-height:1.25; font-weight:300 !important; margin:0;}
.hero h2 b{font-weight:600;}
.hero p{color:var(--muted); margin:.7rem 0 0; font-size:.92rem;}

/* ---------- inputs ---------- */
[data-baseweb="textarea"], [data-baseweb="textarea"] > div, [data-baseweb="base-input"]{background:transparent !important; border:none !important;}
.stTextArea textarea{
  background:rgba(255,255,255,.86) !important; border:1.5px solid #fff !important; border-radius:26px !important;
  padding:1.1rem 1.3rem !important; font-size:.98rem; color:var(--ink) !important;
  box-shadow:0 6px 22px rgba(130,95,150,.10) !important;
}
.stTextArea textarea:focus{outline:none !important; box-shadow:0 0 0 3px rgba(224,102,143,.25) !important;}
.stTextArea textarea::placeholder{color:#a59cad;}
.stTextInput input{
  background:rgba(255,255,255,.88) !important; border:1.5px solid #fff !important; border-radius:16px !important;
  color:var(--ink) !important; font-size:.9rem !important;
}
.stTextInput input::placeholder{color:#a59cad !important;}
.api-bar{
  display:flex; align-items:center; justify-content:space-between; gap:.8rem; flex-wrap:wrap;
  border-radius:20px; padding:.7rem 1.15rem; margin-bottom:.65rem; font-size:.86rem; line-height:1.4;
  backdrop-filter:blur(16px); -webkit-backdrop-filter:blur(16px); box-shadow:0 6px 20px rgba(130,95,150,.10);
}
.api-bar.missing{background:rgba(240,110,120,.20); border:1.5px solid rgba(192,71,94,.55); color:#7d2234;}
.api-bar.host{background:rgba(245,190,110,.26); border:1.5px solid rgba(185,116,31,.48); color:#6d430f;}
.api-bar.byok{background:rgba(120,200,160,.24); border:1.5px solid rgba(47,125,87,.45); color:#1d543a;}
.api-bar a{color:inherit; font-weight:600; text-decoration:underline;}
[data-testid="stFileUploader"] section{
  background:rgba(255,255,255,.6); border:1.5px dashed rgba(224,102,143,.5); border-radius:26px;
}

/* ---------- buttons ---------- */
.stButton > button[kind="primary"]{
  background:linear-gradient(135deg,#f4906f,#df5f8e); color:#fff; border:none; border-radius:999px;
  padding:.65rem 2rem; font-weight:500; box-shadow:0 10px 24px rgba(224,100,130,.35); transition:transform .15s;
}
.stButton > button[kind="primary"]:hover{transform:translateY(-1px); filter:brightness(1.04); color:#fff;}
.stButton > button[kind="secondary"]{
  border-radius:999px; background:rgba(255,255,255,.7); border:1.5px solid #fff; color:var(--ink);
}

/* ---------- gradient example tiles (st.button with key ex_N) ---------- */
[class*="st-key-ex_"] button{
  height:132px; width:100%; border:3px solid rgba(255,255,255,.95) !important; border-radius:30px !important;
  display:flex; align-items:flex-end; justify-content:flex-start; padding:.9rem 1rem !important;
  box-shadow:var(--shadow); transition:transform .2s, box-shadow .2s;
}
[class*="st-key-ex_"] button:hover{transform:translateY(-3px); box-shadow:0 18px 44px rgba(130,95,150,.22);}
[class*="st-key-ex_"] button p{
  background:rgba(255,255,255,.78); backdrop-filter:blur(8px); padding:.28rem .9rem; border-radius:999px;
  font-size:.86rem; font-weight:500; color:var(--ink); margin:0;
}
.st-key-ex_0 button{background:radial-gradient(at 18% 22%,#f9a8d4 0,transparent 55%),radial-gradient(at 85% 30%,#c4b5fd 0,transparent 55%),linear-gradient(135deg,#fbcfe8,#e9d5ff) !important;}
.st-key-ex_1 button{background:radial-gradient(at 20% 25%,#fdba74 0,transparent 55%),radial-gradient(at 82% 70%,#86efac 0,transparent 55%),linear-gradient(135deg,#fed7aa,#d9f99d) !important;}
.st-key-ex_2 button{background:radial-gradient(at 25% 20%,#93c5fd 0,transparent 55%),radial-gradient(at 80% 75%,#fca5a5 0,transparent 55%),linear-gradient(135deg,#bfdbfe,#fecaca) !important;}
.st-key-ex_3 button{background:radial-gradient(at 20% 75%,#a7f3d0 0,transparent 55%),radial-gradient(at 80% 25%,#fde68a 0,transparent 55%),linear-gradient(135deg,#ccfbf1,#fef3c7) !important;}

/* ---------- result ---------- */
.verdict{display:flex; align-items:center; gap:1.4rem; flex-wrap:wrap;}
.ring{
  --p:50; --c:#c0475e; width:92px; height:92px; border-radius:50%; flex:none; display:grid; place-items:center;
  background:conic-gradient(var(--c) calc(var(--p)*1%), rgba(255,255,255,.75) 0);
}
.ring span{width:70px; height:70px; border-radius:50%; background:#fff8; backdrop-filter:blur(6px); display:grid;
  place-items:center; font-weight:600; font-size:1.05rem; box-shadow:inset 0 0 0 1px rgba(255,255,255,.9);}
.pill{display:inline-block; padding:.32rem 1rem; border-radius:999px; font-weight:600; font-size:.85rem;}
.claim{font-size:1.12rem; font-weight:500; margin:.5rem 0 0; line-height:1.45;}
.chips{display:flex; gap:.6rem; flex-wrap:wrap; margin-top:1.1rem;}
.chip{background:rgba(255,255,255,.7); border:1.5px solid #fff; border-radius:999px; padding:.3rem .9rem; font-size:.78rem; color:var(--muted);}
.chip b{color:var(--ink); font-weight:600;}
.warn{background:rgba(245,190,110,.3); border-radius:20px; padding:.8rem 1.1rem; font-size:.88rem; margin-top:1rem;}
.sub{display:flex; gap:.7rem; align-items:flex-start; padding:.55rem 0; border-bottom:1px solid rgba(255,255,255,.7);}
.sub:last-child{border-bottom:none;}
.dot{width:10px; height:10px; border-radius:50%; margin-top:.5rem; flex:none;}
.ev{padding:.6rem 0; border-bottom:1px solid rgba(255,255,255,.7); font-size:.9rem;}
.ev small{color:var(--muted); display:block; margin-top:.2rem; line-height:1.45;}
.ev a{color:var(--pink); text-decoration:none; font-weight:500;}
.bubble{border-radius:24px; padding:.9rem 1.2rem; margin:.5rem 0; font-size:.9rem; line-height:1.5; background:rgba(255,255,255,.65);}

/* expanders + code */
[data-testid="stExpander"]{background:var(--glass); border:1.5px solid var(--edge) !important; border-radius:24px; box-shadow:var(--shadow);}
[data-testid="stExpander"] summary{font-weight:500;}
.stCodeBlock, [data-testid="stCode"]{border-radius:20px; overflow:hidden;}
[data-testid="stCode"] pre, [data-testid="stCode"] code{white-space:pre-wrap !important; word-break:break-word; color:var(--ink) !important;}
[data-testid="stCode"] pre{background:rgba(255,255,255,.82) !important; border:1.5px solid #fff; border-radius:20px;}
[data-testid="stGraphVizChart"]{background:var(--glass); border:1.5px solid var(--edge); border-radius:28px; padding:.6rem; box-shadow:var(--shadow);}
[data-testid="stGraphVizChart"] svg{background:transparent !important;}
[data-testid="stGraphVizChart"] svg > g > polygon:first-of-type{fill:transparent !important; stroke:none !important;}
.stAlert{border-radius:20px;}

/* ---------- live watch (top-right corner) ---------- */
#tl-clock{
  position:fixed; top:16px; right:24px; z-index:999990; display:flex; align-items:center; gap:.5rem;
  background:rgba(255,255,255,.62); backdrop-filter:blur(16px); -webkit-backdrop-filter:blur(16px);
  border:1.5px solid rgba(255,255,255,.95); border-radius:999px; padding:.25rem .85rem .25rem .32rem;
  box-shadow:0 6px 20px rgba(130,95,150,.13); font-family:'Poppins',system-ui,sans-serif; color:#2b2730; line-height:1.1;
}
#tl-clock .t{font-weight:600; font-size:.80rem; font-variant-numeric:tabular-nums;}
#tl-clock .d{font-size:.62rem; color:#82798a;}
@media (max-width:700px){#tl-clock .d{display:none;} #tl-clock{right:10px; top:10px;}}
[data-testid="stElementContainer"]:has(iframe[height="0"]),
[data-testid="stElementContainer"]:has(iframe[title="tl-clock"]){display:none;}
"""


def apply():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def esc(s):
    return html.escape(str(s or ""))


def orb(size=56):
    return f'<div class="orb" style="--s:{size}px"></div>'


def logo(size=56):
    if not LOGO_URI:
        return orb(size)
    return f'<img src="{LOGO_URI}" width="{size}" height="{size}" alt="TruthLens" style="display:block">'


def brand():
    return f'<div class="brand">{logo(46)}<b>TruthLens</b></div>'


def api_status_bar(state, provider_label="", model_name="", masked_key=""):
    """Render the top-line API key status strip ('missing', 'host', or 'byok')."""
    if state == "byok":
        suffix = f" · key <code>{esc(masked_key)}</code>" if masked_key else " · local endpoint"
        return (
            f'<div class="api-bar byok">'
            f'<span><b>✓ API key active (Session BYOK)</b> · {esc(provider_label)}'
            f' (<code>{esc(model_name)}</code>){suffix} · Isolated rate limit &amp; cache ready</span>'
            f'</div>'
        )
    if state == "host":
        return (
            f'<div class="api-bar host">'
            f'<span><b>No personal API key added</b> — Using server fallback (<code>{esc(masked_key)}</code>). '
            f'Add your own API key (Gemini, Groq, OpenAI, OpenRouter, or custom) below for isolated quota.</span>'
            f'</div>'
        )
    return (
        '<div class="api-bar missing">'
        '<span><b>⚠ API key not added</b> — Enter your own API key below (Gemini, OpenAI, Claude, Groq, DeepSeek, Mistral, OpenRouter, or custom LLM) '
        'to run live verification. Keys stay only in your browser session.</span>'
        '</div>'
    )


def hero(light, bold, sub, greet=False):
    gid = ' id="tl-greet"' if greet else ""
    return (f'<div class="glass hero"><div style="width:84px;margin:0 auto 1rem">{logo(84)}</div><h2><span{gid}>{esc(light)}</span><br>'
            f'<b>{esc(bold)}</b></h2><p>{esc(sub)}</p></div>')


def evidence_strength(r):
    """Compute a 0..1 retrieval grounding score from cited evidence credibility, similarity, and agreement."""
    ev = getattr(r, "evidence", None) or []
    subs = getattr(r, "subclaims", None) or []
    if not ev:
        return 0.0
    cited_indices = set()
    stances = set()
    for s in subs:
        for idx, st_val in (getattr(s, "stances", None) or {}).items():
            if 0 <= idx < len(ev):
                cited_indices.add(idx)
                stances.add(st_val)
    if not cited_indices:
        # Uncited evidence only gives weak topical overlap
        top_cred = max(getattr(e, "credibility", 0.5) for e in ev)
        return round(min(0.45, 0.25 * top_cred + 0.15), 4)
    cited = [ev[i] for i in cited_indices]
    avg_cred = sum(getattr(e, "credibility", 0.5) for e in cited) / len(cited)
    avg_sim = sum(max(0.0, min(1.0, getattr(e, "score", 0.5))) for e in cited) / len(cited)
    coverage_bonus = min(1.0, len(cited) / 2.0)  # 2+ cited items = full coverage bonus
    conflict_penalty = 0.15 if ("supports" in stances and "refutes" in stances) else 0.0
    score = 0.45 * avg_cred + 0.35 * avg_sim + 0.20 * coverage_bonus - conflict_penalty
    return round(max(0.0, min(0.99, score)), 4)


def verdict_card(r):
    label = r.effective_label
    text, colour, soft = VERDICT[label]
    pct = int(round(r.confidence * 100))
    ev_pct = int(round(evidence_strength(r) * 100))
    ev_color = "#1f8f5f" if ev_pct >= 70 else ("#c57b1b" if ev_pct >= 45 else "#c0475e")
    ev_bar = (
        f'<div style="margin-top:.65rem">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;font-size:.78rem;color:var(--muted);margin-bottom:.25rem">'
        f'<span>Evidence grounding</span><b style="color:{ev_color}">{ev_pct}%</b></div>'
        f'<div style="height:7px;border-radius:99px;background:rgba(43,39,48,.10);overflow:hidden">'
        f'<div style="width:{ev_pct}%;height:100%;border-radius:99px;background:{ev_color}"></div>'
        f'</div></div>'
    )
    warn = ""
    if r.abstained:
        warn = (f'<div class="warn">The model leaned <b>{esc(r.label.replace("_", " ").title())}</b>, but its calibrated '
                "confidence is below the abstention threshold, so TruthLens will not give a firm verdict.</div>")
    fallback_badge = ""
    if getattr(r, "provider", "gemini") != "gemini":
        fb_name = getattr(r, "model", "") or os.getenv("OPENAI_MODEL") or "fallback"
        fallback_badge = (f'<div style="margin-top:.7rem"><span class="pill" '
                          f'style="background:rgba(224,102,143,.18);border:1px solid rgba(224,102,143,.45);color:#c0475e;'
                          f'font-size:.78rem;font-weight:500;padding:.28rem .8rem">'
                          f'Answered by fallback model: {esc(fb_name)}, uncalibrated</span></div>')

    calls_label = "Gemini calls" if getattr(r, "provider", "gemini") == "gemini" else "LLM calls"
    cal_label = "calibrated" if getattr(r, "calibrated", True) else "raw"
    ring_html = (f'<div class="ring" style="--p:{pct};--c:{colour}">'
                 f'<span style="display:flex;flex-direction:column;align-items:center;justify-content:center;line-height:1">'
                 f'<b>{pct}%</b><small style="font-size:.56rem;font-weight:400;color:var(--muted);margin-top:2px">{cal_label}</small>'
                 f'</span></div>')
    if getattr(r, "calibrated", True):
        conf_chip = f'<span class="chip">Calibrated <b>{pct}%</b> · Raw <b>{r.raw_confidence:.0%}</b></span>'
    else:
        conf_chip = f'<span class="chip">Model confidence <b>{r.raw_confidence:.0%} (raw)</b></span>'

    chips = (f'<div class="chips">{conf_chip}'
             f'<span class="chip">Evidence strength <b>{ev_pct}%</b></span>'
             f'<span class="chip">Debate <b>{"triggered" if r.debated else "not needed"}</b></span>'
             f'<span class="chip">{calls_label} <b>{r.api_calls}</b></span>'
             f'<span class="chip">Language <b>{esc(r.lang)}</b></span></div>')
    return (f'<div class="glass"><div class="verdict">{ring_html}'
            f'<div style="flex:1;min-width:240px"><span class="pill" style="color:{colour};background:{soft}">{text}</span>'
            f'<p class="claim">{esc(r.claim)}</p>{fallback_badge}{ev_bar}</div></div>{warn}{chips}</div>')


def subclaims_html(subs):
    rows = []
    for s in subs:
        _, colour, _ = VERDICT[s.label]
        reason = f'<br><small style="color:#82798a">{esc(s.reason)}</small>' if s.reason else ""
        rows.append(f'<div class="sub"><span class="dot" style="background:{colour}"></span>'
                    f'<div>{esc(s.text)}<br><small style="color:{colour}">{VERDICT[s.label][0]} · {s.confidence:.0%}</small>{reason}</div></div>')
    return "".join(rows)


def evidence_html(evidence):
    rows = []
    for i, e in enumerate(evidence):
        snippet = esc(e.text[:260]) + ("…" if len(e.text) > 260 else "")
        rows.append(f'<div class="ev"><a href="{esc(e.url)}" target="_blank">[{i}] {esc(e.title or e.url)}</a> '
                    f'<span class="chip" style="padding:.1rem .6rem">{esc(e.source)} · credibility {e.credibility:.2f}</span>'
                    f'<small>{snippet}</small></div>')
    return "".join(rows)


def debate_html(d):
    s, f = d["supporter"], d["refuter"]
    return (f'<div class="bubble"><b>Supporter</b> · strength {s["strength"]:.0%}<br>{esc(s["argument"])}</div>'
            f'<div class="bubble"><b>Refuter</b> · strength {f["strength"]:.0%}<br>{esc(f["argument"])}</div>')


_CLOCK_JS = """
<script>
(function () {
  var P = window.parent, doc = P.document;
  var el = doc.getElementById('tl-clock');
  if (!el) {
    el = doc.createElement('div'); el.id = 'tl-clock';
    el.innerHTML =
      '<svg width="25" height="25" viewBox="0 0 34 34">' +
      '<circle cx="17" cy="17" r="15.5" fill="#fff" fill-opacity=".85" stroke="#c9b2f2" stroke-width="2"/>' +
      '<circle cx="17" cy="3.6" r="1" fill="#f0876e"/><circle cx="30.4" cy="17" r="1" fill="#c9b2f2"/>' +
      '<circle cx="17" cy="30.4" r="1" fill="#c9b2f2"/><circle cx="3.6" cy="17" r="1" fill="#c9b2f2"/>' +
      '<line id="tl-h" x1="17" y1="17" x2="17" y2="10" stroke="#f0876e" stroke-width="2.6" stroke-linecap="round"/>' +
      '<line id="tl-m" x1="17" y1="17" x2="17" y2="6" stroke="#2b2730" stroke-width="1.9" stroke-linecap="round"/>' +
      '<line id="tl-s" x1="17" y1="19" x2="17" y2="5" stroke="#e0668f" stroke-width="1" stroke-linecap="round"/>' +
      '<circle cx="17" cy="17" r="1.8" fill="#e0668f"/></svg>' +
      '<div><div class="t" id="tl-time"></div><div class="d" id="tl-date"></div></div>';
    doc.body.appendChild(el);
  }
  function greeting(h) {
    if (h >= 5 && h < 12) return 'Good morning';
    if (h >= 12 && h < 17) return 'Good afternoon';
    if (h >= 17 && h < 21) return 'Good evening';
    return 'Good night';
  }
  function tick() {
    var d = new Date(), h = d.getHours(), m = d.getMinutes(), s = d.getSeconds();
    doc.getElementById('tl-time').textContent =
      d.toLocaleTimeString([], {hour: '2-digit', minute: '2-digit', second: '2-digit'});
    doc.getElementById('tl-date').textContent =
      d.toLocaleDateString([], {weekday: 'short', day: 'numeric', month: 'short'});
    doc.getElementById('tl-h').setAttribute('transform', 'rotate(' + (((h % 12) + m / 60) * 30) + ' 17 17)');
    doc.getElementById('tl-m').setAttribute('transform', 'rotate(' + ((m + s / 60) * 6) + ' 17 17)');
    doc.getElementById('tl-s').setAttribute('transform', 'rotate(' + (s * 6) + ' 17 17)');
    var g = doc.getElementById('tl-greet');
    if (g) { var txt = greeting(h); if (g.textContent !== txt) g.textContent = txt; }
  }
  tick();
  if (P.__tlTimer) P.clearInterval(P.__tlTimer);
  P.__tlTimer = P.setInterval(tick, 1000);
})();
</script>
"""


def live_clock():
    """Corner watch + greeting that follows the visitor's own local time (runs in the browser)."""
    st.iframe(_CLOCK_JS, height=1, alt="tl-clock")

