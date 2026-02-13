import streamlit as st
import sys
import os
import signal
import threading
import time
import warnings
from io import StringIO
from datetime import datetime

# ── Fix: CrewAI telemetry registers signal handlers, which fails in
#    Streamlit's non-main thread.  Make signal.signal() a safe no-op
#    when called outside the main thread, and disable telemetry entirely.
os.environ["CREWAI_TELEMETRY_OPT_OUT"] = "true"
os.environ["OTEL_SDK_DISABLED"] = "true"

_original_signal = signal.signal

def _safe_signal(signalnum, handler):
    """Wrapper that silently ignores signal calls from non-main threads."""
    if threading.current_thread() is not threading.main_thread():
        return signal.getsignal(signalnum)
    return _original_signal(signalnum, handler)

signal.signal = _safe_signal

# Ensure the src directory is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

from market_research_crew.crew import MarketResearchCrew

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Market Research Crew",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Glassmorphic CSS Theme ───────────────────────────────────────────────────
st.markdown("""
<style>
    /* ── Root palette ─────────────────────────────────────────────── */
    :root {
        --bg-primary:    #0b0f19;
        --bg-secondary:  #111827;
        --glass-bg:      rgba(17, 24, 39, 0.55);
        --glass-border:  rgba(99, 220, 255, 0.12);
        --glass-shadow:  rgba(0, 0, 0, 0.25);
        --accent:        #06d6a0;
        --accent-dim:    rgba(6, 214, 160, 0.15);
        --accent2:       #63dcff;
        --accent2-dim:   rgba(99, 220, 255, 0.12);
        --text:          #e2e8f0;
        --text-muted:    #94a3b8;
        --danger:        #f87171;
    }

    /* ── Global page background ──────────────────────────────────── */
    .stApp, [data-testid="stAppViewContainer"] {
        background: linear-gradient(160deg, #0b0f19 0%, #101729 40%, #0f1b2d 100%) !important;
        color: var(--text);
    }

    /* ── Sidebar glass ───────────────────────────────────────────── */
    section[data-testid="stSidebar"] {
        background: rgba(11, 15, 25, 0.82) !important;
        backdrop-filter: blur(18px) saturate(140%);
        -webkit-backdrop-filter: blur(18px) saturate(140%);
        border-right: 1px solid var(--glass-border);
    }
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3 {
        color: var(--accent2);
        font-weight: 700;
        letter-spacing: 0.02em;
    }

    /* ── Agent glass cards (sidebar) ─────────────────────────────── */
    .agent-glass {
        background: rgba(99, 220, 255, 0.06);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(99, 220, 255, 0.13);
        border-radius: 14px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.6rem;
        display: flex;
        align-items: flex-start;
        gap: 0.65rem;
        transition: border-color 0.25s, box-shadow 0.25s;
    }
    .agent-glass:hover {
        border-color: rgba(6, 214, 160, 0.35);
        box-shadow: 0 0 18px rgba(6, 214, 160, 0.08);
    }
    .agent-icon {
        font-size: 1.35rem;
        line-height: 1;
        flex-shrink: 0;
        margin-top: 2px;
    }
    .agent-info .agent-name {
        font-weight: 600;
        font-size: 0.88rem;
        color: #e2e8f0;
        margin: 0;
    }
    .agent-info .agent-desc {
        font-size: 0.78rem;
        color: var(--text-muted);
        margin: 0.15rem 0 0 0;
        line-height: 1.35;
    }

    /* ── History cards (sidebar) ──────────────────────────────────── */
    .history-item {
        background: rgba(99, 220, 255, 0.05);
        border: 1px solid rgba(99, 220, 255, 0.10);
        border-radius: 10px;
        padding: 0.65rem 0.85rem;
        margin-bottom: 0.5rem;
        cursor: default;
    }
    .history-item .hist-time {
        font-size: 0.7rem;
        color: var(--accent);
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }
    .history-item .hist-idea {
        font-size: 0.82rem;
        color: var(--text);
        margin-top: 0.15rem;
        line-height: 1.35;
    }

    /* ── Header area ─────────────────────────────────────────────── */
    .hero-wrapper {
        text-align: center;
        padding: 2rem 0 0.5rem 0;
    }
    .hero-wrapper .hero-badge {
        display: inline-block;
        background: var(--accent-dim);
        color: var(--accent);
        font-size: 0.72rem;
        font-weight: 700;
        padding: 0.3rem 0.85rem;
        border-radius: 999px;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        margin-bottom: 0.6rem;
    }
    .hero-wrapper h1 {
        font-size: 2.6rem;
        font-weight: 800;
        background: linear-gradient(135deg, #06d6a0, #63dcff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        line-height: 1.15;
    }
    .hero-wrapper .hero-sub {
        color: var(--text-muted);
        font-size: 1rem;
        margin-top: 0.5rem;
        line-height: 1.55;
    }

    /* ── Glass panel (input / results) ───────────────────────────── */
    .glass-panel {
        background: var(--glass-bg);
        backdrop-filter: blur(16px) saturate(130%);
        -webkit-backdrop-filter: blur(16px) saturate(130%);
        border: 1px solid var(--glass-border);
        border-radius: 16px;
        padding: 1.5rem 1.8rem;
        box-shadow: 0 8px 32px var(--glass-shadow);
    }
    .glass-panel-sm {
        background: var(--glass-bg);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid var(--glass-border);
        border-radius: 14px;
        padding: 1.1rem 1.3rem;
        box-shadow: 0 4px 20px var(--glass-shadow);
    }

    /* ── Text area styling ───────────────────────────────────────── */
    .stTextArea textarea {
        background: rgba(17, 24, 39, 0.65) !important;
        border: 1px solid rgba(99, 220, 255, 0.18) !important;
        border-radius: 12px !important;
        color: var(--text) !important;
        font-size: 0.95rem !important;
        padding: 0.9rem 1rem !important;
        transition: border-color 0.3s;
    }
    .stTextArea textarea:focus {
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 2px rgba(6, 214, 160, 0.18) !important;
    }
    .stTextArea label {
        color: var(--text) !important;
        font-weight: 600 !important;
        font-size: 0.92rem !important;
    }

    /* ── Example chip buttons ────────────────────────────────────── */
    .example-chip {
        display: inline-block;
        background: rgba(99, 220, 255, 0.07);
        border: 1px solid rgba(99, 220, 255, 0.16);
        border-radius: 999px;
        padding: 0.4rem 1rem;
        font-size: 0.8rem;
        color: var(--accent2);
        cursor: pointer;
        transition: all 0.2s;
        margin: 0.22rem 0.2rem;
        white-space: nowrap;
    }
    .example-chip:hover {
        background: rgba(6, 214, 160, 0.12);
        border-color: var(--accent);
        color: var(--accent);
    }

    /* ── Primary action button ───────────────────────────────────── */
    div.stButton > button[kind="primary"],
    .launch-btn > div > button {
        background: linear-gradient(135deg, #06d6a0, #63dcff) !important;
        color: #0b0f19 !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        padding: 0.75rem 2rem !important;
        border: none !important;
        border-radius: 12px !important;
        letter-spacing: 0.02em;
        transition: transform 0.15s, box-shadow 0.25s;
    }
    div.stButton > button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 24px rgba(6, 214, 160, 0.30) !important;
    }
    /* secondary / example buttons */
    div.stButton > button {
        background: rgba(99, 220, 255, 0.08) !important;
        border: 1px solid rgba(99, 220, 255, 0.18) !important;
        color: var(--accent2) !important;
        border-radius: 999px !important;
        font-size: 0.82rem !important;
        padding: 0.4rem 1rem !important;
        font-weight: 500 !important;
        transition: all 0.2s;
    }
    div.stButton > button:hover {
        background: rgba(6, 214, 160, 0.13) !important;
        border-color: var(--accent) !important;
        color: var(--accent) !important;
    }

    /* ── Tab bar ─────────────────────────────────────────────────── */
    .stTabs [data-baseweb="tab-list"] {
        background: transparent;
        gap: 0.5rem;
        border-bottom: 1px solid rgba(99, 220, 255, 0.10);
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        color: var(--text-muted) !important;
        font-weight: 600 !important;
        border-radius: 10px 10px 0 0 !important;
        padding: 0.6rem 1.2rem !important;
    }
    .stTabs [aria-selected="true"] {
        background: rgba(6, 214, 160, 0.10) !important;
        color: var(--accent) !important;
        border-bottom: 2px solid var(--accent) !important;
    }

    /* ── Expander styling ────────────────────────────────────────── */
    .streamlit-expanderHeader {
        background: rgba(99, 220, 255, 0.05) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        color: var(--text) !important;
    }

    /* ── Download button overrides ───────────────────────────────── */
    .stDownloadButton > button {
        background: rgba(6, 214, 160, 0.10) !important;
        border: 1px solid rgba(6, 214, 160, 0.25) !important;
        color: var(--accent) !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        width: 100%;
    }
    .stDownloadButton > button:hover {
        background: rgba(6, 214, 160, 0.20) !important;
    }

    /* ── Status banners ──────────────────────────────────────────── */
    .stAlert [data-testid="stNotificationContentInfo"] {
        background: rgba(99, 220, 255, 0.08) !important;
        border-left-color: var(--accent2) !important;
    }
    .stAlert [data-testid="stNotificationContentSuccess"] {
        background: rgba(6, 214, 160, 0.10) !important;
        border-left-color: var(--accent) !important;
    }
    .stAlert [data-testid="stNotificationContentError"] {
        background: rgba(248, 113, 113, 0.10) !important;
        border-left-color: var(--danger) !important;
    }

    /* ── Scrollbar ───────────────────────────────────────────────── */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: rgba(99, 220, 255, 0.18); border-radius: 999px; }

    /* ── Footer ──────────────────────────────────────────────────── */
    .footer-text {
        text-align: center;
        color: var(--text-muted);
        font-size: 0.78rem;
        opacity: 0.6;
        padding: 2rem 0 1rem 0;
    }

    /* ── Misc fixes ──────────────────────────────────────────────── */
    .block-container { padding-top: 1rem; }
    header[data-testid="stHeader"] { background: transparent !important; }
</style>
""", unsafe_allow_html=True)

