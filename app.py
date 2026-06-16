import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import requests
import json
import random
import os
import time
import re
import hashlib
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv

def clean_text(text: str) -> str:
    """Strip HTML and replace Unicode chars unsupported by fpdf2's Helvetica (Latin-1 only)."""
    text = re.sub(r"<[^>]+>", "", str(text))
    for char, rep in {
        "\u2014": "-", "\u2013": "-",   # em/en dash
        "\u2018": "'", "\u2019": "'",   # curly single quotes
        "\u201c": '"', "\u201d": '"',   # curly double quotes
        "\u2026": "...",                # ellipsis
        "\u2022": "-", "\u00b7": "-",  # bullets
        "\u00ae": "(R)", "\u00a9": "(C)",
        "\u00b0": " deg", "\u00d7": "x", "\u00f7": "/",
    }.items():
        text = text.replace(char, rep)
    return text.encode("latin-1", errors="ignore").decode("latin-1")

load_dotenv()

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Voice of Customer AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Styling ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .main { background-color: #0f1117; }
    .block-container { padding-top: 2rem; padding-bottom: 2rem; max-width: 1100px; }

    /* Header */
    .voc-header {
        background: linear-gradient(135deg, #0f2a4a 0%, #1a1f2e 100%);
        border-radius: 12px;
        padding: 2rem 2.5rem;
        margin-bottom: 1.5rem;
        border: 1px solid #1e3a5f;
    }
    .voc-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #f0f9ff;
        letter-spacing: -0.5px;
        margin: 0;
    }
    .voc-tagline {
        color: #7dd3fc;
        font-size: 1rem;
        margin-top: 0.3rem;
        font-weight: 400;
    }

    /* Metric cards */
    .metric-card {
        background: #1a1f2e;
        border-radius: 10px;
        padding: 1.2rem 1.5rem;
        border: 1px solid #2d3748;
        text-align: center;
    }
    .metric-number { font-size: 2.2rem; font-weight: 700; line-height: 1; }
    .metric-label { font-size: 0.75rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.08em; margin-top: 0.4rem; }

    /* Section headers */
    .section-title {
        font-size: 0.7rem;
        letter-spacing: 0.2em;
        text-transform: uppercase;
        color: #475569;
        font-weight: 600;
        margin-bottom: 0.8rem;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid #1e293b;
    }

    /* Theme cards */
    .theme-card {
        background: #1a1f2e;
        border-radius: 8px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.5rem;
        border: 1px solid #2d3748;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }

    /* Feature rows */
    .feature-row {
        background: #1a1f2e;
        border-radius: 8px;
        padding: 0.9rem 1.2rem;
        margin-bottom: 0.5rem;
        border: 1px solid #2d3748;
        display: flex;
        align-items: center;
        gap: 1rem;
    }

    /* Pain point rows */
    .pain-card {
        background: #1a1f2e;
        border-radius: 8px;
        padding: 0.9rem 1.2rem;
        margin-bottom: 0.5rem;
        border-left: 4px solid;
        border-top: 1px solid #2d3748;
        border-right: 1px solid #2d3748;
        border-bottom: 1px solid #2d3748;
    }

    /* Summary box */
    .summary-box {
        background: linear-gradient(135deg, #0f2a4a 0%, #0c1628 100%);
        border: 1px solid #1e3a5f;
        border-radius: 12px;
        padding: 1.8rem 2rem;
    }
    .summary-headline {
        font-size: 1.1rem;
        font-weight: 600;
        color: #f0f9ff;
        line-height: 1.5;
        margin-bottom: 1.2rem;
    }

    /* Badges */
    .badge {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 20px;
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .badge-positive  { background: #052e1630; color: #4ade80; border: 1px solid #16a34a50; }
    .badge-negative  { background: #450a0a30; color: #f87171; border: 1px solid #dc262650; }
    .badge-neutral   { background: #2d1b0030; color: #fbbf24; border: 1px solid #d9770650; }
    .badge-critical  { background: #450a0a50; color: #f87171; border: 1px solid #dc262680; }
    .badge-high      { background: #431a0050; color: #fb923c; border: 1px solid #ea580c50; }
    .badge-medium    { background: #2d1b0040; color: #fbbf24; border: 1px solid #d9770650; }
    .badge-high-pri  { background: #450a0a30; color: #f87171; border: 1px solid #dc262650; }
    .badge-medium-pri{ background: #2d1b0030; color: #fbbf24; border: 1px solid #d9770650; }
    .badge-low-pri   { background: #052e1620; color: #4ade80; border: 1px solid #16a34a40; }

    /* Action items */
    .action-item {
        background: #1a1f2e;
        border: 1px solid #2d3748;
        border-radius: 8px;
        padding: 0.8rem 1rem;
        margin-bottom: 0.5rem;
        display: flex;
        align-items: flex-start;
        gap: 0.8rem;
        color: #cbd5e1;
        font-size: 0.9rem;
    }
    .action-num {
        background: #0ea5e920;
        color: #38bdf8;
        border: 1px solid #0ea5e940;
        border-radius: 4px;
        width: 22px;
        height: 22px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.7rem;
        font-weight: 700;
        flex-shrink: 0;
    }

    /* Filter pills */
    div[data-testid="stHorizontalBlock"] .stButton button {
        border-radius: 20px !important;
        font-size: 0.75rem !important;
        padding: 0.3rem 0.9rem !important;
    }

    /* Upload area */
    [data-testid="stFileUploader"] {
        background: #1a1f2e;
        border-radius: 10px;
        border: 2px dashed #334155;
        padding: 1rem;
    }

    /* Confidence warning */
    .confidence-note {
        background: #2d1b0040;
        border: 1px solid #d9770640;
        border-radius: 8px;
        padding: 0.7rem 1rem;
        color: #fbbf24;
        font-size: 0.82rem;
        margin-top: 0.8rem;
    }

    /* Evidence quote cards */
    .quote-card {
        background: #0f172a;
        border-left: 3px solid #334155;
        border-radius: 0 6px 6px 0;
        padding: 0.55rem 0.9rem;
        margin: 0.3rem 0 0.3rem 1.2rem;
        color: #94a3b8;
        font-size: 0.82rem;
        font-style: italic;
        line-height: 1.5;
    }

    /* Confidence dots on theme cards */
    .conf-high   { color: #4ade80; font-size: 0.72rem; }
    .conf-medium { color: #fbbf24; font-size: 0.72rem; }
    .conf-low    { color: #f87171; font-size: 0.72rem; }

    /* Hide Streamlit branding */
    #MainMenu, footer, header { visibility: hidden; }
    .stDeployButton { display: none; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# CONSTANTS
# ══════════════════════════════════════════════════════════════════════════════

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

# Each model has an id and json_mode flag — only json_mode:True models get
# response_format:json_object in the payload (others reject it with HTTP 400)
MODELS = [
    {"id": "openai/gpt-oss-120b:free",               "json_mode": True},
    {"id": "openai/gpt-oss-20b:free",                "json_mode": True},
    {"id": "meta-llama/llama-3.3-70b-instruct:free", "json_mode": True},
    {"id": "meta-llama/llama-3.1-8b-instruct:free",  "json_mode": True},
    {"id": "google/gemma-3-27b-it:free",             "json_mode": False},
    {"id": "google/gemma-4-31b-it:free",             "json_mode": False},
    {"id": "mistralai/mistral-7b-instruct:free",     "json_mode": False},
    {"id": "nvidia/nemotron-3-super:free",           "json_mode": False},
    {"id": "z-ai/glm-4.5-air:free",                 "json_mode": False},
    {"id": "openrouter/free",                        "json_mode": False},
]

CHUNK_SIZE  = 50    # entries per parallel chunk
MAX_WORKERS = 5     # concurrent threads
MAX_ENTRIES = 500   # hard cap before random sampling

SOURCE_TYPES = ["app_review", "support_ticket", "survey_response", "feature_request", "nps_comment", "general"]
SOURCE_LABELS = {
    "app_review": "App Reviews",
    "support_ticket": "Support Tickets",
    "survey_response": "Survey Responses",
    "feature_request": "Feature Requests",
    "nps_comment": "NPS Comments",
    "general": "General",
}

SEVERITY_COLORS = {"critical": "#ef4444", "high": "#f97316", "medium": "#f59e0b"}
SENTIMENT_COLORS = {"positive": "#22c55e", "neutral": "#f59e0b", "negative": "#ef4444"}


# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE INIT
# ══════════════════════════════════════════════════════════════════════════════

def init_state():
    defaults = {
        "voc_raw_data":         None,
        "voc_feedback_col":     None,
        "voc_source_col":       None,
        "voc_date_col":         None,
        "voc_analysis_result":  None,
        "voc_filtered_results": {},
        "voc_active_filter":    "all",
        "voc_analysis_running": False,
        "voc_error_message":    None,
        "voc_file_name":        None,
        # provider settings
        "voc_provider":         "openrouter",
        "voc_custom_key":       "",
        "voc_custom_model":     "",
        # result cache: hash -> result dict (instant re-runs on same file)
        "voc_result_cache":     {},
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════

def render_sidebar():
    with st.sidebar:
        st.markdown("### ⚙️ LLM Provider")
        provider = st.selectbox(
            "Provider",
            ["openrouter", "openai", "anthropic", "groq"],
            index=["openrouter","openai","anthropic","groq"].index(
                st.session_state.voc_provider),
            help="Choose which API to call for analysis",
        )
        st.session_state.voc_provider = provider

        custom_key = st.text_input(
            "API Key (overrides .env)",
            value=st.session_state.voc_custom_key,
            type="password",
            placeholder={"openrouter":"sk-or-...","openai":"sk-...","anthropic":"sk-ant-...","groq":"gsk_..."}.get(provider,""),
        )
        st.session_state.voc_custom_key = custom_key

        custom_model = st.text_input(
            "Model override (optional)",
            value=st.session_state.voc_custom_model,
            placeholder={"openrouter":"openai/gpt-oss-120b:free","openai":"gpt-4o-mini","anthropic":"claude-3-haiku-20240307","groq":"llama3-70b-8192"}.get(provider,""),
        )
        st.session_state.voc_custom_model = custom_model

        st.markdown("---")
        st.markdown("### 🗄️ Cache")
        n_cached = len(st.session_state.voc_result_cache)
        st.caption(f"{n_cached} result(s) cached — same file reruns are instant.")
        if st.button("🗑️ Clear cache", use_container_width=True):
            st.session_state.voc_result_cache = {}
            st.toast("Cache cleared")


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def detect_feedback_column(df: pd.DataFrame) -> str | None:
    """Auto-detect the feedback column by name priority, then by avg length."""
    cols = [c.lower().strip() for c in df.columns]
    priority = ["feedback", "comment", "review", "text", "response", "message", "description", "body", "note"]
    for kw in priority:
        for i, col in enumerate(cols):
            if kw in col:
                return df.columns[i]
    # Fallback: column with longest average string length
    text_cols = df.select_dtypes(include="object").columns
    if len(text_cols) == 0:
        return None
    avg_lens = {col: df[col].dropna().astype(str).str.len().mean() for col in text_cols}
    return max(avg_lens, key=avg_lens.get)


def detect_source_column(df: pd.DataFrame) -> str | None:
    cols = [c.lower().strip() for c in df.columns]
    for kw in ["type", "source", "channel", "category"]:
        for i, col in enumerate(cols):
            if kw in col:
                return df.columns[i]
    return None


def detect_date_column(df: pd.DataFrame) -> str | None:
    """Auto-detect a date/timestamp column."""
    for kw in ["date", "time", "created", "submitted", "timestamp", "at"]:
        for i, col in enumerate([c.lower().strip() for c in df.columns]):
            if kw in col:
                try:
                    pd.to_datetime(df[df.columns[i]].dropna().head(5))
                    return df.columns[i]
                except Exception:
                    pass
    return None


def df_hash(df: pd.DataFrame, feedback_col: str) -> str:
    """Stable hash of feedback content — used as cache key."""
    content = "".join(df[feedback_col].dropna().astype(str).tolist())
    return hashlib.md5(content.encode()).hexdigest()[:16]


def find_evidence(df: pd.DataFrame, keyword: str, n: int = 4) -> list[str]:
    """Return up to n raw feedback entries containing the keyword."""
    fb_col = st.session_state.voc_feedback_col
    if not fb_col or fb_col not in df.columns:
        return []
    mask = df[fb_col].dropna().astype(str).str.lower().str.contains(
        re.escape(keyword.lower()), regex=True)
    return df[fb_col][mask].dropna().astype(str).tolist()[:n]


def get_filtered_df(df: pd.DataFrame) -> pd.DataFrame:
    """Return subset of df matching the active source filter."""
    f = st.session_state.voc_active_filter
    src_col = st.session_state.voc_source_col
    if f == "all" or src_col is None:
        return df
    return df[df[src_col].str.lower().str.strip() == f].copy()


def get_active_result() -> dict:
    """Return the AI result for the currently active filter.
    Falls back to the full result if no filtered result is cached yet."""
    f = st.session_state.voc_active_filter
    if f == "all":
        return st.session_state.voc_analysis_result or {}
    cache = st.session_state.get("voc_filtered_results", {})
    if f in cache:
        return cache[f]
    # Not yet analysed — return full result with a flag
    full = st.session_state.voc_analysis_result or {}
    return {**full, "_needs_filter_analysis": True, "_filter": f}


def get_filtered_metrics(df: pd.DataFrame) -> dict:
    """Compute sentiment counts directly from raw text — instant, no AI call.
    Uses simple keyword heuristics as a fast proxy."""
    fb_col = st.session_state.voc_feedback_col
    if fb_col is None or fb_col not in df.columns:
        return {"positive": 0, "neutral": 0, "negative": 0}

    pos_kw = ["love","great","excellent","amazing","fantastic","perfect","best","fast","clean","useful","helpful","good","nice","smooth","easy","happy","satisfied","impressed","reliable","works well","5 star","recommend"]
    neg_kw = ["crash","bug","broken","fail","slow","error","issue","problem","can't","cannot","doesn't work","not working","terrible","awful","horrible","frustrating","disappointing","useless","lost","stuck","freeze","timeout","blank","missing","wrong","bad","poor"]

    texts = df[fb_col].dropna().astype(str).str.lower().tolist()
    pos = sum(1 for t in texts if any(k in t for k in pos_kw))
    neg = sum(1 for t in texts if any(k in t for k in neg_kw))
    # Avoid double-counting: if both match, call it neutral
    both = sum(1 for t in texts if any(k in t for k in pos_kw) and any(k in t for k in neg_kw))
    pos -= both
    neg -= both
    neu = len(texts) - pos - neg
    return {"positive": max(0,pos), "neutral": max(0,neu), "negative": max(0,neg)}


def _snapshot_cfg() -> dict:
    """Capture all session-state values needed by API calls into a plain dict.
    MUST be called on the main thread; the returned dict is safe to pass to workers."""
    return {
        "provider":     st.session_state.get("voc_provider", "openrouter"),
        "custom_key":   st.session_state.get("voc_custom_key", ""),
        "custom_model": st.session_state.get("voc_custom_model", ""),
    }


def _get_key(cfg: dict) -> str:
    if cfg.get("custom_key"):
        return cfg["custom_key"]
    env_map = {
        "openrouter": "OPENROUTER_API_KEY",
        "openai":     "OPENAI_API_KEY",
        "anthropic":  "ANTHROPIC_API_KEY",
        "groq":       "GROQ_API_KEY",
    }
    return os.getenv(env_map.get(cfg.get("provider","openrouter"), "OPENROUTER_API_KEY"), "").strip()


def call_api(system_prompt: str, user_prompt: str, cfg: dict) -> str | None:
    """Thread-safe API dispatcher. cfg must be pre-built via _snapshot_cfg() on the main thread."""
    provider = cfg.get("provider", "openrouter")
    if provider == "openai":
        return _call_compat("https://api.openai.com/v1/chat/completions",
                            cfg.get("custom_model") or "gpt-4o-mini",
                            system_prompt, user_prompt, cfg)
    elif provider == "groq":
        return _call_compat("https://api.groq.com/openai/v1/chat/completions",
                            cfg.get("custom_model") or "llama3-70b-8192",
                            system_prompt, user_prompt, cfg)
    elif provider == "anthropic":
        return _call_anthropic(system_prompt, user_prompt, cfg)
    else:
        return _call_openrouter(system_prompt, user_prompt, cfg)


def _call_compat(url: str, model: str, sys_p: str, usr_p: str, cfg: dict) -> str | None:
    key = _get_key(cfg)
    if not key:
        return None
    try:
        r = requests.post(url,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "temperature": 0.2, "max_tokens": 2000,
                  "messages": [{"role":"system","content":sys_p},{"role":"user","content":usr_p}]},
            timeout=60)
        if not r.ok:
            return None
        return r.json().get("choices",[{}])[0].get("message",{}).get("content","") or None
    except Exception:
        return None


def _call_anthropic(sys_p: str, usr_p: str, cfg: dict) -> str | None:
    key = _get_key(cfg)
    if not key:
        return None
    model = cfg.get("custom_model") or "claude-3-haiku-20240307"
    try:
        r = requests.post("https://api.anthropic.com/v1/messages",
            headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                     "Content-Type": "application/json"},
            json={"model": model, "max_tokens": 2000, "system": sys_p,
                  "messages": [{"role":"user","content":usr_p}]},
            timeout=60)
        if not r.ok:
            return None
        return r.json().get("content",[{}])[0].get("text","") or None
    except Exception:
        return None


def _call_openrouter(sys_p: str, usr_p: str, cfg: dict) -> str | None:
    """Try each model in order; returns content string or None. Fully thread-safe."""
    key = _get_key(cfg)
    if not key:
        return None

    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://localhost",
        "X-Title": "Voice of Customer AI",
    }

    models_to_try = MODELS.copy()
    if cfg.get("custom_model"):
        models_to_try = [{"id": cfg["custom_model"], "json_mode": True}] + models_to_try

    errors = []
    for m in models_to_try:
        payload = {
            "model": m["id"],
            "messages": [{"role":"system","content":sys_p}, {"role":"user","content":usr_p}],
            "temperature": 0.2,
            "max_tokens": 2000,
        }
        if m["json_mode"]:
            payload["response_format"] = {"type": "json_object"}
        try:
            r = requests.post(OPENROUTER_API_URL, headers=headers, json=payload, timeout=60)
            if not r.ok:
                try:    emsg = r.json().get("error",{}).get("message", r.text[:150])
                except: emsg = r.text[:150]
                errors.append(f"{m['id']} → {r.status_code}: {emsg}")
                if r.status_code == 429:
                    time.sleep(1)
                continue
            content = r.json().get("choices",[{}])[0].get("message",{}).get("content","")
            if not content:
                errors.append(f"{m['id']} → empty response")
                continue
            return content
        except requests.exceptions.Timeout:
            errors.append(f"{m['id']} → timeout")
        except Exception as e:
            errors.append(f"{m['id']} → {type(e).__name__}: {str(e)[:80]}")

    # Return errors as a sentinel so run_analysis can surface them on the main thread
    return json.dumps({"__errors__": errors})


# ══════════════════════════════════════════════════════════════════════════════
# SYNTHETIC DATA GENERATOR
# ══════════════════════════════════════════════════════════════════════════════

def generate_synthetic_data(n: int = 300) -> pd.DataFrame:
    templates = {
        "app_review": {
            "positive": [
                "Love the new update, so much faster now!",
                "Really clean interface, great job team.",
                "5 stars, does exactly what I need.",
                "Best app in its category by far.",
                "The recent performance improvements are noticeable.",
                "Finally an app that doesn't crash constantly.",
                "Intuitive design, my team picked it up immediately.",
                "Customer support was super helpful when I had an issue.",
            ],
            "negative": [
                "App crashes every time I try to checkout.",
                "Login stopped working after the last update.",
                "Terrible performance on older iPhones.",
                "Three stars because the search is painfully slow.",
                "Still no dark mode in 2024? Come on.",
                "The onboarding is confusing for new users.",
                "Lost all my data after updating to the latest version.",
                "Notifications don't work half the time.",
            ],
        },
        "support_ticket": {
            "positive": [
                "Issue resolved quickly, thanks for the fast response.",
                "Support team was very professional.",
            ],
            "negative": [
                "Can't reset my password, the link expires too fast.",
                "OTP never arrives on my number.",
                "Been waiting 3 days for a response.",
                "Checkout keeps timing out and I'm losing orders.",
                "Two-factor auth keeps locking me out of my own account.",
                "The export button does nothing when I click it.",
                "Dashboard won't load on Safari.",
                "I keep getting logged out randomly.",
            ],
        },
        "survey_response": {
            "positive": [
                "Overall very satisfied with the product.",
                "Would definitely recommend to colleagues.",
                "The analytics features save me hours each week.",
                "Very happy with how reliable it's been recently.",
            ],
            "neutral": [
                "It's fine, does the job most of the time.",
                "Average product, nothing special but nothing broken.",
                "Works okay but could use some polish.",
                "I use it daily but there are definitely rough edges.",
            ],
            "negative": [
                "The mobile experience lags way behind the desktop.",
                "Would give higher score if dark mode was available.",
                "Needs better CSV export functionality.",
                "Search needs serious improvement.",
                "Onboarding took me way longer than it should have.",
            ],
        },
        "feature_request": {
            "neutral": [
                "Please add dark mode, so many of us want this.",
                "Would love an export to Excel feature.",
                "Can you add a mobile app? The web version is hard to use on phone.",
                "Better search with filters would be amazing.",
                "Please add bulk export functionality.",
                "Would be great to have team collaboration features.",
                "An API so we can integrate with our tools would be fantastic.",
                "Dark mode is urgently needed for night-time use.",
                "Please add keyboard shortcuts for power users.",
                "Would love to see a Zapier integration.",
                "CSV export is missing and I really need it.",
                "Push notifications would be really useful.",
            ],
        },
        "nps_comment": {
            "positive": [
                "I recommend this to everyone on my team.",
                "Solid product, happy to promote it.",
            ],
            "neutral": [
                "Would recommend once the mobile app is improved.",
                "Maybe once dark mode is added.",
            ],
            "negative": [
                "Won't recommend until login reliability improves.",
                "Too many bugs for me to recommend right now.",
            ],
        },
    }

    rows = []
    source_weights = [0.30, 0.25, 0.20, 0.15, 0.10]
    sentiment_weights_by_source = {
        "app_review":      {"positive": 0.4, "negative": 0.6},
        "support_ticket":  {"positive": 0.15, "negative": 0.85},
        "survey_response": {"positive": 0.35, "neutral": 0.25, "negative": 0.40},
        "feature_request": {"neutral": 1.0},
        "nps_comment":     {"positive": 0.3, "neutral": 0.3, "negative": 0.4},
    }
    sources = list(templates.keys())

    import datetime as _dt
    today = _dt.date.today()

    for _ in range(n):
        source = random.choices(sources, weights=source_weights)[0]
        sw = sentiment_weights_by_source[source]
        sentiment = random.choices(list(sw.keys()), weights=list(sw.values()))[0]
        pool = templates[source].get(sentiment, templates[source].get("neutral", ["General feedback."]))
        text = random.choice(pool)
        days_ago = int(random.betavariate(1.5, 4) * 90)
        entry_date = today - _dt.timedelta(days=days_ago)
        rows.append({"feedback": text, "type": source, "date": entry_date.strftime("%Y-%m-%d")})

    return pd.DataFrame(rows)


# ══════════════════════════════════════════════════════════════════════════════
# AI ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════

SYSTEM_PROMPT = """You are a senior product analyst. Your job is to analyze customer feedback and return structured product insights.

CRITICAL RULES:
- Return ONLY a valid JSON object. No markdown. No backticks. No explanation. No preamble.
- Themes must be MECE (mutually exclusive, collectively exhaustive). If two issues are related, merge them under the broader category.
- Do NOT create generic themes like "General Feedback" or "Other Issues".
- Feature requests must be genuine user asks, not complaints reframed as requests.
- Pain points must be specific and actionable, not vague.
- All counts are approximate, not exact.
- The executive summary must use specific percentages and numbers, not vague language like "many users".
- Return plain text only.
- Never include HTML.
- Never include markdown.
- Fields must contain only text.

Return this exact JSON structure (no deviations):
{
  "sentiments": {
    "positive": <integer>,
    "neutral": <integer>,
    "negative": <integer>
  },
  "themes": [
    {
      "name": "<concise theme name, max 4 words>",
      "count": <integer>,
      "sentiment": "<positive|neutral|negative>",
      "icon": "<single relevant emoji>"
    }
  ],
  "features": [
    {
      "rank": <integer starting at 1>,
      "name": "<feature name, max 5 words>",
      "votes": <integer>,
      "priority": "<high|medium|low>",
      "example": "<one representative quote under 80 chars>"
    }
  ],
  "painPoints": [
    {
      "issue": "<specific, actionable issue description>",
      "severity": "<critical|high|medium>",
      "count": <integer>
    }
  ],
  "summary": {
    "headline": "<single sentence, max 20 words, most important finding>",
    "topComplaint": "<2-3 sentences with specific context>",
    "topRequest": "<1-2 sentences with demand signal size>",
    "frustrationArea": "<where in the user journey frustration concentrates>",
    "actions": [
      "<sprint-ready action, max 15 words>",
      "<sprint-ready action, max 15 words>",
      "<sprint-ready action, max 15 words>",
      "<sprint-ready action, max 15 words>",
      "<sprint-ready action, max 15 words>"
    ],
    "lowConfidence": <true if fewer than 50 entries, else false>
  }
}"""


SYSTEM_PROMPT = """You are a senior product analyst. Your job is to analyze customer feedback and return structured product insights.

CRITICAL RULES:
- Return ONLY a valid JSON object. No markdown. No backticks. No explanation. No preamble.
- Themes must be MECE (mutually exclusive, collectively exhaustive). If two issues are related, merge them under the broader category.
- Do NOT create generic themes like "General Feedback" or "Other Issues".
- Feature requests must be genuine user asks, not complaints reframed as requests.
- Pain points must be specific and actionable, not vague.
- All counts are approximate, not exact.
- The executive summary must use specific percentages and numbers, not vague language like "many users".
- Return plain text only. Never include HTML. Never include markdown.
- For each theme and painPoint, include a "keywords" array of 1-3 short searchable words that appear in that feedback.

Return this exact JSON structure (no deviations):
{
  "sentiments": {"positive": <int>, "neutral": <int>, "negative": <int>},
  "themes": [
    {"name": "<max 4 words>", "count": <int>, "sentiment": "<positive|neutral|negative>",
     "icon": "<emoji>", "keywords": ["<word1>","<word2>"]}
  ],
  "features": [
    {"rank": <int>, "name": "<max 5 words>", "votes": <int>,
     "priority": "<high|medium|low>", "example": "<quote under 80 chars>"}
  ],
  "painPoints": [
    {"issue": "<specific actionable description>", "severity": "<critical|high|medium>",
     "count": <int>, "keywords": ["<word1>","<word2>"]}
  ],
  "summary": {
    "headline": "<single sentence, max 20 words, most important finding>",
    "topComplaint": "<2-3 sentences with specific context>",
    "topRequest": "<1-2 sentences with demand signal size>",
    "frustrationArea": "<where in the user journey frustration concentrates>",
    "actions": ["<sprint-ready action max 15 words>","<action>","<action>","<action>","<action>"],
    "lowConfidence": <true if fewer than 50 entries, else false>
  }
}"""


SYNTHESIS_PROMPT = """You are a senior product analyst. Synthesize these aggregated insights into ONE coherent executive summary.
Use only the data provided — do not invent new issues.

CRITICAL: Return ONLY a valid JSON object, no markdown, no preamble:
{
  "headline": "<single sentence, max 20 words, most important finding with real numbers>",
  "topComplaint": "<2-3 sentences with specific numbers and context>",
  "topRequest": "<1-2 sentences with demand signal size>",
  "frustrationArea": "<where in the user journey frustration concentrates>",
  "actions": ["<sprint-ready action>","<action>","<action>","<action>","<action>"]
}"""


def parse_json_response(raw: str) -> dict | None:
    """Strip markdown fences and parse JSON."""
    cleaned = raw.strip()
    for fence in ["```json", "```JSON", "```"]:
        cleaned = cleaned.replace(fence, "")
    cleaned = cleaned.strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end   = cleaned.rfind("}") + 1
        if start != -1 and end > start:
            try:
                return json.loads(cleaned[start:end])
            except Exception:
                pass
    return None


def _analyse_chunk(args):
    """Worker function — NO st.session_state access allowed here."""
    chunk_entries, chunk_idx, total_chunks, cfg = args
    numbered = "\n".join(f"{i+1}. {e.strip()}" for i, e in enumerate(chunk_entries))
    prompt   = (f"Analyze the following {len(chunk_entries)} customer feedback entries "
                f"(chunk {chunk_idx+1} of {total_chunks}):\n\n{numbered}")
    raw = call_api(SYSTEM_PROMPT, prompt, cfg)
    if not raw:
        return None
    # Check for error sentinel from _call_openrouter
    if raw.startswith('{"__errors__"'):
        return None
    result = parse_json_response(raw)
    if result is None:
        raw2 = call_api(SYSTEM_PROMPT + "\n\nIMPORTANT: Return ONLY the JSON object, nothing else.", prompt, cfg)
        if raw2 and not raw2.startswith('{"__errors__"'):
            result = parse_json_response(raw2)
    return result


def merge_chunk_results(chunks: list, total_entries: int) -> dict:
    sentiments   = {"positive": 0, "neutral": 0, "negative": 0}
    themes_map   = {}
    features_map = {}
    pain_map     = {}
    all_h, all_c, all_r, all_f, all_a = [], [], [], [], []

    for c in chunks:
        for k in sentiments:
            sentiments[k] += c.get("sentiments", {}).get(k, 0)
        for t in c.get("themes", []):
            key = t.get("name", "").lower().strip()
            if not key: continue
            if key in themes_map: themes_map[key]["count"] += t.get("count", 0)
            else:                 themes_map[key] = {**t}
        for f in c.get("features", []):
            key = f.get("name", "").lower().strip()
            if not key: continue
            if key in features_map: features_map[key]["votes"] += f.get("votes", 0)
            else:                   features_map[key] = {**f}
        for p in c.get("painPoints", []):
            key = p.get("issue", "").lower().strip()[:60]
            if not key: continue
            if key in pain_map: pain_map[key]["count"] += p.get("count", 0)
            else:               pain_map[key] = {**p}
        s = c.get("summary", {})
        if s.get("headline"):        all_h.append(s["headline"])
        if s.get("topComplaint"):    all_c.append(s["topComplaint"])
        if s.get("topRequest"):      all_r.append(s["topRequest"])
        if s.get("frustrationArea"): all_f.append(s["frustrationArea"])
        all_a.extend(s.get("actions", []))

    sorted_themes = sorted(themes_map.values(), key=lambda x: x["count"], reverse=True)[:8]
    sorted_feats  = sorted(features_map.values(), key=lambda x: x["votes"], reverse=True)[:8]
    for i, f in enumerate(sorted_feats, 1): f["rank"] = i
    sev_ord = {"critical": 0, "high": 1, "medium": 2}
    sorted_pains = sorted(pain_map.values(),
                          key=lambda x: (sev_ord.get(x.get("severity","medium"),2), -x.get("count",0)))[:6]
    seen, unique_a = set(), []
    for a in all_a:
        if a.lower().strip() not in seen:
            seen.add(a.lower().strip()); unique_a.append(a)
        if len(unique_a) == 5: break

    return {
        "total": total_entries, "sentiments": sentiments,
        "themes": sorted_themes, "features": sorted_feats, "painPoints": sorted_pains,
        "summary": {
            "headline": all_h[0] if all_h else "",
            "topComplaint": all_c[0] if all_c else "",
            "topRequest":   all_r[0] if all_r else "",
            "frustrationArea": all_f[0] if all_f else "",
            "actions": unique_a, "lowConfidence": total_entries < 50,
        },
    }


def _synthesize_summary(merged: dict, cfg: dict) -> dict | None:
    """Final synthesis pass — send merged aggregates back to AI for accurate summary."""
    s = merged.get("sentiments", {})
    user_prompt = (
        f"Aggregated analysis from {merged.get('total',0)} feedback entries.\n"
        f"SENTIMENT: positive={s.get('positive',0)}, neutral={s.get('neutral',0)}, negative={s.get('negative',0)}\n\n"
        f"TOP THEMES: {json.dumps(merged.get('themes',[])[:8])}\n\n"
        f"TOP PAIN POINTS: {json.dumps(merged.get('painPoints',[])[:6])}\n\n"
        f"TOP FEATURE REQUESTS: {json.dumps(merged.get('features',[])[:6])}\n\n"
        "Write ONE coherent executive summary."
    )
    raw = call_api(SYNTHESIS_PROMPT, user_prompt, cfg)
    if not raw or raw.startswith('{"__errors__"'):
        return None
    return parse_json_response(raw)


def run_analysis(df: pd.DataFrame, feedback_col: str, progress_bar, status_text):
    # ── Cache check (main thread — safe) ──────────────────────────────────────
    h     = df_hash(df, feedback_col)
    cache = st.session_state.voc_result_cache
    if h in cache:
        progress_bar.progress(100)
        status_text.markdown("<p style='color:#4ade80;font-size:0.85rem;'>⚡ Loaded from cache!</p>",
                             unsafe_allow_html=True)
        return cache[h]

    # ── Snapshot config BEFORE spawning threads ────────────────────────────────
    cfg = _snapshot_cfg()

    # Validate key exists before wasting time chunking
    if not _get_key(cfg):
        provider = cfg.get("provider","openrouter")
        env_var  = {"openrouter":"OPENROUTER_API_KEY","openai":"OPENAI_API_KEY",
                    "anthropic":"ANTHROPIC_API_KEY","groq":"GROQ_API_KEY"}.get(provider,"OPENROUTER_API_KEY")
        st.session_state.voc_error_message = (
            f"No API key found for '{provider}'. "
            f"Add {env_var} to your .env file or enter it in the sidebar."
        )
        return None

    status_text.markdown("<p style='color:#7dd3fc;font-size:0.85rem;'>Preparing feedback…</p>",
                         unsafe_allow_html=True)
    progress_bar.progress(5)

    entries = df[feedback_col].dropna().astype(str).tolist()
    if len(entries) > MAX_ENTRIES:
        entries = random.sample(entries, MAX_ENTRIES)

    chunks       = [entries[i:i+CHUNK_SIZE] for i in range(0, len(entries), CHUNK_SIZE)]
    total_chunks = len(chunks)

    status_text.markdown(f"<p style='color:#7dd3fc;font-size:0.85rem;'>Running {total_chunks} parallel chunks…</p>",
                         unsafe_allow_html=True)

    completed     = 0
    chunk_results = [None] * total_chunks

    # cfg is a plain dict — safe to pass to worker threads
    with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, total_chunks)) as pool:
        future_map = {
            pool.submit(_analyse_chunk, (chunk, idx, total_chunks, cfg)): idx
            for idx, chunk in enumerate(chunks)
        }
        for future in as_completed(future_map):
            idx = future_map[future]
            try:
                chunk_results[idx] = future.result()
            except Exception as e:
                chunk_results[idx] = None
            completed += 1
            pct = 10 + int(72 * completed / total_chunks)
            progress_bar.progress(pct)
            status_text.markdown(f"<p style='color:#7dd3fc;font-size:0.85rem;'>✓ {completed}/{total_chunks} chunks complete…</p>",
                                  unsafe_allow_html=True)

    valid = [r for r in chunk_results if r is not None]
    if not valid:
        st.session_state.voc_error_message = (
            f"All {total_chunks} API calls failed for provider '{cfg.get('provider','openrouter')}'.\n"
            "Check your API key in the sidebar or .env file."
        )
        return None

    if len(valid) < total_chunks:
        status_text.markdown(f"<p style='color:#fbbf24;font-size:0.85rem;'>⚠ {total_chunks-len(valid)} chunk(s) failed — merging {len(valid)} results.</p>",
                              unsafe_allow_html=True)

    progress_bar.progress(85)
    status_text.markdown("<p style='color:#7dd3fc;font-size:0.85rem;'>Merging results…</p>",
                         unsafe_allow_html=True)
    merged = merge_chunk_results(valid, len(df))

    # Final synthesis pass for accurate cross-chunk summary
    if total_chunks > 1:
        progress_bar.progress(93)
        status_text.markdown("<p style='color:#7dd3fc;font-size:0.85rem;'>Synthesising final summary…</p>",
                             unsafe_allow_html=True)
        synth = _synthesize_summary(merged, cfg)
        if synth:
            merged["summary"] = {**synth, "lowConfidence": len(df) < 50}

    # Record which model was used (best-effort — from last successful chunk)
    st.session_state["model_used"] = cfg.get("custom_model") or cfg.get("provider","openrouter")

    progress_bar.progress(100)
    status_text.markdown("<p style='color:#4ade80;font-size:0.85rem;'>✓ Analysis complete</p>",
                         unsafe_allow_html=True)

    # Store in cache
    cache[h] = merged
    st.session_state.voc_result_cache = cache
    return merged


# ══════════════════════════════════════════════════════════════════════════════
# UI COMPONENTS
# ══════════════════════════════════════════════════════════════════════════════

def render_header():
    st.markdown("""
    <div class="voc-header">
        <div style="display:flex;align-items:center;gap:12px;">
            <span style="font-size:2rem;">🎯</span>
            <div>
                <p class="voc-title">Voice of Customer AI</p>
                <p class="voc-tagline">Transform thousands of customer feedback entries into actionable product insights</p>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_source_filter():
    df = st.session_state.voc_raw_data
    src_col = st.session_state.voc_source_col

    if df is None or src_col is None:
        return

    sources_in_data = df[src_col].str.lower().str.strip().unique().tolist()
    available = [s for s in SOURCE_TYPES if s in sources_in_data]

    if not available:
        return

    st.markdown("<p class='section-title'>Filter by Source</p>", unsafe_allow_html=True)

    filters = [("all", "All Sources")] + [(s, SOURCE_LABELS.get(s, s.title())) for s in available]
    cols = st.columns(len(filters))

    for i, (val, label) in enumerate(filters):
        active = st.session_state.voc_active_filter == val
        # Show count of entries for each source
        if val == "all":
            count = len(df)
        else:
            count = len(df[df[src_col].str.lower().str.strip() == val])
        btn_label = f"{'● ' if active else ''}{label} ({count})"
        if cols[i].button(btn_label, key=f"filter_{val}", use_container_width=True):
            st.session_state.voc_active_filter = val
            st.rerun()

    # If a non-"all" filter is active and not yet analysed, trigger analysis
    active_filter = st.session_state.voc_active_filter
    if active_filter != "all" and st.session_state.voc_analysis_result is not None:
        cache = st.session_state.get("voc_filtered_results", {})
        if active_filter not in cache:
            filtered_df = get_filtered_df(df)
            fb_col = st.session_state.voc_feedback_col
            if len(filtered_df) > 0:
                with st.spinner(f"Analysing {SOURCE_LABELS.get(active_filter, active_filter)} ({len(filtered_df)} entries)..."):
                    pb  = st.progress(0)
                    stxt = st.empty()
                    sub_result = run_analysis(filtered_df, fb_col, pb, stxt)
                    pb.empty()
                    stxt.empty()
                    if sub_result:
                        if "voc_filtered_results" not in st.session_state:
                            st.session_state.voc_filtered_results = {}
                        st.session_state.voc_filtered_results[active_filter] = sub_result
                        st.rerun()
                    else:
                        st.warning("Could not analyse this subset — showing full dataset results.")
            else:
                st.warning(f"No entries found for {SOURCE_LABELS.get(active_filter, active_filter)}.")

    st.markdown("---")


def render_metric_cards(result: dict):
    total = result.get("total", 0)
    s = result.get("sentiments", {})
    pos = s.get("positive", 0)
    neu = s.get("neutral", 0)
    neg = s.get("negative", 0)

    c1, c2, c3, c4 = st.columns(4)
    cards = [
        (c1, str(total),  "#f0f9ff", "Total Feedback"),
        (c2, str(pos),    "#4ade80", "Positive"),
        (c3, str(neg),    "#f87171", "Negative"),
        (c4, str(neu),    "#fbbf24", "Neutral"),
    ]
    for col, val, color, label in cards:
        col.markdown(f"""
        <div class="metric-card">
            <div class="metric-number" style="color:{color}">{val}</div>
            <div class="metric-label">{label}</div>
        </div>
        """, unsafe_allow_html=True)


def render_sentiment_chart(result: dict):
    s = result.get("sentiments", {})
    labels = ["Positive", "Neutral", "Negative"]
    values = [s.get("positive", 0), s.get("neutral", 0), s.get("negative", 0)]
    colors = ["#22c55e", "#f59e0b", "#ef4444"]

    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=0.55,
        marker=dict(colors=colors, line=dict(color="#0f1117", width=3)),
        textinfo="percent",
        textfont=dict(size=13, color="white", family="Inter"),
        hovertemplate="<b>%{label}</b><br>Count: %{value}<br>Share: %{percent}<extra></extra>",
    )])
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=20, b=20, l=10, r=10),
        legend=dict(font=dict(color="#94a3b8", size=12, family="Inter"), bgcolor="rgba(0,0,0,0)"),
        height=280,
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def render_themes(result: dict, df: pd.DataFrame = None):
    themes = result.get("themes", [])
    if not themes:
        st.info("No themes detected.")
        return

    max_count = max(t.get("count", 1) for t in themes)
    for t in themes:
        name      = t.get("name", "Unknown")
        count     = t.get("count", 0)
        sentiment = t.get("sentiment", "neutral").lower()
        icon      = t.get("icon", "📌")
        keywords  = t.get("keywords", [])
        bar_pct   = int((count / max_count) * 100) if max_count else 0
        color     = SENTIMENT_COLORS.get(sentiment, "#94a3b8")
        badge_cls = f"badge badge-{sentiment}"

        share = count / max_count if max_count else 0
        if share >= 0.6:   conf_label, conf_cls = "high confidence",  "conf-high"
        elif share >= 0.25: conf_label, conf_cls = "med confidence",  "conf-medium"
        else:               conf_label, conf_cls = "low confidence",  "conf-low"

        st.markdown(f"""
        <div class="theme-card">
            <div style="display:flex;align-items:center;gap:12px;flex:1;">
                <span style="font-size:1.4rem">{icon}</span>
                <div style="flex:1;">
                    <div style="color:#e2e8f0;font-size:0.9rem;font-weight:500;">{name}</div>
                    <div style="margin-top:6px;height:3px;background:#1e293b;border-radius:2px;">
                        <div style="width:{bar_pct}%;height:100%;background:{color};border-radius:2px;opacity:0.8;"></div>
                    </div>
                </div>
            </div>
            <div style="display:flex;align-items:center;gap:12px;flex-shrink:0;margin-left:16px;">
                <span class="{conf_cls}">● {conf_label}</span>
                <span style="color:#64748b;font-size:0.8rem;">{count} mentions</span>
                <span class="{badge_cls}">{sentiment}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        if df is not None:
            kw = keywords[0] if keywords else name.split()[0].lower()
            quotes = find_evidence(df, kw, n=4)
            if not quotes:
                for fallback in (keywords[1:] + name.lower().split()):
                    quotes = find_evidence(df, fallback, n=4)
                    if quotes: break
            if quotes:
                with st.expander(f"🔍 Show {len(quotes)} evidence quote(s) for \"{name}\""):
                    for q in quotes:
                        st.markdown(f'<div class="quote-card">{clean_text(q)}</div>',
                                    unsafe_allow_html=True)


def render_features(result: dict):
    features = result.get("features", [])
    if not features:
        st.info("No feature requests detected.")
        return

    for f in features:
        rank    = f.get("rank", "-")
        name    = f.get("name", "Unknown")
        votes   = f.get("votes", 0)
        priority= f.get("priority", "medium").lower()
        example = f.get("example", "")
        pri_map = {"high": "badge-high-pri", "medium": "badge-medium-pri", "low": "badge-low-pri"}
        badge_cls = f"badge {pri_map.get(priority, 'badge-medium-pri')}"

        st.markdown(f"""
        <div class="feature-row">
            <div style="color:#38bdf8;font-size:0.75rem;font-weight:700;min-width:24px;">#{rank}</div>
            <div style="flex:1;">
                <div style="color:#e2e8f0;font-size:0.9rem;font-weight:500;">{name}</div>
                {f'<div style="color:#64748b;font-size:0.78rem;margin-top:3px;font-style:italic;">"{example}"</div>' if example else ""}
            </div>
            <div style="display:flex;align-items:center;gap:10px;flex-shrink:0;">
                <span style="color:#64748b;font-size:0.8rem;">{votes} votes</span>
                <span class="{badge_cls}">{priority} priority</span>
            </div>
        </div>
        """, unsafe_allow_html=True)


def render_pain_points(result: dict, df: pd.DataFrame = None):
    pain_points = result.get("painPoints", [])
    if not pain_points:
        st.info("No critical pain points detected.")
        return

    for p in pain_points:
        issue    = p.get("issue", "Unknown issue")
        severity = p.get("severity", "medium").lower()
        count    = p.get("count", 0)
        keywords = p.get("keywords", [])
        color    = SEVERITY_COLORS.get(severity, "#f59e0b")
        badge_cls = f"badge badge-{severity}"

        st.markdown(f"""
        <div class="pain-card" style="border-left-color:{color};">
            <div style="display:flex;align-items:center;justify-content:space-between;">
                <div style="color:#cbd5e1;font-size:0.88rem;line-height:1.5;">{issue}</div>
                <div style="display:flex;align-items:center;gap:10px;flex-shrink:0;margin-left:16px;">
                    <span style="color:#64748b;font-size:0.78rem;">{count} reports</span>
                    <span class="{badge_cls}">{severity}</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        if df is not None:
            kw = keywords[0] if keywords else issue.split()[0].lower()
            quotes = find_evidence(df, kw, n=3)
            if not quotes:
                for fallback in (keywords[1:] + issue.lower().split()[:4]):
                    quotes = find_evidence(df, fallback, n=3)
                    if quotes: break
            if quotes:
                with st.expander(f"🔍 Show {len(quotes)} matching report(s)"):
                    for q in quotes:
                        st.markdown(f'<div class="quote-card">{clean_text(q)}</div>',
                                    unsafe_allow_html=True)


def render_executive_summary(result: dict):
    summary = result.get("summary", {})
    if not summary:
        st.info("Summary not available.")
        return

    headline = clean_text(summary.get("headline", ""))
    top_complaint = clean_text(summary.get("topComplaint", ""))
    top_request = clean_text(summary.get("topRequest", ""))
    frustration_area = clean_text(summary.get("frustrationArea", ""))
    actions = summary.get("actions", [])

    low_confidence = result.get("total", 0) < 50

    st.markdown("""
    <div class="summary-box">
        <p style="
            font-size:0.65rem;
            letter-spacing:0.2em;
            text-transform:uppercase;
            color:#38bdf8;
            margin-bottom:0.6rem;
            font-weight:600;">
            AI Executive Summary
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(
        f"<p class='summary-headline'>{headline}</p>",
        unsafe_allow_html=True
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### Top Complaint")
        st.info(top_complaint)

    with col2:
        st.markdown("### Top Request")
        st.info(top_request)

    with col3:
        st.markdown("### Friction Area")
        st.info(frustration_area)

    if low_confidence:
        st.warning(
            "Low confidence: fewer than 50 feedback entries analyzed."
        )

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown(
        "<p class='section-title'>// recommended actions</p>",
        unsafe_allow_html=True
    )

    for i, action in enumerate(actions, 1):
        st.markdown(f"""
        <div class="action-item">
            <div class="action-num">{i}</div>
            <div>{action}</div>
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# TREND & COMPARISON CHARTS
# ══════════════════════════════════════════════════════════════════════════════

def render_trend_chart(df: pd.DataFrame):
    date_col = st.session_state.get("voc_date_col")
    fb_col   = st.session_state.voc_feedback_col
    if not date_col or not fb_col:
        st.caption("💡 Add a `date` column to your CSV to unlock trend analysis.")
        return
    try:
        df2 = df.copy()
        df2["_date"] = pd.to_datetime(df2[date_col], errors="coerce")
        df2 = df2.dropna(subset=["_date"])
        if df2.empty:
            st.caption("No valid dates found in the date column.")
            return
        df2["_week"] = df2["_date"].dt.to_period("W").dt.start_time
        pos_kw = ["love","great","excellent","amazing","fantastic","best","useful","helpful","good","smooth","easy","happy","satisfied","recommend"]
        neg_kw = ["crash","bug","broken","fail","slow","error","issue","problem","can't","cannot","terrible","awful","horrible","frustrating","disappointing","bad","poor","stuck","freeze","timeout"]
        texts = df2[fb_col].dropna().astype(str).str.lower()
        df2["_pos"] = texts.apply(lambda t: int(any(k in t for k in pos_kw) and not any(k in t for k in neg_kw)))
        df2["_neg"] = texts.apply(lambda t: int(any(k in t for k in neg_kw) and not any(k in t for k in pos_kw)))
        df2["_neu"] = (1 - df2["_pos"] - df2["_neg"]).clip(lower=0)
        weekly = df2.groupby("_week")[["_pos","_neg","_neu"]].sum().reset_index()
        weekly.columns = ["Week","Positive","Negative","Neutral"]
        if len(weekly) < 2:
            st.caption("Need at least 2 weeks of dated data to show a trend.")
            return
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=weekly["Week"], y=weekly["Positive"], name="Positive",
            line=dict(color="#22c55e", width=2), fill="tozeroy", fillcolor="rgba(34,197,94,0.07)"))
        fig.add_trace(go.Scatter(x=weekly["Week"], y=weekly["Negative"], name="Negative",
            line=dict(color="#ef4444", width=2), fill="tozeroy", fillcolor="rgba(239,68,68,0.07)"))
        fig.add_trace(go.Scatter(x=weekly["Week"], y=weekly["Neutral"],  name="Neutral",
            line=dict(color="#f59e0b", width=1.5, dash="dot")))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(t=10,b=30,l=0,r=0), height=260, hovermode="x unified",
            legend=dict(font=dict(color="#94a3b8",size=11), bgcolor="rgba(0,0,0,0)"),
            xaxis=dict(showgrid=False, color="#475569"),
            yaxis=dict(showgrid=True, gridcolor="#1e293b", color="#475569"))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        if len(weekly) >= 4:
            half = len(weekly) // 2
            c1, c2, c3 = st.columns(3)
            c1.metric("Positive (recent vs prior)", int(weekly["Positive"].iloc[half:].sum()),
                      int(weekly["Positive"].iloc[half:].sum() - weekly["Positive"].iloc[:half].sum()))
            c2.metric("Negative (recent vs prior)", int(weekly["Negative"].iloc[half:].sum()),
                      int(weekly["Negative"].iloc[half:].sum() - weekly["Negative"].iloc[:half].sum()),
                      delta_color="inverse")
            c3.metric("Weeks of data", len(weekly))
    except Exception as e:
        st.warning(f"Could not render trend chart: {e}")


def render_source_comparison(df: pd.DataFrame):
    src_col = st.session_state.voc_source_col
    fb_col  = st.session_state.voc_feedback_col
    if not src_col or not fb_col:
        return
    pos_kw = ["love","great","excellent","amazing","best","useful","helpful","good","smooth","easy","happy","satisfied","recommend"]
    neg_kw = ["crash","bug","broken","fail","slow","error","issue","problem","can't","terrible","awful","horrible","frustrating","disappointing","bad","poor"]
    rows = []
    for src in df[src_col].dropna().unique():
        sub   = df[df[src_col] == src][fb_col].dropna().astype(str).str.lower().tolist()
        total = len(sub)
        if total == 0: continue
        pos  = sum(1 for t in sub if any(k in t for k in pos_kw) and not any(k in t for k in neg_kw))
        neg  = sum(1 for t in sub if any(k in t for k in neg_kw) and not any(k in t for k in pos_kw))
        rows.append({"Source": SOURCE_LABELS.get(str(src).lower().strip(), str(src)),
                     "Total": total,
                     "Positive %": round(100*pos/total,1),
                     "Neutral %":  round(100*(total-pos-neg)/total,1),
                     "Negative %": round(100*neg/total,1)})
    if not rows: return
    cdf = pd.DataFrame(rows).sort_values("Total", ascending=False)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=cdf["Source"], y=cdf["Positive %"], name="Positive", marker_color="#22c55e",
                         text=cdf["Positive %"].astype(str)+"%", textposition="inside",
                         textfont=dict(size=10,color="white")))
    fig.add_trace(go.Bar(x=cdf["Source"], y=cdf["Neutral %"],  name="Neutral",  marker_color="#f59e0b",
                         text=cdf["Neutral %"].astype(str)+"%",  textposition="inside",
                         textfont=dict(size=10,color="white")))
    fig.add_trace(go.Bar(x=cdf["Source"], y=cdf["Negative %"], name="Negative", marker_color="#ef4444",
                         text=cdf["Negative %"].astype(str)+"%", textposition="inside",
                         textfont=dict(size=10,color="white")))
    fig.update_layout(barmode="stack", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=10,b=10,l=0,r=0), height=280,
        legend=dict(font=dict(color="#94a3b8",size=11), bgcolor="rgba(0,0,0,0)"),
        xaxis=dict(showgrid=False, color="#475569"),
        yaxis=dict(showgrid=True, gridcolor="#1e293b", color="#475569", ticksuffix="%"))
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    st.dataframe(cdf[["Source","Total","Positive %","Neutral %","Negative %"]],
                 use_container_width=True, hide_index=True)


def build_pdf_report(result: dict, file_name: str = "") -> bytes:
    try:
        from fpdf import FPDF
    except ImportError:
        raise ImportError("fpdf2 not installed. Run: pip install fpdf2")

    summary  = result.get("summary", {})
    total    = result.get("total", 0)
    s        = result.get("sentiments", {})
    now_str  = datetime.now().strftime("%Y-%m-%d %H:%M")
    sev_rgb  = {"critical":(239,68,68),"high":(249,115,22),"medium":(245,158,11)}
    sent_rgb = {"positive":(34,197,94),"neutral":(245,158,11),"negative":(239,68,68)}

    class VocPDF(FPDF):
        def header(self):
            self.set_fill_color(15,26,47); self.rect(0,0,210,28,"F")
            self.set_font("Helvetica","B",15); self.set_text_color(240,249,255)
            self.set_xy(12,7); self.cell(0,8,"Voice of Customer AI - Analysis Report",ln=True)
            self.set_font("Helvetica","",8); self.set_text_color(125,211,252); self.set_x(12)
            self.cell(0,6,f"Generated {now_str}   |   Source: {file_name}   |   {total} entries",ln=True)
            self.ln(3)
        def footer(self):
            self.set_y(-12); self.set_font("Helvetica","",8)
            self.set_text_color(100,116,139); self.cell(0,8,f"Page {self.page_no()}",align="C")
        def sec(self, title):
            self.set_fill_color(26,31,46); self.set_text_color(56,189,248)
            self.set_font("Helvetica","B",8); self.set_x(10)
            self.cell(190,7,f"//  {title.upper()}",ln=True,fill=True); self.ln(2)
        def body(self, txt, color=(203,213,225), size=10):
            self.set_font("Helvetica","",size); self.set_text_color(*color)
            self.set_x(12); self.multi_cell(186,5.5,clean_text(str(txt))); self.ln(1)

    pdf = VocPDF(); pdf.set_auto_page_break(auto=True,margin=14); pdf.add_page()
    pdf.sec("Metrics")
    for val,lbl,rgb in [(str(total),"TOTAL FEEDBACK",(240,249,255)),
                        (str(s.get("positive",0)),"POSITIVE",(74,222,128)),
                        (str(s.get("negative",0)),"NEGATIVE",(248,113,113)),
                        (str(s.get("neutral",0)), "NEUTRAL", (251,191,36))]:
        pdf.set_font("Helvetica","B",20); pdf.set_text_color(*rgb); pdf.set_x(12)
    pdf.set_x(12)
    for val,_,rgb in [(str(total),"TOTAL FEEDBACK",(240,249,255)),(str(s.get("positive",0)),"POSITIVE",(74,222,128)),
                      (str(s.get("negative",0)),"NEGATIVE",(248,113,113)),(str(s.get("neutral",0)),"NEUTRAL",(251,191,36))]:
        pdf.set_font("Helvetica","B",20); pdf.set_text_color(*rgb); pdf.cell(46,10,val,border=0)
    pdf.ln(10); pdf.set_x(12)
    for _,lbl,_ in [(str(total),"TOTAL FEEDBACK",(240,249,255)),(str(s.get("positive",0)),"POSITIVE",(74,222,128)),
                    (str(s.get("negative",0)),"NEGATIVE",(248,113,113)),(str(s.get("neutral",0)),"NEUTRAL",(251,191,36))]:
        pdf.set_font("Helvetica","",7); pdf.set_text_color(100,116,139); pdf.cell(46,4,lbl,border=0)
    pdf.ln(8)
    pdf.sec("Executive Summary")
    pdf.set_font("Helvetica","B",11); pdf.set_text_color(240,249,255); pdf.set_x(12)
    pdf.multi_cell(186,6,clean_text(summary.get("headline",""))); pdf.ln(2)
    for label,key in [("Top Complaint","topComplaint"),("Top Request","topRequest"),("Friction Area","frustrationArea")]:
        pdf.set_font("Helvetica","B",8); pdf.set_text_color(56,189,248); pdf.set_x(12); pdf.cell(186,5,label,ln=True)
        pdf.body(summary.get(key,"-"), color=(203,213,225), size=9)
    pdf.ln(1)
    pdf.sec("Recommended Actions")
    for i,a in enumerate(summary.get("actions",[]),1):
        pdf.set_font("Helvetica","B",9); pdf.set_text_color(56,189,248); pdf.set_x(12); pdf.cell(8,6,str(i),border=0)
        pdf.set_font("Helvetica","",9); pdf.set_text_color(203,213,225); pdf.multi_cell(178,5.5,clean_text(a))
    pdf.ln(2)
    pdf.sec("Critical Pain Points")
    for p in result.get("painPoints",[]):
        sev = p.get("severity","medium").lower(); rgb = sev_rgb.get(sev,(245,158,11))
        y = pdf.get_y(); pdf.set_fill_color(*rgb); pdf.rect(10,y,2,7,"F")
        pdf.set_font("Helvetica","",9); pdf.set_text_color(203,213,225); pdf.set_x(14)
        pdf.multi_cell(155,5,clean_text(p.get("issue",""))); 
        pdf.set_font("Helvetica","",7); pdf.set_text_color(100,116,139); pdf.set_x(14)
        pdf.cell(186,4,f"{sev.upper()}  •  {p.get('count',0)} reports",ln=True); pdf.ln(1)
    pdf.ln(2)
    pdf.sec("AI-Detected Themes")
    max_c = max((t.get("count",1) for t in result.get("themes",[])),default=1)
    for t in result.get("themes",[]):
        cnt = t.get("count",0); sent = t.get("sentiment","neutral").lower()
        rgb = sent_rgb.get(sent,(148,163,184))
        pdf.set_font("Helvetica","B",9); pdf.set_text_color(226,232,240); pdf.set_x(12)
        pdf.cell(110,5,f"{t.get('icon','')}  {t.get('name','')}",border=0)
        pdf.set_font("Helvetica","",8); pdf.set_text_color(100,116,139)
        pdf.cell(78,5,f"{cnt} mentions  |  {sent.upper()}",align="R",ln=True)
        pdf.set_fill_color(*rgb); pdf.rect(12,pdf.get_y(),int(100*cnt/max_c)*1.3,2,"F"); pdf.ln(4)
    pdf.ln(2)
    pdf.sec("Top Feature Requests")
    pri_rgb = {"high":(248,113,113),"medium":(251,191,36),"low":(74,222,128)}
    for f in result.get("features",[]):
        pri = f.get("priority","medium").lower(); rgb = pri_rgb.get(pri,(251,191,36))
        pdf.set_font("Helvetica","B",9); pdf.set_text_color(*rgb); pdf.set_x(12); pdf.cell(8,6,f"#{f.get('rank','-')}",border=0)
        pdf.set_text_color(226,232,240); pdf.cell(120,6,clean_text(f.get("name","")),border=0)
        pdf.set_font("Helvetica","",8); pdf.set_text_color(100,116,139)
        pdf.cell(60,6,f"{f.get('votes',0)} votes  |  {pri.upper()} PRIORITY",align="R",ln=True)
        if f.get("example"):
            pdf.set_font("Helvetica","I",8); pdf.set_text_color(100,116,139); pdf.set_x(20)
            pdf.multi_cell(178,4,f'"{clean_text(f["example"])}"')
    return bytes(pdf.output())


def build_docx_report(result: dict, file_name: str = "") -> bytes:
    """Generate a .docx report. Writes the Node.js generator to a temp file at
    runtime — no separate gen_docx.js file required in the project folder."""
    import subprocess, tempfile, json as _json

    # ── Embedded Node.js generator ─────────────────────────────────────────────
    GEN_DOCX_JS = r"""
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  AlignmentType, HeadingLevel, BorderStyle, WidthType, ShadingType,
  VerticalAlign, LevelFormat, PageNumber, Footer,
} = require("docx");
const fs = require("fs");

const data     = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const outPath  = process.argv[3];
const result   = data.result;
const fileName = data.file_name || "";
const summary  = result.summary     || {};
const s        = result.sentiments  || {};
const themes   = result.themes      || [];
const features = result.features    || [];
const pains    = result.painPoints  || [];
const actions  = summary.actions    || [];
const now      = new Date().toLocaleString("en-US", { dateStyle: "medium", timeStyle: "short" });

const CLR = {
  heading:"1E3A5F", accent:"0EA5E9", positive:"16A34A", negative:"DC2626",
  neutral:"D97706", critical:"DC2626", high:"EA580C", medium:"D97706",
  low:"16A34A", muted:"64748B", body:"1E293B", white:"FFFFFF",
  lightBg:"F0F9FF", borderClr:"CBD5E1",
};
const bdr  = { style: BorderStyle.SINGLE, size: 1, color: CLR.borderClr };
const bdrs = { top: bdr, bottom: bdr, left: bdr, right: bdr };

function sp(before=0, after=0) { return { spacing:{ before, after } }; }

function h1(text) {
  return new Paragraph({ heading: HeadingLevel.HEADING_1,
    children:[new TextRun({ text, bold:true, color:CLR.heading, font:"Arial", size:28 })],
    ...sp(320,160),
    border:{ bottom:{ style:BorderStyle.SINGLE, size:4, color:CLR.accent, space:4 } } });
}
function bodyP(text, opts={}) {
  return new Paragraph({ children:[new TextRun({ text:String(text||""), font:"Arial", size:20,
    color:opts.color||CLR.body, bold:opts.bold||false, italics:opts.italic||false })],
    ...sp(opts.before||0, opts.after||60), alignment:opts.align||AlignmentType.LEFT });
}
function rule() {
  return new Paragraph({ children:[new TextRun({text:""})],
    border:{ bottom:{ style:BorderStyle.SINGLE, size:2, color:CLR.borderClr, space:2 } },
    ...sp(80,80) });
}
function sevColor(v){ return {critical:CLR.critical,high:CLR.high,medium:CLR.medium}[v]||CLR.medium; }
function sentColor(v){ return {positive:CLR.positive,negative:CLR.negative,neutral:CLR.neutral}[v]||CLR.muted; }
function priColor(v){ return {high:CLR.critical,medium:CLR.medium,low:CLR.low}[v]||CLR.medium; }

function hdrCell(text, w) {
  return new TableCell({ borders:bdrs, shading:{ fill:"1E3A5F", type:ShadingType.CLEAR },
    width:{ size:w, type:WidthType.DXA }, margins:{ top:80,bottom:80,left:120,right:120 },
    children:[new Paragraph({ children:[new TextRun({ text, bold:true, color:CLR.white, font:"Arial", size:18 })] })] });
}
function dataCell(text, w, color, align, rowIdx) {
  return new TableCell({ borders:bdrs, width:{ size:w, type:WidthType.DXA },
    shading:{ fill: rowIdx%2===0?"F8FAFC":"FFFFFF", type:ShadingType.CLEAR },
    margins:{ top:80,bottom:80,left:120,right:120 },
    children:[new Paragraph({ alignment:align||AlignmentType.LEFT, children:[
      new TextRun({ text:String(text||""), font:"Arial", size:18, color:color||CLR.body })] })] });
}

function metricsTable() {
  const cells = [
    { label:"Total Feedback", value:String(result.total||0), color:CLR.body },
    { label:"Positive",       value:String(s.positive||0),  color:CLR.positive },
    { label:"Negative",       value:String(s.negative||0),  color:CLR.negative },
    { label:"Neutral",        value:String(s.neutral||0),   color:CLR.neutral },
  ];
  return new Table({ width:{ size:9360, type:WidthType.DXA }, columnWidths:[2340,2340,2340,2340],
    rows:[new TableRow({ children: cells.map(c => new TableCell({
      borders:bdrs, width:{ size:2340, type:WidthType.DXA },
      shading:{ fill:CLR.lightBg, type:ShadingType.CLEAR },
      margins:{ top:120,bottom:120,left:160,right:160 }, verticalAlign:VerticalAlign.CENTER,
      children:[
        new Paragraph({ alignment:AlignmentType.CENTER, ...sp(0,40), children:[
          new TextRun({ text:c.value, bold:true, size:52, color:c.color, font:"Arial" })] }),
        new Paragraph({ alignment:AlignmentType.CENTER, children:[
          new TextRun({ text:c.label, size:16, color:CLR.muted, allCaps:true, font:"Arial" })] }),
      ] })) })] });
}

function summaryBox(lbl, val) {
  return new Table({ width:{ size:9360, type:WidthType.DXA }, columnWidths:[9360],
    rows:[new TableRow({ children:[new TableCell({
      borders:bdrs, width:{ size:9360, type:WidthType.DXA },
      shading:{ fill:CLR.lightBg, type:ShadingType.CLEAR },
      margins:{ top:120,bottom:120,left:200,right:200 },
      children:[
        new Paragraph({ ...sp(0,60), children:[new TextRun({ text:lbl, bold:true, allCaps:true, size:16, color:CLR.accent, font:"Arial" })] }),
        new Paragraph({ children:[new TextRun({ text:String(val||"-"), size:20, color:CLR.body, font:"Arial" })] }),
      ] })] })] });
}

function painTable() {
  if (!pains.length) return bodyP("No critical pain points detected.", { color:CLR.muted, italic:true });
  return new Table({ width:{ size:9360, type:WidthType.DXA }, columnWidths:[5760,1800,1800],
    rows:[
      new TableRow({ children:[hdrCell("Issue",5760), hdrCell("Severity",1800), hdrCell("Reports",1800)] }),
      ...pains.map((p,i) => new TableRow({ children:[
        dataCell(p.issue, 5760, CLR.body, AlignmentType.LEFT, i),
        dataCell(String(p.severity||"").toUpperCase(), 1800, sevColor(p.severity), AlignmentType.CENTER, i),
        dataCell(String(p.count||0), 1800, CLR.body, AlignmentType.CENTER, i),
      ]})),
    ] });
}

function themesTable() {
  if (!themes.length) return bodyP("No themes detected.", { color:CLR.muted, italic:true });
  return new Table({ width:{ size:9360, type:WidthType.DXA }, columnWidths:[5200,2160,2000],
    rows:[
      new TableRow({ children:[hdrCell("Theme",5200), hdrCell("Sentiment",2160), hdrCell("Mentions",2000)] }),
      ...themes.map((t,i) => new TableRow({ children:[
        new TableCell({ borders:bdrs, width:{ size:5200, type:WidthType.DXA },
          shading:{ fill:i%2===0?"F8FAFC":"FFFFFF", type:ShadingType.CLEAR },
          margins:{ top:80,bottom:80,left:120,right:120 },
          children:[new Paragraph({ children:[
            new TextRun({ text:`${t.icon||""}  `, font:"Arial", size:18 }),
            new TextRun({ text:String(t.name||""), bold:true, font:"Arial", size:18, color:CLR.body }),
          ]})] }),
        dataCell(String(t.sentiment||"").toUpperCase(), 2160, sentColor(t.sentiment), AlignmentType.CENTER, i),
        dataCell(String(t.count||0), 2000, CLR.body, AlignmentType.CENTER, i),
      ]})),
    ] });
}

function featuresTable() {
  if (!features.length) return bodyP("No feature requests detected.", { color:CLR.muted, italic:true });
  return new Table({ width:{ size:9360, type:WidthType.DXA }, columnWidths:[600,4560,2200,2000],
    rows:[
      new TableRow({ children:[hdrCell("#",600), hdrCell("Feature",4560), hdrCell("Priority",2200), hdrCell("Votes",2000)] }),
      ...features.map((f,i) => new TableRow({ children:[
        dataCell(`#${f.rank||i+1}`, 600, CLR.accent, AlignmentType.LEFT, i),
        new TableCell({ borders:bdrs, width:{ size:4560, type:WidthType.DXA },
          shading:{ fill:i%2===0?"F8FAFC":"FFFFFF", type:ShadingType.CLEAR },
          margins:{ top:80,bottom:80,left:120,right:120 },
          children:[
            new Paragraph({ children:[new TextRun({ text:String(f.name||""), bold:true, font:"Arial", size:18, color:CLR.body })] }),
            ...(f.example?[new Paragraph({ children:[new TextRun({ text:`"${f.example}"`, font:"Arial", size:16, italics:true, color:CLR.muted })] })]:[]),
          ] }),
        dataCell(String(f.priority||"").toUpperCase(), 2200, priColor(f.priority), AlignmentType.CENTER, i),
        dataCell(String(f.votes||0), 2000, CLR.body, AlignmentType.CENTER, i),
      ]})),
    ] });
}

const children = [
  new Paragraph({ children:[new TextRun({ text:"Voice of Customer AI", bold:true, size:56, color:CLR.heading, font:"Arial" })], ...sp(0,80) }),
  new Paragraph({ children:[new TextRun({ text:"Analysis Report", size:32, color:CLR.muted, font:"Arial" })], ...sp(0,80) }),
  new Paragraph({ children:[new TextRun({ text:`Generated: ${now}   |   Source: ${fileName}   |   ${result.total||0} entries`, size:18, color:CLR.muted, font:"Arial" })], ...sp(0,0) }),
  rule(),
  h1("Metrics"), metricsTable(), new Paragraph({ children:[], ...sp(200,0) }),
  h1("Executive Summary"),
  new Paragraph({ children:[new TextRun({ text:String(summary.headline||""), bold:true, size:24, color:CLR.body, font:"Arial" })], ...sp(0,160) }),
  summaryBox("Top Complaint",  summary.topComplaint),
  new Paragraph({ children:[], ...sp(80,0) }),
  summaryBox("Top Request",    summary.topRequest),
  new Paragraph({ children:[], ...sp(80,0) }),
  summaryBox("Friction Area",  summary.frustrationArea),
  new Paragraph({ children:[], ...sp(200,0) }),
  h1("Recommended Actions"),
  ...actions.map(a => new Paragraph({ numbering:{ reference:"numbers", level:0 },
    children:[new TextRun({ text:String(a), font:"Arial", size:20, color:CLR.body })], ...sp(0,60) })),
  new Paragraph({ children:[], ...sp(200,0) }),
  h1("Critical Pain Points"),  painTable(),     new Paragraph({ children:[], ...sp(200,0) }),
  h1("AI-Detected Themes"),    themesTable(),   new Paragraph({ children:[], ...sp(200,0) }),
  h1("Feature Request Mining"),featuresTable(), new Paragraph({ children:[], ...sp(80,0) }),
];

const doc = new Document({
  numbering:{ config:[{ reference:"numbers",
    levels:[{ level:0, format:LevelFormat.DECIMAL, text:"%1.", alignment:AlignmentType.LEFT,
      style:{ paragraph:{ indent:{ left:720, hanging:360 } } } }] }] },
  styles:{
    default:{ document:{ run:{ font:"Arial", size:20 } } },
    paragraphStyles:[
      { id:"Heading1", name:"Heading 1", basedOn:"Normal", next:"Normal", quickFormat:true,
        run:{ size:28, bold:true, font:"Arial", color:CLR.heading },
        paragraph:{ spacing:{ before:320, after:160 }, outlineLevel:0 } },
    ],
  },
  sections:[{ properties:{ page:{ size:{ width:12240, height:15840 },
    margin:{ top:1440, right:1440, bottom:1440, left:1440 } } },
    footers:{ default: new Footer({ children:[new Paragraph({ alignment:AlignmentType.CENTER,
      children:[
        new TextRun({ text:"Voice of Customer AI  |  Page ", font:"Arial", size:16, color:CLR.muted }),
        new TextRun({ children:[PageNumber.CURRENT], font:"Arial", size:16, color:CLR.muted }),
        new TextRun({ text:" of ", font:"Arial", size:16, color:CLR.muted }),
        new TextRun({ children:[PageNumber.TOTAL_PAGES], font:"Arial", size:16, color:CLR.muted }),
      ] })] }) },
    children }],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync(outPath, buf);
  process.stdout.write("ok\n");
}).catch(err => { process.stderr.write(err.message+"\n"); process.exit(1); });
"""

    # ── Locate node_modules (try project dir first, then PATH) ─────────────────
    app_dir = os.path.dirname(os.path.abspath(__file__))

    # Write temp JS script
    with tempfile.NamedTemporaryFile(mode="w", suffix=".js", delete=False, dir=app_dir) as jf:
        jf.write(GEN_DOCX_JS)
        script_path = jf.name

    # Write payload JSON
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as pf:
        json.dump({"result": result, "file_name": file_name}, pf, ensure_ascii=False)
        json_path = pf.name

    # Output docx path
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as df:
        docx_path = df.name

    try:
        env = os.environ.copy()
        # Build NODE_PATH: local node_modules first, then global npm lib as fallback
        local_nm  = os.path.join(app_dir, "node_modules")
        # Ask npm for its global lib path (works on Mac, Linux, Windows)
        try:
            npm_prefix = subprocess.check_output(
                ["npm", "root", "-g"], text=True, timeout=5
            ).strip()
        except Exception:
            npm_prefix = ""
        node_path_parts = [p for p in [local_nm, npm_prefix] if p]
        env["NODE_PATH"] = os.pathsep.join(node_path_parts)
        proc = subprocess.run(
            ["node", script_path, json_path, docx_path],
            capture_output=True, text=True, timeout=30, env=env,
            cwd=app_dir,
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or proc.stdout.strip())
        with open(docx_path, "rb") as f:
            return f.read()
    finally:
        for p in (script_path, json_path, docx_path):
            try: os.unlink(p)
            except: pass


# ══════════════════════════════════════════════════════════════════════════════
# MAIN APP
# ══════════════════════════════════════════════════════════════════════════════

render_sidebar()
render_header()

# ── Source filter ─────────────────────────────────────────────────────────────
render_source_filter()

# ── Upload section ────────────────────────────────────────────────────────────
if st.session_state.voc_raw_data is None:
    st.markdown("<p class='section-title'>// upload feedback</p>", unsafe_allow_html=True)

    col_upload, col_sample = st.columns([3, 1])

    with col_upload:
        uploaded_file = st.file_uploader(
            "Upload a CSV file with customer feedback",
            type=["csv"],
            help="Supports: app reviews, support tickets, survey responses, feature requests",
        )

    with col_sample:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🎲 Generate Sample Data", use_container_width=True):
            df = generate_synthetic_data(300)
            st.session_state.voc_raw_data     = df
            st.session_state.voc_feedback_col = "feedback"
            st.session_state.voc_source_col   = "type"
            st.session_state.voc_date_col     = "date"
            st.session_state.voc_file_name    = "sample_300_entries.csv"
            st.rerun()

    if uploaded_file:
        try:
            df = pd.read_csv(uploaded_file)
            if df.empty:
                st.error("The uploaded file is empty.")
            elif len(df.columns) == 0:
                st.error("Could not read column headers. Ensure the CSV has a header row.")
            else:
                fb_col  = detect_feedback_column(df)
                src_col = detect_source_column(df)
                dt_col  = detect_date_column(df)

                if fb_col is None:
                    st.error("Could not identify the feedback column. Please rename it to 'feedback' and re-upload.")
                else:
                    st.session_state.voc_raw_data     = df
                    st.session_state.voc_feedback_col = fb_col
                    st.session_state.voc_source_col   = src_col
                    st.session_state.voc_date_col     = dt_col
                    st.session_state.voc_file_name    = uploaded_file.name
                    st.rerun()
        except UnicodeDecodeError:
            st.error("Could not read this file. Check that it is saved as UTF-8 encoding and try again.")
        except Exception as e:
            st.error(f"Could not parse CSV: {str(e)}")

    with st.expander("📋 What should my CSV look like?"):
        st.markdown("""
**Minimum required (single column):**
```
feedback
"Login keeps failing every morning"
"Dark mode would be really useful"
```

**Full format (with source types and dates):**
```
feedback,type,date
"Login keeps failing",support_ticket,2024-05-01
"Please add dark mode",feature_request,2024-05-10
"Great new update!",app_review,2024-05-15
```

**Supported type values:** `app_review`, `support_ticket`, `survey_response`, `feature_request`, `nps_comment`
        """)

# ── Data loaded — show preview and analysis trigger ──────────────────────────
if st.session_state.voc_raw_data is not None and st.session_state.voc_analysis_result is None:
    df = st.session_state.voc_raw_data
    fb_col = st.session_state.voc_feedback_col

    extras = ([st.session_state.voc_source_col] if st.session_state.voc_source_col else []) + \
             ([st.session_state.voc_date_col]   if st.session_state.voc_date_col   else [])
    st.success(f"✓ **{st.session_state.voc_file_name}** — {len(df)} entries loaded | Feedback column: `{fb_col}`")

    with st.expander("Preview data", expanded=False):
        st.dataframe(df[[fb_col] + extras].head(10), use_container_width=True, hide_index=True)

    col_run, col_reset = st.columns([2, 1])
    with col_run:
        run_btn = st.button("🚀 Run AI Analysis", type="primary", use_container_width=True,
                            disabled=st.session_state.voc_analysis_running)
    with col_reset:
        if st.button("✕ Clear", use_container_width=True):
            for key in ["voc_raw_data","voc_feedback_col","voc_source_col","voc_date_col",
                        "voc_analysis_result","voc_active_filter","voc_file_name","voc_error_message"]:
                st.session_state[key] = None if key != "voc_active_filter" else "all"
            st.rerun()

    if st.session_state.voc_error_message:
        err = st.session_state.voc_error_message
        st.session_state.voc_error_message = None
        lines = err.strip().splitlines()
        st.error(lines[0])
        if len(lines) > 1:
            with st.expander("Show error details"):
                st.code("\n".join(lines[1:]), language=None)

    if run_btn:
        st.session_state.voc_analysis_running = True
        progress_bar = st.progress(0)
        status_text  = st.empty()
        result = run_analysis(df, fb_col, progress_bar, status_text)
        st.session_state.voc_analysis_running = False
        if result:
            st.session_state.voc_analysis_result = result
            st.balloons()
            st.toast("✅ Analysis complete — your report is ready!", icon="🎯")
            st.rerun()
        elif st.session_state.voc_error_message:
            err = st.session_state.voc_error_message
            st.session_state.voc_error_message = None
            lines = err.strip().splitlines()
            st.error(lines[0])
            if len(lines) > 1:
                with st.expander("Show error details"):
                    st.code("\n".join(lines[1:]), language=None)

# ── Results dashboard ─────────────────────────────────────────────────────────
if st.session_state.voc_analysis_result is not None:
    df          = st.session_state.voc_raw_data
    result      = get_active_result()
    filtered_df = get_filtered_df(df)

    if result.get("_needs_filter_analysis"):
        st.info(f"Analysing {SOURCE_LABELS.get(result.get('_filter',''), 'selected source')}… scroll up.")
        result = st.session_state.voc_analysis_result

    model_used    = st.session_state.get("model_used")
    active_filter = st.session_state.voc_active_filter
    if model_used:
        filter_label = SOURCE_LABELS.get(active_filter,"All Sources") if active_filter != "all" else "All Sources"
        st.caption(f"🤖 Provider: `{st.session_state.voc_provider}`  •  Model: `{model_used}`  •  Showing: {filter_label} ({len(filtered_df)} entries)")

    # Metrics
    st.markdown("<p class='section-title'>// metrics</p>", unsafe_allow_html=True)
    filtered_metrics = get_filtered_metrics(filtered_df)
    render_metric_cards({**result, "total": len(filtered_df), "sentiments": filtered_metrics})
    st.markdown("<br>", unsafe_allow_html=True)

    # Sentiment + Pain points
    col_left, col_right = st.columns([1, 1])
    with col_left:
        st.markdown("<p class='section-title'>// sentiment distribution</p>", unsafe_allow_html=True)
        render_sentiment_chart({**result, "sentiments": filtered_metrics})
    with col_right:
        st.markdown("<p class='section-title'>// critical pain points</p>", unsafe_allow_html=True)
        render_pain_points(result, filtered_df)
    st.markdown("<br>", unsafe_allow_html=True)

    # Trend over time
    st.markdown("<p class='section-title'>// sentiment trend over time</p>", unsafe_allow_html=True)
    render_trend_chart(filtered_df)
    st.markdown("<br>", unsafe_allow_html=True)

    # Source comparison (only on "all sources" view)
    if st.session_state.voc_source_col and active_filter == "all":
        st.markdown("<p class='section-title'>// sentiment by source</p>", unsafe_allow_html=True)
        render_source_comparison(df)
        st.markdown("<br>", unsafe_allow_html=True)

    # Themes
    st.markdown("<p class='section-title'>// ai-detected themes</p>", unsafe_allow_html=True)
    render_themes(result, filtered_df)
    st.markdown("<br>", unsafe_allow_html=True)

    # Feature requests
    st.markdown("<p class='section-title'>// feature request mining</p>", unsafe_allow_html=True)
    render_features(result)
    st.markdown("<br>", unsafe_allow_html=True)

    # Executive summary
    render_executive_summary(result)
    st.markdown("<br>", unsafe_allow_html=True)

    # ── Download / action buttons ─────────────────────────────────────────────
    col_new, col_docx, col_pdf = st.columns(3)

    with col_new:
        if st.button("← New Analysis", use_container_width=True):
            for key in ["voc_raw_data","voc_feedback_col","voc_source_col","voc_date_col",
                        "voc_analysis_result","voc_filtered_results","voc_active_filter",
                        "voc_file_name","voc_error_message"]:
                st.session_state[key] = None if key not in ("voc_active_filter","voc_filtered_results") \
                    else ("all" if key == "voc_active_filter" else {})
            st.rerun()

    with col_docx:
        try:
            docx_bytes = build_docx_report(result, st.session_state.voc_file_name or "")
            st.download_button(
                "📝 Download Word Report",
                data=docx_bytes,
                file_name="voc_ai_report.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
                on_click=lambda: st.toast("📝 Word report downloaded!", icon="✅"),
            )
        except Exception as e:
            st.button("Word report unavailable", disabled=True, use_container_width=True,
                      help=f"Requires Node.js + docx. Error: {e}")

    with col_pdf:
        try:
            pdf_bytes = build_pdf_report(result, st.session_state.voc_file_name or "")
            st.download_button(
                "📄 Download PDF Report",
                data=pdf_bytes,
                file_name="voc_ai_report.pdf",
                mime="application/pdf",
                use_container_width=True,
                on_click=lambda: st.toast("📄 PDF report downloaded!", icon="✅"),
            )
        except Exception as e:
            st.button("PDF unavailable", disabled=True, use_container_width=True,
                      help=f"Install fpdf2: pip install fpdf2. Error: {e}")