# ── Session state defaults ───────────────────────────────────────────────────
for key, default in {
    "running": False,
    "result": None,
    "error": None,
    "logs": "",
    "start_time": None,
    "history": [],
    "product_idea": "",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


# ── Helper: run the crew ─────────────────────────────────────────────────────
def run_crew(product_idea: str):
    """Execute the CrewAI pipeline and store results in session state."""
    st.session_state.running = True
    st.session_state.result = None
    st.session_state.error = None
    st.session_state.start_time = time.time()

    try:
        inputs = {"product_idea": product_idea}
        crew_instance = MarketResearchCrew().crew()
        result = crew_instance.kickoff(inputs=inputs)
        st.session_state.result = result
        st.session_state.history.append({
            "product_idea": product_idea,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "result": result,
        })
    except Exception as e:
        st.session_state.error = str(e)
    finally:
        st.session_state.running = False


# ═══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    # ── Logo / title
    st.markdown(
        """
        <div style="text-align:center; padding: 1rem 0 0.3rem 0;">
            <span style="font-size:2.2rem;">📊</span>
            <h2 style="margin:0.2rem 0 0 0; font-size:1.15rem; color:#63dcff;">
                Market Research Crew
            </h2>
            <p style="margin:0; font-size:0.72rem; color:#94a3b8; letter-spacing:0.04em;">
                POWERED BY CREWAI
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)

    # ── Agent roster
    st.markdown("### 🤖 Agent Roster")
    agents_info = [
        ("🔍", "Market Research Specialist", "Market size, trends & regulations"),
        ("⚔️", "Competitive Intelligence", "Competitor landscape & gap analysis"),
        ("👥", "Customer Insights", "Personas, pain-points & acquisition"),
        ("🎯", "Product Strategy", "MVP, roadmap & differentiation"),
        ("📈", "Business Analyst", "Pricing, revenue & go/no-go"),
    ]
    for icon, name, desc in agents_info:
        st.markdown(
            f"""<div class="agent-glass">
                <span class="agent-icon">{icon}</span>
                <div class="agent-info">
                    <p class="agent-name">{name}</p>
                    <p class="agent-desc">{desc}</p>
                </div>
            </div>""",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    # ── History
    st.markdown("### 📜 Recent Runs")
    if st.session_state.history:
        for i, entry in enumerate(reversed(st.session_state.history[-8:])):
            st.markdown(
                f"""<div class="history-item">
                    <div class="hist-time">{entry['timestamp']}</div>
                    <div class="hist-idea">{entry['product_idea'][:60]}{'…' if len(entry['product_idea']) > 60 else ''}</div>
                </div>""",
                unsafe_allow_html=True,
            )
            if st.button("Load", key=f"hist_{i}", use_container_width=True):
                st.session_state.result = entry["result"]
                st.session_state.running = False
                st.rerun()
    else:
        st.markdown(
            '<p style="font-size:0.82rem; color:#94a3b8; padding:0.3rem 0;">No runs yet — launch your first research below.</p>',
            unsafe_allow_html=True,
        )


# ═══════════════════════════════════════════════════════════════════════════════
#  MAIN CONTENT
# ═══════════════════════════════════════════════════════════════════════════════

# ── Hero header ──────────────────────────────────────────────────────────────
st.markdown(
    """
    <div class="hero-wrapper">
        <span class="hero-badge">AI-Powered Research</span>
        <h1>Market Research Crew</h1>
        <p class="hero-sub">
            Five specialised AI agents collaborate to deliver a comprehensive,<br>
            investor-ready market research report for any product idea.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("<div style='height:1.2rem'></div>", unsafe_allow_html=True)

# ── Input glass panel ────────────────────────────────────────────────────────
# st.markdown('<div class="glass-panel">', unsafe_allow_html=True)

product_idea = st.text_area(
    "💡  Describe your product idea",
    value=st.session_state.product_idea,
    placeholder="e.g. AI-powered financial planning app for millennials…",
    height=110,
    disabled=st.session_state.running,
    key="idea_input",
)
st.session_state.product_idea = product_idea

# ── Example chips ────────────────────────────────────────────────────────────
st.markdown(
    '<p style="font-size:0.82rem; color:#94a3b8; margin:0.6rem 0 0.35rem 0; font-weight:600;">'
    'Or try an example:</p>',
    unsafe_allow_html=True,
)

examples = [
    "AI-powered financial planning app for millennials",
    "Autonomous drone delivery for rural healthcare",
    "AI-driven personalized nutrition platform",
    "Smart contract auditing tool for DeFi protocols",
    "AI copilot for small-business accounting",
]
chip_cols = st.columns(len(examples))
for idx, ex in enumerate(examples):
    with chip_cols[idx]:
        short = ex[:38] + "…" if len(ex) > 40 else ex
        if st.button(short, key=f"ex_{idx}", disabled=st.session_state.running, use_container_width=True):
            st.session_state.product_idea = ex
            st.rerun()

st.markdown('</div>', unsafe_allow_html=True)

st.markdown("<div style='height:0.8rem'></div>", unsafe_allow_html=True)

# ── Launch button ────────────────────────────────────────────────────────────
launch_disabled = st.session_state.running or not product_idea
btn_label = "🚀  Launch Research Crew" if not st.session_state.running else "⏳  Agents are working…"
if st.button(btn_label, disabled=launch_disabled, type="primary", use_container_width=True):
    run_crew(product_idea)
    st.rerun()

# ── Progress indicator ───────────────────────────────────────────────────────
if st.session_state.running:
    elapsed = int(time.time() - (st.session_state.start_time or time.time()))
    st.info(f"⏱️  Running… ({elapsed}s elapsed). The crew is working through five research phases. This may take several minutes.")
    st.progress(0)
    with st.spinner("Agents are researching, analysing, and writing the report…"):
        pass

# ── Error display ────────────────────────────────────────────────────────────
if st.session_state.error:
    st.error(f"❌ **Error:** {st.session_state.error}")

# ── Results display ──────────────────────────────────────────────────────────
if st.session_state.result and not st.session_state.running:
    result = st.session_state.result

    st.success("✅  Research complete!")
    st.balloons()

    raw_output = ""
    if hasattr(result, "raw"):
        raw_output = result.raw
    elif isinstance(result, str):
        raw_output = result
    else:
        raw_output = str(result)

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
    st.markdown('<div class="glass-panel">', unsafe_allow_html=True)

    tab_report, tab_raw, tab_export = st.tabs(["📄  Report", "🔤  Raw Output", "💾  Export"])

    with tab_report:
        st.markdown(raw_output)

    with tab_raw:
        st.code(raw_output, language="markdown")

    with tab_export:
        st.markdown("#### Download your report")
        col_dl1, col_dl2, _ = st.columns([1, 1, 2])
        with col_dl1:
            st.download_button(
                label="📥  Markdown (.md)",
                data=raw_output,
                file_name=f"market_research_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with col_dl2:
            st.download_button(
                label="📥  Plain text (.txt)",
                data=raw_output,
                file_name=f"market_research_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain",
                use_container_width=True,
            )

    st.markdown('</div>', unsafe_allow_html=True)

    # ── Individual agent outputs ─────────────────────────────────────────────
    if hasattr(result, "tasks_output") and result.tasks_output:
        st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
        st.markdown(
            '<p style="font-size:1.1rem; font-weight:700; color:#63dcff; margin-bottom:0.5rem;">'
            '📋  Individual Agent Reports</p>',
            unsafe_allow_html=True,
        )

        task_labels = [
            "🔍  Market Research",
            "⚔️  Competitive Intelligence",
            "👥  Customer Insights",
            "🎯  Product Strategy",
            "📈  Business Analysis",
        ]

        for idx, task_output in enumerate(result.tasks_output):
            label = task_labels[idx] if idx < len(task_labels) else f"Task {idx + 1}"
            with st.expander(label, expanded=False):
                task_raw = task_output.raw if hasattr(task_output, "raw") else str(task_output)
                st.markdown(task_raw)

# ── Footer ───────────────────────────────────────────────────────────────────
st.markdown(
    '<p class="footer-text">Market Research Crew &nbsp;·&nbsp; Built with CrewAI &amp; Streamlit</p>',
    unsafe_allow_html=True,
)
