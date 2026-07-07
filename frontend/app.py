"""
Autonomous Business Intelligence Agent — Streamlit Application
================================================================

Entry point for the Streamlit frontend.

Run with:
    streamlit run frontend/app.py

This file configures the page layout, sidebar navigation, and renders
the application pages.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

# ---------------------------------------------------------------------------
# Ensure the project root is on sys.path so backend imports resolve
# when Streamlit is launched from the project root directory.
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.services.file_service import (  # noqa: E402
    FileMetadata,
    FileService,
    FileExtensionError,
    FileSaveError,
    FileSizeError,
)
from backend.services.data_preview_service import (  # noqa: E402
    DataPreviewService,
    PreviewSummary,
    ColumnInfo,
    DataPreviewError,
)
from backend.agents import (  # noqa: E402
    DataCleaningAgent,
    DataValidationAgent,
    BusinessAnalyticsAgent,
    ExecutiveIntelligenceAgent,
    CriticAgent,
    AgentInput,
)
from backend.workflows import run_business_workflow  # noqa: E402

# ─────────────────────────────────────────────────────────────────────────────
# Page configuration (must be the first Streamlit call)
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BI Agent — Autonomous Business Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ─────────────────────────────────────────────────────────────────────────────
# Custom CSS — minimal professional styling
# ─────────────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* --- Sidebar branding ------------------------------------------------- */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0c29, #302b63, #24243e);
    }
    [data-testid="stSidebar"] * {
        color: #e0e0e0 !important;
    }

    /* --- Header bar ------------------------------------------------------- */
    .main-header {
        font-size: 2.4rem;
        font-weight: 800;
        background: linear-gradient(90deg, #667eea, #764ba2);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #888;
        margin-bottom: 2rem;
    }

    /* --- Card container --------------------------------------------------- */
    .card {
        background: #1e1e2f;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        border: 1px solid #2a2a3d;
    }
    .card h3 {
        margin-top: 0;
        color: #667eea;
    }
    .card p {
        color: #aaa;
    }

    /* --- Upload metadata table -------------------------------------------- */
    .upload-table {
        width: 100%;
        border-collapse: collapse;
        margin-top: 0.5rem;
    }
    .upload-table th {
        text-align: left;
        padding: 0.6rem 1rem;
        background: #1a1a2e;
        color: #667eea;
        font-weight: 600;
        border-bottom: 2px solid #2a2a3d;
    }
    .upload-table td {
        padding: 0.5rem 1rem;
        border-bottom: 1px solid #2a2a3d;
        color: #ccc;
    }
    .upload-table tr:hover td {
        background: #1e1e2f;
    }
    .badge-ok {
        background: #2ecc71;
        color: #111;
        padding: 2px 10px;
        border-radius: 8px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .badge-fail {
        background: #e74c3c;
        color: #fff;
        padding: 2px 10px;
        border-radius: 8px;
        font-size: 0.85rem;
        font-weight: 600;
    }

    /* --- Business Snapshot status cards ------------------------------------ */
    .snapshot-card {
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.5rem;
        border: 1px solid #2a2a3d;
        text-align: center;
    }
    .snapshot-card .sc-label {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin-bottom: 0.25rem;
        opacity: 0.75;
    }
    .snapshot-card .sc-value {
        font-size: 1.35rem;
        font-weight: 800;
        margin-bottom: 0.2rem;
    }
    .snapshot-card .sc-status {
        font-size: 0.78rem;
        font-weight: 600;
        border-radius: 6px;
        padding: 2px 8px;
        display: inline-block;
    }
    .sc-green  { background: rgba(39,174,96,0.15);  border-color: #27ae60; }
    .sc-yellow { background: rgba(243,156,18,0.15); border-color: #f39c12; }
    .sc-red    { background: rgba(231,76,60,0.15);  border-color: #e74c3c; }
    .sc-blue   { background: rgba(102,126,234,0.12); border-color: #667eea; }
    .sc-green  .sc-value, .sc-green  .sc-status { color: #2ecc71; }
    .sc-yellow .sc-value, .sc-yellow .sc-status { color: #f1c40f; }
    .sc-red    .sc-value, .sc-red    .sc-status { color: #e74c3c; }
    .sc-blue   .sc-value, .sc-blue   .sc-status { color: #667eea; }
    .sc-green  .sc-label { color: #aaa; }
    .sc-yellow .sc-label { color: #aaa; }
    .sc-red    .sc-label { color: #aaa; }
    .sc-blue   .sc-label { color: #aaa; }

    /* --- Health Score breakdown table -------------------------------------- */
    .health-breakdown {
        background: #1a1a2f;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        border: 1px solid #2a2a3d;
        margin-top: 0.5rem;
    }
    .health-breakdown table { width: 100%; border-collapse: collapse; }
    .health-breakdown td { padding: 0.35rem 0.5rem; color: #ccc; font-size: 0.9rem; }
    .health-breakdown td.pts-pos { color: #2ecc71; font-weight: 700; text-align: right; }
    .health-breakdown td.pts-neg { color: #e74c3c; font-weight: 700; text-align: right; }
    .health-breakdown td.pts-total {
        color: #fff; font-weight: 800; font-size: 1rem; text-align: right;
        border-top: 1px solid #444;
    }
    .health-breakdown tr.total-row td { border-top: 1px solid #444; padding-top: 0.6rem; }

    /* --- Anomaly / Finding card -------------------------------------------- */
    .finding-card {
        background: rgba(231,76,60,0.08);
        border: 1px solid rgba(231,76,60,0.35);
        border-left: 4px solid #e74c3c;
        border-radius: 8px;
        padding: 0.8rem 1rem;
        margin-bottom: 0.6rem;
    }
    .finding-card .fc-title { font-weight: 700; color: #e74c3c; font-size: 0.95rem; }
    .finding-card .fc-body  { color: #ccc; font-size: 0.88rem; margin-top: 0.25rem; }
    .finding-card .fc-reasons { color: #aaa; font-size: 0.82rem; margin-top: 0.2rem; }

    /* --- Tomorrow's action checklist --------------------------------------- */
    .action-item {
        background: #1e1e2f;
        border: 1px solid #2a2a3d;
        border-left: 4px solid #667eea;
        border-radius: 8px;
        padding: 0.7rem 1rem;
        margin-bottom: 0.5rem;
        color: #ddd;
        font-size: 0.92rem;
    }
    .action-item .ai-num { color: #667eea; font-weight: 700; margin-right: 0.5rem; }

    /* --- Structured insight block ------------------------------------------ */
    .section-block {
        background: #1a1a2f;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        margin-bottom: 0.75rem;
        border: 1px solid #2a2a3d;
    }
    .section-block .sb-key     { font-weight: 700; color: #667eea; font-size: 0.82rem;
                                  text-transform: uppercase; letter-spacing: 0.05em; }
    .section-block .sb-content { color: #ccc; font-size: 0.9rem; margin-top: 0.2rem; line-height: 1.5; }

    /* --- Table rank badges ------------------------------------------------- */
    .badge-rank-1 { background: #ffd700; color: #111; padding: 2px 8px;
                    border-radius: 6px; font-size: 0.8rem; font-weight: 700; }
    .badge-rank-2 { background: #c0c0c0; color: #111; padding: 2px 8px;
                    border-radius: 6px; font-size: 0.8rem; font-weight: 700; }
    .badge-rank-3 { background: #cd7f32; color: #fff; padding: 2px 8px;
                    border-radius: 6px; font-size: 0.8rem; font-weight: 700; }
    .badge-worst  { background: rgba(231,76,60,0.2); color: #e74c3c; padding: 2px 8px;
                    border-radius: 6px; font-size: 0.8rem; font-weight: 700;
                    border: 1px solid rgba(231,76,60,0.4); }
    .badge-vip    { background: rgba(102,126,234,0.2); color: #667eea; padding: 2px 8px;
                    border-radius: 6px; font-size: 0.8rem; font-weight: 700;
                    border: 1px solid rgba(102,126,234,0.4); }

    /* --- Report Reliability panel ------------------------------------------ */
    .reliability-panel {
        background: #1a1a2f;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        border: 1px solid #2a2a3d;
        margin-bottom: 1rem;
    }
    .reliability-panel .rp-title { font-size: 1rem; font-weight: 700; color: #e0e0e0;
                                    margin-bottom: 0.75rem; }
    .reliability-panel .rp-row { display: flex; justify-content: space-between;
                                  padding: 0.3rem 0; border-bottom: 1px solid #2a2a3d;
                                  font-size: 0.88rem; color: #bbb; }
    .reliability-panel .rp-row:last-child { border-bottom: none; }
    .reliability-panel .rp-val { font-weight: 700; color: #e0e0e0; }

    /* --- Data Quality Breakdown panel -------------------------------------- */
    .dq-panel {
        background: #1a1a2f;
        border-radius: 12px;
        padding: 1.4rem 1.6rem;
        border: 1px solid #2a2a3d;
        margin-bottom: 1.2rem;
    }
    .dq-panel .dq-row {
        display: flex; align-items: center; justify-content: space-between;
        padding: 0.55rem 0; border-bottom: 1px solid #252538;
        font-size: 0.9rem; gap: 0.5rem;
    }
    .dq-panel .dq-row:last-child { border-bottom: none; }
    .dq-panel .dq-label { color: #ccc; flex: 1; }
    .dq-panel .dq-detail { color: #888; font-size: 0.82rem; flex: 2; }
    .dq-panel .dq-pill {
        font-size: 0.78rem; font-weight: 700; padding: 2px 10px;
        border-radius: 8px; white-space: nowrap;
    }
    .dq-pill-good   { background: rgba(46,204,113,0.18); color: #2ecc71;
                      border: 1px solid rgba(46,204,113,0.35); }
    .dq-pill-warn   { background: rgba(241,196,15,0.18);  color: #f1c40f;
                      border: 1px solid rgba(241,196,15,0.35); }
    .dq-pill-bad    { background: rgba(231,76,60,0.18);   color: #e74c3c;
                      border: 1px solid rgba(231,76,60,0.35); }

    /* --- Business Roadmap timeline ---------------------------------------- */
    .roadmap-col {
        background: #1a1a2f;
        border-radius: 12px;
        padding: 1.2rem;
        border: 1px solid #2a2a3d;
        height: 100%;
    }
    .roadmap-col .rm-title {
        font-size: 0.95rem; font-weight: 800; text-transform: uppercase;
        letter-spacing: 0.06em; margin-bottom: 0.75rem; padding-bottom: 0.5rem;
        border-bottom: 2px solid;
    }
    .roadmap-col .rm-item {
        display: flex; align-items: flex-start; gap: 0.5rem;
        font-size: 0.88rem; color: #ccc; margin-bottom: 0.55rem; line-height: 1.5;
    }
    .roadmap-col .rm-num {
        font-size: 0.8rem; font-weight: 700; flex-shrink: 0;
        width: 1.4rem; text-align: center;
    }
    .rm-today  .rm-title { color: #e74c3c; border-color: #e74c3c; }
    .rm-today  .rm-num   { color: #e74c3c; }
    .rm-week   .rm-title { color: #f1c40f; border-color: #f1c40f; }
    .rm-week   .rm-num   { color: #f1c40f; }
    .rm-month  .rm-title { color: #667eea; border-color: #667eea; }
    .rm-month  .rm-num   { color: #667eea; }

    /* --- Disclaimer footer ------------------------------------------------ */
    .report-disclaimer {
        margin-top: 2rem;
        padding: 0.75rem 1rem;
        background: rgba(255,255,255,0.03);
        border-top: 1px solid #2a2a3d;
        border-radius: 0 0 8px 8px;
        font-size: 0.78rem;
        color: #666;
        line-height: 1.5;
    }

    /* --- Export panel cards ----------------------------------------------- */
    .export-card {
        background: #1a1a2f;
        border-radius: 12px;
        padding: 1.2rem 1rem;
        border: 1px solid #2a2a3d;
        text-align: center;
        height: 100%;
        transition: border-color 0.2s;
    }
    .export-card:hover { border-color: #667eea; }
    .export-card .ec-icon { font-size: 2rem; margin-bottom: 0.4rem; }
    .export-card .ec-title { font-size: 0.95rem; font-weight: 700; color: #e0e0e0;
                              margin-bottom: 0.3rem; }
    .export-card .ec-desc  { font-size: 0.82rem; color: #888; margin-bottom: 0.8rem;
                              line-height: 1.4; }

    /* --- Confidence explanation rows -------------------------------------- */
    .conf-row {
        display: flex; align-items: center; gap: 0.5rem;
        padding: 0.3rem 0; font-size: 0.9rem; color: #ccc;
    }
    .conf-row .cr-icon { font-size: 1rem; flex-shrink: 0; }
    .conf-row .cr-ok   { color: #2ecc71; }
    .conf-row .cr-warn { color: #f1c40f; }

    /* --- Customer segment cards ------------------------------------------- */
    .seg-card {
        background: #1a1a2f;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        border: 1px solid #2a2a3d;
        text-align: center;
    }
    .seg-card .sg-icon  { font-size: 1.6rem; margin-bottom: 0.3rem; }
    .seg-card .sg-label { font-size: 0.78rem; font-weight: 600; color: #888;
                          text-transform: uppercase; letter-spacing: 0.05em; }
    .seg-card .sg-count { font-size: 1.6rem; font-weight: 800; color: #e0e0e0;
                          line-height: 1.2; }
    .seg-card .sg-pct   { font-size: 0.82rem; color: #666; }

    /* --- Chat UI ---------------------------------------------------------- */
    .chat-suggestion {
        display: inline-block;
        background: rgba(102,126,234,0.12);
        border: 1px solid rgba(102,126,234,0.35);
        border-radius: 20px;
        padding: 4px 14px;
        font-size: 0.84rem;
        color: #667eea;
        margin: 0.2rem;
        cursor: pointer;
        transition: background 0.2s;
    }
    .chat-suggestion:hover { background: rgba(102,126,234,0.25); }

    /* --- Health score availability checklist ------------------------------ */
    .avail-row {
        display: flex; align-items: center; justify-content: space-between;
        padding: 0.45rem 0.75rem;
        border-bottom: 1px solid #252538;
        font-size: 0.9rem;
    }
    .avail-row:last-child { border-bottom: none; }
    .avail-row .ar-dim  { color: #ccc; font-weight: 600; }
    .avail-row .ar-note { color: #888; font-size: 0.82rem; }
    .avail-row .ar-ok   { color: #2ecc71; font-weight: 700; }
    .avail-row .ar-miss { color: #f1c40f; font-weight: 700; }

    /* --- Concentration / basket insight card ------------------------------ */
    .insight-callout {
        border-radius: 10px;
        padding: 0.9rem 1.1rem;
        margin-top: 0.5rem;
        font-size: 0.88rem;
        line-height: 1.5;
    }
    .insight-callout.ic-red    { background: rgba(231,76,60,0.10);
                                  border: 1px solid rgba(231,76,60,0.3);
                                  color: #f1908a; }
    .insight-callout.ic-yellow { background: rgba(241,196,15,0.10);
                                  border: 1px solid rgba(241,196,15,0.3);
                                  color: #f1c40f; }
    .insight-callout.ic-green  { background: rgba(46,204,113,0.10);
                                  border: 1px solid rgba(46,204,113,0.3);
                                  color: #2ecc71; }
    .insight-callout.ic-blue   { background: rgba(102,126,234,0.10);
                                  border: 1px solid rgba(102,126,234,0.3);
                                  color: #8fa8f8; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ─────────────────────────────────────────────────────────────────────────────
# Initialise session state for upload history
# ─────────────────────────────────────────────────────────────────────────────
if "upload_history" not in st.session_state:
    st.session_state.upload_history: list[FileMetadata] = []


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar navigation
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📊 BI Agent")
    st.caption("Autonomous Business Intelligence")
    st.divider()

    page = st.radio(
        label="Navigation",
        options=[
            "🏠 Dashboard",
            "📁 Upload Data",
            "🔄 Workflow Execution",
            "🔍 Data Preview",
            "🧼 Cleaning Report",
            "🛡️ Business Validation",
            "📊 Business Analytics",
            "🧠 Executive Intelligence",
            "🔍 AI Review",
            "📈 Visualisations",
            "📄 Reports",
            "💬 Ask My Data",
            "⚙️ Settings",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    st.caption("v1.0.0 · Production")



# ─────────────────────────────────────────────────────────────────────────────
# UX Helper functions
# ─────────────────────────────────────────────────────────────────────────────

def _snapshot_card(label: str, value: str, status: str, color: str) -> str:
    """Return an HTML Business Snapshot card.

    Args:
        label:  Short metric name (e.g. 'Revenue').
        value:  Formatted metric value (e.g. '₹73,259').
        status: Short status text shown as a pill (e.g. '✅ Healthy').
        color:  One of 'green', 'yellow', 'red', 'blue'.

    Returns:
        HTML string for the card.
    """
    return (
        f'<div class="snapshot-card sc-{color}">'
        f'<div class="sc-label">{label}</div>'
        f'<div class="sc-value">{value}</div>'
        f'<div class="sc-status">{status}</div>'
        f'</div>'
    )


def _render_business_snapshot(kpis: dict, exec_report: dict) -> None:
    """Render the Business Snapshot strip at the top of Executive Intelligence.

    Uses KPI data and the health score to assign green/yellow/red colors
    to each card, giving the business owner an instant visual overview.

    Args:
        kpis:        KPI dictionary from the analytics_report.
        exec_report: Executive report dictionary for health score.
    """
    total_revenue = kpis.get("total_revenue", 0)
    total_cost = kpis.get("total_cost", 0)
    gross_profit = kpis.get("gross_profit", 0)
    profit_margin = kpis.get("profit_margin_pct", 0)
    customer_count = kpis.get("customer_count", 0)
    repeat_customers = kpis.get("repeat_customers", 0)
    score = exec_report.get("business_health_score", 0)

    has_cost = total_cost > 0
    repeat_rate = (repeat_customers / customer_count * 100) if customer_count > 0 else 0

    # Revenue card
    rev_color = "green" if total_revenue > 0 else "red"
    rev_status = "✅ Recorded" if total_revenue > 0 else "❌ No Revenue"

    # Profit card
    if not has_cost:
        profit_val = "Cannot Calculate"
        profit_color = "yellow"
        profit_status = "⚠️ Cost data missing"
    elif gross_profit > 0:
        profit_val = f"₹{gross_profit:,.0f}"
        profit_color = "green"
        profit_status = f"✅ {profit_margin:.1f}% margin"
    else:
        profit_val = f"₹{gross_profit:,.0f}"
        profit_color = "red"
        profit_status = "❌ Loss recorded"

    # Customer loyalty card
    if repeat_rate >= 40:
        loyalty_color = "green"
        loyalty_status = "✅ Strong repeat buying"
    elif repeat_rate >= 20:
        loyalty_color = "yellow"
        loyalty_status = "⚠️ Low repeat buying"
    elif customer_count > 0:
        loyalty_color = "red"
        loyalty_status = "❌ Most customers buy once"
    else:
        loyalty_color = "blue"
        loyalty_status = "ℹ️ No customer data"

    # Health score card
    if score >= 75:
        score_color = "green"
        score_status = "✅ Healthy business"
    elif score >= 50:
        score_color = "yellow"
        score_status = "⚠️ Needs attention"
    else:
        score_color = "red"
        score_status = "❌ Critical issues"

    # Inventory status card
    inv_color = "yellow"
    inv_status = "⚠️ Not tracked"
    inv_val = "Unknown"

    # Data quality card
    dq_color = "green" if has_cost else "yellow"
    dq_status = "✅ Complete" if has_cost else "⚠️ Cost data missing"
    dq_val = "Complete" if has_cost else "Incomplete"

    st.markdown("#### 📊 Business Snapshot")
    cols = st.columns(7)
    cards = [
        ("Revenue", f"₹{total_revenue:,.0f}", rev_status, rev_color),
        ("Profit", profit_val, profit_status, profit_color),
        ("Repeat Customers", f"{repeat_rate:.0f}%", loyalty_status, loyalty_color),
        ("Inventory Status", inv_val, inv_status, inv_color),
        ("Data Quality", dq_val, dq_status, dq_color),
        ("Health Score", f"{score}/100", score_status, score_color),
        ("Overall Status", "See below", score_status, score_color),
    ]
    for col, (label, val, status, color) in zip(cols, cards):
        col.markdown(_snapshot_card(label, val, status, color), unsafe_allow_html=True)
    st.write("")


def _render_health_score_breakdown(score: int, score_breakdown: list) -> None:
    """Render an explained Business Health Score with the contributing factors.

    Args:
        score:           Integer score out of 100.
        score_breakdown: List of {factor: str, points: int} dicts from Gemini.
    """
    if score >= 75:
        color = "#2ecc71"
        label = "Healthy"
    elif score >= 50:
        color = "#f1c40f"
        label = "Needs Attention"
    else:
        color = "#e74c3c"
        label = "Critical Issues"

    st.markdown(
        f"""
        <div style="background:#1e1e2f; border-radius:12px; padding:1.5rem;
                    border:1px solid #2a2a3d; text-align:center; margin-bottom:1rem;">
            <p style="margin:0; font-size:0.85rem; color:#888; text-transform:uppercase;
                       letter-spacing:1px;">Business Health Score</p>
            <h1 style="margin:0.4rem 0; font-size:3.5rem; color:{color}; font-weight:800;">
                {score}/100</h1>
            <p style="margin:0; color:{color}; font-weight:700; font-size:1.1rem;">{label}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if score_breakdown:
        rows_html = ""
        for item in score_breakdown:
            if not isinstance(item, dict):
                continue
            factor = item.get("factor", "")
            pts = int(item.get("points", 0))
            pts_str = f"+{pts}" if pts > 0 else str(pts)
            pts_cls = "pts-pos" if pts > 0 else "pts-neg"
            rows_html += (
                f"<tr><td>{factor}</td>"
                f'<td class="{pts_cls}">{pts_str}</td></tr>'
            )

        rows_html += (
            f'<tr class="total-row"><td><strong>Final Score</strong></td>'
            f'<td class="pts-total">{score}</td></tr>'
        )

        st.markdown(
            f"""
            <div class="health-breakdown">
                <div style="font-size:0.85rem; color:#888; margin-bottom:0.5rem; font-weight:600;">
                    How this score is calculated:</div>
                <table>{rows_html}</table>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.write("")


def _render_anomaly_findings(analytics_report: dict, data_alerts: list) -> None:
    """Detect and display important anomalies in a styled 'Important Findings' section.

    Checks for: sales spikes, drops, zero-revenue days, missing cost/inventory data.
    Also shows Gemini-detected data_alerts from the executive report.

    Args:
        analytics_report: The full analytics_report dict from BusinessAnalyticsAgent.
        data_alerts:      List of {date, event, possible_reasons} from executive report.
    """
    findings: list[tuple[str, str, list[str]]] = []  # (title, body, reasons)

    kpis = analytics_report.get("kpis", {})
    charts = analytics_report.get("charts_data", {})

    # Missing cost data
    if kpis.get("total_cost", 0) == 0:
        findings.append((
            "⚠️ Product purchase costs are not recorded",
            "Because cost data is missing, we cannot tell you whether your business made a "
            "profit or a loss. Every sale recorded here shows revenue only.",
            ["Add a 'cost' or 'unit_cost' column to your sales file",
             "Without cost data, profit margin cannot be calculated"],
        ))

    # Missing inventory
    inventory = analytics_report.get("metrics", {}).get("inventory", {})
    if not inventory or inventory.get("inventory_value", 0) == 0:
        findings.append((
            "⚠️ Stock levels are not tracked in this file",
            "We do not have inventory data to tell you which products are running low "
            "or which have too much stock sitting unsold.",
            ["Add a 'stock' or 'quantity_on_hand' column to your file",
             "Without stock data, we cannot warn you before you run out of a product"],
        ))

    # Sales drops detected from daily chart data
    daily_sales = charts.get("daily_sales", {})
    if len(daily_sales) > 3:
        import numpy as _np
        vals = list(daily_sales.values())
        avg = _np.mean(vals) if vals else 0
        for date_key, rev in daily_sales.items():
            if avg > 0 and rev == 0:
                findings.append((
                    f"🔴 Zero revenue on {date_key}",
                    f"No sales were recorded on this date. Average daily revenue is "
                    f"₹{avg:,.0f}.",
                    ["Store may have been closed", "Public holiday", "Data not recorded",
                     "Very low customer traffic"],
                ))
            elif avg > 0 and rev < avg * 0.35:
                drop_pct = (avg - rev) / avg * 100
                findings.append((
                    f"📉 Sales dropped {drop_pct:.0f}% on {date_key}",
                    f"Revenue on this day was ₹{rev:,.0f}, compared to your average of "
                    f"₹{avg:,.0f}.",
                    ["Store may have been closed", "Public holiday", "Bad weather",
                     "Low customer traffic"],
                ))
            elif avg > 0 and rev > avg * 2.5:
                gain_pct = (rev - avg) / avg * 100
                findings.append((
                    f"📈 Sales spiked {gain_pct:.0f}% on {date_key}",
                    f"Revenue on this day was ₹{rev:,.0f}, much higher than your average "
                    f"₹{avg:,.0f}.",
                    ["Special event or sale", "Bulk order from one customer", "Seasonal demand"],
                ))

    # Add Gemini-detected alerts
    for alert in (data_alerts or []):
        if not isinstance(alert, dict):
            continue
        findings.append((
            f"🚨 {alert.get('event', 'Unusual activity detected')}",
            f"Date: {alert.get('date', 'Unknown')}",
            alert.get("possible_reasons", []),
        ))

    if not findings:
        return

    # Cap at 5 findings to avoid overwhelming the user
    findings = findings[:5]

    st.subheader("🚨 Important Findings")
    st.caption("These are things that stood out and need your attention.")
    for title, body, reasons in findings:
        reasons_html = ""
        if reasons:
            items = "".join(f"<li>{r}</li>" for r in reasons[:4])
            reasons_html = (
                f'<div class="fc-reasons"><strong>Possible reasons:</strong>'
                f'<ul style="margin:0.2rem 0 0 1rem; padding:0">{items}</ul></div>'
            )
        st.markdown(
            f"""
            <div class="finding-card">
                <div class="fc-title">{title}</div>
                <div class="fc-body">{body}</div>
                {reasons_html}
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.write("")


def _render_action_plan(exec_report: dict) -> None:
    """Render 'What Should I Do Tomorrow?' checklist from the executive report.

    Uses tomorrow_actions if available (new prompt field), falls back to
    priority_actions. Renders as styled numbered checklist items.

    Args:
        exec_report: The executive report dictionary.
    """
    actions = exec_report.get("tomorrow_actions") or exec_report.get("priority_actions") or []
    if not actions:
        return

    st.subheader("✅ What Should I Do Tomorrow?")
    st.caption(
        "These are the most important actions to take, based on your business data. "
        "Start with #1."
    )
    for i, action in enumerate(actions[:6], 1):
        st.markdown(
            f'<div class="action-item">'
            f'<span class="ai-num">#{i}</span>{action}'
            f'</div>',
            unsafe_allow_html=True,
        )
    st.write("")


def _render_structured_analysis(title: str, content: str, icon: str = "📌") -> None:
    """Render a structured analysis block with labeled sections.

    Breaks a long paragraph into labeled sub-blocks:
      📌 Key Finding  |  💼 Business Impact  |  ✅ Recommendation

    If the content is too short or does not contain sentences, renders
    it as a simple card instead.

    Args:
        title:   Section heading (e.g. 'Revenue Analysis').
        content: Analysis text from Gemini.
        icon:    Emoji prefix for the heading.
    """
    if not content or content == "N/A":
        return

    # Split into sentences for structured display
    import re
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', content.strip()) if s.strip()]

    if len(sentences) <= 2:
        # Short content — show as a simple card
        st.markdown(
            f"""
            <div class="section-block">
                <div class="sb-key">{icon} {title}</div>
                <div class="sb-content">{content}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # Split into 3 blocks: Finding, Impact, Recommendation
    third = max(1, len(sentences) // 3)
    finding   = " ".join(sentences[:third])
    impact    = " ".join(sentences[third: third * 2])
    recommend = " ".join(sentences[third * 2:])

    blocks = [
        ("📌 Key Finding", finding),
        ("💼 Business Impact", impact),
        ("✅ Recommendation", recommend),
    ]
    st.markdown(f"**{icon} {title}**")
    for block_label, block_content in blocks:
        if block_content:
            st.markdown(
                f"""
                <div class="section-block">
                    <div class="sb-key">{block_label}</div>
                    <div class="sb-content">{block_content}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _render_validation_score_breakdown(report: dict) -> None:
    """Render a data quality score breakdown panel explaining sub-dimensions in detail."""
    score = report.get("quality_score", 100)
    failed_rules = report.get("failed_rules", [])

    missing_data_issues = []
    business_rule_issues = []
    consistency_issues = []
    date_quality_issues = []

    for r in failed_rules:
        r_name = r.get("rule", "").lower()
        sev = r.get("severity", "").lower()

        if any(w in r_name for w in ["missing_primary", "blank_customer", "blank_supplier", "impossible_dates"]):
            missing_data_issues.append(r)
        elif any(w in r_name for w in ["future_dates", "date_range"]):
            date_quality_issues.append(r)
        elif sev == "error" or any(w in r_name for w in ["empty_dataset", "missing_business_concepts", "negative_price", "negative_quantity", "negative_revenue", "negative_stock"]):
            business_rule_issues.append(r)
        else:
            consistency_issues.append(r)

    dup_removed = 0
    cleaning_rep = st.session_state.get("cleaning_report")
    if cleaning_rep:
        dup_removed = cleaning_rep.get("duplicates_removed", 0)

    def get_status_pill(issues_list, name=""):
        if name == "Duplicates":
            if dup_removed > 0:
                return f'<span class="dq-pill dq-pill-warn">⚠️ {dup_removed} Removed</span>', f"Removed {dup_removed} duplicate rows during cleaning."
            else:
                return '<span class="dq-pill dq-pill-good">✅ Good</span>', "No duplicate records found."

        if not issues_list:
            return '<span class="dq-pill dq-pill-good">✅ Good</span>', "All checks passed successfully."

        has_error = any(r.get("severity", "").lower() == "error" for r in issues_list)
        if has_error:
            return f'<span class="dq-pill dq-pill-bad">❌ Critical ({len(issues_list)})</span>', issues_list[0].get("message", "")
        else:
            return f'<span class="dq-pill dq-pill-warn">⚠️ Issues ({len(issues_list)})</span>', issues_list[0].get("message", "")

    p_missing_pill, p_missing_detail = get_status_pill(missing_data_issues)
    p_biz_pill, p_biz_detail = get_status_pill(business_rule_issues)
    p_consistency_pill, p_consistency_detail = get_status_pill(consistency_issues)
    p_dup_pill, p_dup_detail = get_status_pill([], "Duplicates")
    p_date_pill, p_date_detail = get_status_pill(date_quality_issues)

    score_color = "#2ecc71" if score >= 80 else ("#f1c40f" if score >= 50 else "#e74c3c")
    score_level = "Excellent" if score >= 80 else ("Fair (Warnings Found)" if score >= 50 else "Critical Issues Detected")

    html_content = f"""<div class="dq-panel">
<div style="text-align: center; margin-bottom: 1.5rem;">
<p style="margin: 0; font-size: 1.1rem; color: #888; text-transform: uppercase; letter-spacing: 1px;">Overall Data Quality</p>
<h1 style="margin: 0.5rem 0; font-size: 3.8rem; color: {score_color}; font-weight: 800;">{score} / 100</h1>
<p style="margin: 0; font-size: 1.1rem; color: #ccc; font-weight: 600;">Status: <span style="color: {score_color};">{score_level}</span></p>
</div>
<div style="font-size:0.85rem; color:#888; margin-bottom:0.75rem; font-weight:600; border-bottom: 1px solid #2a2a3d; padding-bottom: 0.4rem;">
Data Quality Breakdown:
</div>
<div class="dq-row">
<span style="font-size: 1.1rem;">🔍</span>
<span class="dq-label"><strong>Missing Data</strong></span>
<span class="dq-detail">{p_missing_detail}</span>
{p_missing_pill}
</div>
<div class="dq-row">
<span style="font-size: 1.1rem;">⚖️</span>
<span class="dq-label"><strong>Business Rules</strong></span>
<span class="dq-detail">{p_biz_detail}</span>
{p_biz_pill}
</div>
<div class="dq-row">
<span style="font-size: 1.1rem;">🔗</span>
<span class="dq-label"><strong>Data Consistency</strong></span>
<span class="dq-detail">{p_consistency_detail}</span>
{p_consistency_pill}
</div>
<div class="dq-row">
<span style="font-size: 1.1rem;">🔁</span>
<span class="dq-label"><strong>Duplicate Records</strong></span>
<span class="dq-detail">{p_dup_detail}</span>
{p_dup_pill}
</div>
<div class="dq-row">
<span style="font-size: 1.1rem;">📅</span>
<span class="dq-label"><strong>Date Quality</strong></span>
<span class="dq-detail">{p_date_detail}</span>
{p_date_pill}
</div>
</div>"""
    st.markdown(html_content, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# Page router
# ─────────────────────────────────────────────────────────────────────────────

def _page_dashboard() -> None:
    """Render the dashboard overview page."""
    st.markdown('<p class="main-header">Business Intelligence Agent</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">'
        "Autonomous AI-powered analysis for small retail businesses"
        "</p>",
        unsafe_allow_html=True,
    )

    # Dynamic file count from session state
    file_count = len(st.session_state.upload_history)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="Files Uploaded", value=str(file_count) if file_count else "—")
    with col2:
        st.metric(label="Analyses Run", value="—", delta=None)
    with col3:
        st.metric(label="Reports Generated", value="—", delta=None)
    with col4:
        st.metric(label="System Status", value="Online")

    st.divider()

    st.markdown(
        """
        <div class="card">
            <h3>🚀 Getting Started</h3>
            <p>
                Upload a CSV or Excel file from your business (sales, inventory,
                expenses) and the AI agents will automatically clean, validate,
                analyse, and generate actionable recommendations.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            """
            <div class="card">
                <h3>🤖 Multi-Agent Pipeline</h3>
                <p>Data Cleaning → Validation → Analysis → Recommendations → Reporting</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="card">
                <h3>📊 Smart Visualisations</h3>
                <p>Auto-generated charts and insights powered by Google Gemini.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _page_upload() -> None:
    """Render the file upload page with multi-file support.

    Uses the backend FileService to validate, save, and extract metadata.
    Displays per-file results and maintains an upload history in session state.
    """
    st.header("📁 Upload Business Data")
    st.write(
        "Upload one or more **CSV** or **Excel** files for autonomous analysis. "
        "Maximum file size: **100 MB**."
    )

    # --- File uploader (multi-file) ------------------------------------------
    uploaded_files = st.file_uploader(
        "Choose files",
        type=["csv", "xlsx", "xls"],
        accept_multiple_files=True,
        help="Supported formats: CSV (.csv), Excel (.xlsx, .xls).  Max 100 MB per file.",
        key="file_uploader",
    )

    if not uploaded_files:
        st.info("Drag and drop files above, or click **Browse files**.")
        _render_upload_history()
        return

    # --- Process each uploaded file ------------------------------------------
    service = FileService()

    successes: list[FileMetadata] = []
    failures: list[tuple[str, str]] = []  # (filename, error_message)

    for uploaded_file in uploaded_files:
        filename: str = uploaded_file.name
        size_bytes: int = uploaded_file.size

        try:
            metadata = service.upload(
                file_data=uploaded_file,
                filename=filename,
                size_bytes=size_bytes,
            )
            successes.append(metadata)

            # Persist to session state (avoid duplicates by saved_filename)
            existing_names = {m.saved_filename for m in st.session_state.upload_history}
            if metadata.saved_filename not in existing_names:
                st.session_state.upload_history.append(metadata)

        except FileExtensionError as exc:
            failures.append((filename, str(exc)))
        except FileSizeError as exc:
            failures.append((filename, str(exc)))
        except FileSaveError as exc:
            failures.append((filename, f"Save failed: {exc}"))
        except Exception as exc:  # noqa: BLE001 — catch-all for unexpected errors
            failures.append((filename, f"Unexpected error: {exc}"))

    # --- Display results -----------------------------------------------------
    if successes:
        st.success(f"✅  **{len(successes)}** file(s) uploaded successfully!")

        # Build an HTML table for uploaded file metadata
        table_rows = ""
        for meta in successes:
            ts = meta.upload_timestamp.strftime("%Y-%m-%d %H:%M:%S UTC")
            table_rows += (
                f"<tr>"
                f'<td>{meta.filename}</td>'
                f'<td><code>{meta.extension}</code></td>'
                f'<td>{meta.size_display}</td>'
                f'<td>{ts}</td>'
                f'<td><span class="badge-ok">Saved</span></td>'
                f"</tr>"
            )

        st.markdown(
            f"""
            <table class="upload-table">
                <thead>
                    <tr>
                        <th>Filename</th>
                        <th>Type</th>
                        <th>Size</th>
                        <th>Uploaded At</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>{table_rows}</tbody>
            </table>
            """,
            unsafe_allow_html=True,
        )

    if failures:
        st.error(f"❌  **{len(failures)}** file(s) failed validation:")
        for fname, reason in failures:
            st.markdown(f"- **{fname}**: {reason}")

    st.divider()
    _render_upload_history()


def _render_upload_history() -> None:
    """Display the cumulative upload history from session state."""
    history: list[FileMetadata] = st.session_state.upload_history

    if not history:
        return

    with st.expander(f"📂 Upload History ({len(history)} file(s))", expanded=False):
        table_rows = ""
        for meta in reversed(history):  # newest first
            ts = meta.upload_timestamp.strftime("%Y-%m-%d %H:%M:%S UTC")
            table_rows += (
                f"<tr>"
                f"<td>{meta.filename}</td>"
                f"<td><code>{meta.extension}</code></td>"
                f"<td>{meta.size_display}</td>"
                f"<td>{ts}</td>"
                f"</tr>"
            )

        st.markdown(
            f"""
            <table class="upload-table">
                <thead>
                    <tr>
                        <th>Filename</th>
                        <th>Type</th>
                        <th>Size</th>
                        <th>Uploaded At</th>
                    </tr>
                </thead>
                <tbody>{table_rows}</tbody>
            </table>
            """,
            unsafe_allow_html=True,
        )


def _page_workflow_execution() -> None:
    """Render the LangGraph workflow orchestrator page."""
    import time
    import asyncio
    import pandas as pd
    import streamlit as st

    st.header("🔄 Workflow Execution")
    st.write("Execute the unified multi-agent LangGraph BI workflow on transactional retail data.")

    history: list[FileMetadata] = st.session_state.get("upload_history", [])

    if not history:
        st.info("No files uploaded yet. Go to **📁 Upload Data** first.")
        return

    file_options = {meta.filename: meta for meta in history}
    selected_name = st.selectbox(
        "Select a file to run the pipeline",
        options=list(file_options.keys()),
        help="Choose from your previously uploaded files.",
    )

    if not selected_name:
        return

    selected_meta = file_options[selected_name]

    # --- Render Workflow Graph ---
    st.write("")
    st.subheader("💡 Multi-Agent Workflow Blueprint")
    st.markdown(
        """
        ```mermaid
        graph TD
            START([START]) --> clean[🧼 1. Data Cleaning Node]
            clean --> val[🛡️ 2. Business Validation Node]
            val --> dec{{🧭 Decision Router}}
            
            dec -- Critical Errors & Retry < 1 --> clean
            dec -- Critical Errors & Retry >= 1 --> HALT([❌ END: Failed Validation])
            dec -- No Critical Errors --> anal[📊 3. Business Analytics Node]
            
            anal --> exec[🧠 4. Executive CBO Node]
            exec --> SUCCESS([✅ END: Success])
        ```
        """,
    )
    st.caption("The pipeline runs in a linear execution sequence, with an automatic single-retry correction loop on the cleaning node if validation fails.")

    # --- Run Workflow ---
    if st.button("🚀 Run Workflow Pipeline", type="primary"):
        try:
            if selected_meta.extension == ".csv":
                df = pd.read_csv(selected_meta.file_path)
            else:
                df = pd.read_excel(selected_meta.file_path, sheet_name=0)
        except Exception as exc:
            st.error(f"❌ Error reading file: {exc}")
            return

        start_time = time.time()
        with st.spinner("Executing LangGraph BI Pipeline (Cleaning -> Validation -> Analytics -> CBO Advice)..."):
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    final_state = loop.run_until_complete(run_business_workflow(df, selected_name))
                finally:
                    loop.close()
            except Exception:
                final_state = asyncio.run(run_business_workflow(df, selected_name))

        end_time = time.time()
        elapsed = end_time - start_time

        # Save to session state for visualization page-by-page
        st.session_state["workflow_final_state"] = final_state
        st.session_state["workflow_elapsed"] = elapsed
        st.session_state["workflow_file_name"] = selected_name

        # Propagate intermediate agent outputs to page-specific states
        st.session_state["cleaned_data"] = final_state.get("cleaned_data")
        st.session_state["cleaned_file_name"] = selected_name

        st.session_state["validation_report"] = final_state.get("validation_report")
        st.session_state["validation_file_name"] = selected_name

        st.session_state["analytics_report"] = final_state.get("analytics_report")
        st.session_state["analytics_file_name"] = selected_name

        st.session_state["executive_report"] = final_state.get("executive_report")
        st.session_state["executive_file_name"] = selected_name

        st.session_state["critic_report"] = final_state.get("critic_report")
        st.session_state["critic_file_name"] = selected_name

    # --- Render Workflow Results ---
    final_state = st.session_state.get("workflow_final_state")
    workflow_elapsed = st.session_state.get("workflow_elapsed", 0.0)
    workflow_file_name = st.session_state.get("workflow_file_name")

    if final_state is None or workflow_file_name != selected_name:
        st.info("Click **🚀 Run Workflow Pipeline** to begin orchestration.")
        return

    status = final_state.get("workflow_status", "unknown")
    current_step = final_state.get("current_step", "START")
    completed = final_state.get("completed_steps", [])
    errors = final_state.get("errors", [])

    st.divider()
    st.subheader("📊 Execution Results")

    # Metrics
    c1, c2, c3 = st.columns(3)
    c1.metric("Execution Status", status.upper())
    c2.metric("Current Step", current_step)
    c3.metric("Execution Time", f"{workflow_elapsed:.2f} seconds")

    # Completed steps list
    st.markdown("### Completed Nodes:")
    for idx, step in enumerate(completed):
        st.success(f"✓ Step {idx+1}: **{step}**")

    # Warnings / Errors
    if errors:
        st.markdown("### ⚠️ Workflow Logs & Errors:")
        for err in errors:
            st.warning(err)

    if status == "success":
        st.balloons()
        st.success("🎉 Multi-agent workflow completed successfully! Navigate to **🔍 Data Preview**, **🧼 Cleaning Report**, **🛡️ Business Validation**, **📊 Business Analytics**, and **🧠 Executive Intelligence** to view detailed insights.")
    else:
        st.error(f"❌ Workflow halted on status: {status.upper()}")


def _page_data_preview() -> None:
    """Render the data preview page with schema detection.

    Allows the user to select a previously uploaded file, parses it
    with DataPreviewService, and displays the results in expandable
    sections.  This page is read-only — no data modification occurs.
    """
    st.header("🔍 Data Preview")
    st.write("Select an uploaded file to inspect its structure and contents.")

    # --- File selection -------------------------------------------------------
    history: list[FileMetadata] = st.session_state.get("upload_history", [])

    if not history:
        st.info("No files uploaded yet.  Go to **📁 Upload Data** first.")
        return

    file_options = {meta.filename: meta for meta in history}
    selected_name = st.selectbox(
        "Select a file to preview",
        options=list(file_options.keys()),
        help="Choose from your previously uploaded files.",
    )

    if not selected_name:
        return

    selected_meta = file_options[selected_name]

    # --- Generate preview on button click ------------------------------------
    if st.button("🔍 Generate Preview", type="primary"):
        try:
            service = DataPreviewService()
            summary = service.preview(selected_meta.file_path)

            # Store in session state so it persists across reruns
            st.session_state["current_preview"] = summary
            st.session_state["current_preview_file"] = selected_name
        except DataPreviewError as exc:
            st.error(f"❌ Preview failed: {exc}")
            return
        except Exception as exc:  # noqa: BLE001
            st.error(f"❌ Unexpected error: {exc}")
            return

    # --- Render preview if available -----------------------------------------
    summary: PreviewSummary | None = st.session_state.get("current_preview")
    preview_file: str | None = st.session_state.get("current_preview_file")

    if summary is None or preview_file != selected_name:
        st.info('Click **🔍 Generate Preview** to analyse the selected file.')
        return

    st.success(f"✅ Preview generated for **{summary.filename}**")
    st.divider()

    # ── Section 1: Dataset Summary ──────────────────────────────────────────
    with st.expander("📋 Dataset Summary", expanded=True):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Rows", f"{summary.row_count:,}")
        c2.metric("Columns", str(summary.column_count))
        c3.metric("Duplicates", f"{summary.duplicate_row_count:,}")
        c4.metric("Memory", summary.memory_usage_display)

        st.markdown("**Column categories detected:**")
        tag_cols = st.columns(3)
        with tag_cols[0]:
            st.markdown(f"🔢 **Numeric:** {len(summary.numeric_columns)}")
            if summary.numeric_columns:
                st.caption(", ".join(summary.numeric_columns))
        with tag_cols[1]:
            st.markdown(f"📅 **Date:** {len(summary.date_columns)}")
            if summary.date_columns:
                st.caption(", ".join(summary.date_columns))
        with tag_cols[2]:
            st.markdown(f"🏷️ **Categorical:** {len(summary.categorical_columns)}")
            if summary.categorical_columns:
                st.caption(", ".join(summary.categorical_columns))

    # ── Section 2: Column Information ───────────────────────────────────────
    with st.expander("📊 Column Information", expanded=True):
        col_data = [
            {
                "Column": ci.name,
                "Data Type": ci.dtype,
                "Category": ci.category.capitalize(),
                "Unique Values": ci.unique_count,
                "Missing": ci.missing_count,
                "Missing %": f"{ci.missing_pct:.1f}%",
            }
            for ci in summary.columns
        ]
        st.dataframe(
            col_data,
            use_container_width=True,
            hide_index=True,
        )

    # ── Section 3: Missing Values ──────────────────────────────────────────
    with st.expander("⚠️ Missing Values", expanded=False):
        missing_cols = [ci for ci in summary.columns if ci.missing_count > 0]
        if not missing_cols:
            st.success("No missing values detected — dataset is complete! ✨")
        else:
            st.warning(f"{len(missing_cols)} column(s) contain missing values.")
            missing_data = [
                {
                    "Column": ci.name,
                    "Missing Count": ci.missing_count,
                    "Missing %": f"{ci.missing_pct:.1f}%",
                    "Data Type": ci.dtype,
                }
                for ci in missing_cols
            ]
            st.dataframe(missing_data, use_container_width=True, hide_index=True)

    # ── Section 4: Duplicate Rows ──────────────────────────────────────────
    with st.expander("🔁 Duplicate Rows", expanded=False):
        if summary.duplicate_row_count == 0:
            st.success("No duplicate rows detected. ✨")
        else:
            st.warning(
                f"**{summary.duplicate_row_count:,}** duplicate row(s) found "
                f"out of {summary.row_count:,} total rows "
                f"({summary.duplicate_row_count / summary.row_count * 100:.1f}%)."
            )

    # ── Section 5: Data Types ──────────────────────────────────────────────
    with st.expander("🏗️ Data Types", expanded=False):
        dtype_data = [
            {"Column": ci.name, "Pandas dtype": ci.dtype, "Category": ci.category.capitalize()}
            for ci in summary.columns
        ]
        st.dataframe(dtype_data, use_container_width=True, hide_index=True)

    # ── Section 6: First 10 Rows ──────────────────────────────────────────
    with st.expander(f"📄 First {len(summary.head_rows)} Rows", expanded=True):
        import pandas as pd  # local import — only needed for display
        head_df = pd.DataFrame(summary.head_rows)
        st.dataframe(head_df, use_container_width=True, hide_index=False)

    # ── Section 7: Memory Usage ───────────────────────────────────────────
    with st.expander("💾 Memory Usage", expanded=False):
        st.metric("Total Memory", summary.memory_usage_display)
        st.caption(
            f"Deep memory introspection: {summary.memory_usage_bytes:,} bytes "
            f"across {summary.column_count} columns and {summary.row_count:,} rows."
        )


def _page_cleaning_report() -> None:
    """Render the data cleaning report page.

    Allows the user to select an uploaded file, runs the DataCleaningAgent,
    and displays the cleaning report summary, original vs cleaned metrics,
    renamed columns, text/numeric formatting, and errors/warnings.
    """
    import asyncio
    import pandas as pd

    st.header("🧼 Data Cleaning Report")
    st.write("Clean your dataset using deterministic, business-aware retail data rules.")

    history: list[FileMetadata] = st.session_state.get("upload_history", [])

    if not history:
        st.info("No files uploaded yet. Go to **📁 Upload Data** first.")
        return

    file_options = {meta.filename: meta for meta in history}
    selected_name = st.selectbox(
        "Select a file to clean",
        options=list(file_options.keys()),
        help="Choose from your previously uploaded files.",
    )

    if not selected_name:
        return

    selected_meta = file_options[selected_name]

    # --- Run Cleaning Agent ---
    if st.button("🧼 Run Data Cleaning Agent", type="primary"):
        try:
            # Load raw data
            if selected_meta.extension == ".csv":
                df_raw = pd.read_csv(selected_meta.file_path)
            else:
                df_raw = pd.read_excel(selected_meta.file_path, sheet_name=0)

            agent = DataCleaningAgent()
            agent_input = AgentInput(data=df_raw, metadata={"filename": selected_name})

            # Run async coroutine safely inside streamlit
            with st.spinner("Cleaning dataset and applying business constraints..."):
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        result = loop.run_until_complete(agent.execute(agent_input))
                    finally:
                        loop.close()
                except Exception:
                    result = asyncio.run(agent.execute(agent_input))

            if result.status == "success":
                st.session_state["cleaned_data"] = result.data
                st.session_state["cleaning_report"] = result.metadata["cleaning_report"]
                st.session_state["cleaned_file_name"] = selected_name
                st.success(f"✅ Dataset **{selected_name}** cleaned successfully!")
            else:
                st.error(f"❌ Cleaning agent failed: {', '.join(result.errors)}")
                return

        except Exception as exc:
            st.error(f"❌ Error reading file: {exc}")
            return

    # --- Render Report if Available ---
    cleaned_df = st.session_state.get("cleaned_data")
    report = st.session_state.get("cleaning_report")
    cleaned_file_name = st.session_state.get("cleaned_file_name")

    if cleaned_df is None or report is None or cleaned_file_name != selected_name:
        st.info("Click **🧼 Run Data Cleaning Agent** to clean this file and generate a report.")
        return

    # 1. Metric Display
    st.divider()
    st.subheader("📊 Execution Metrics")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Original Rows", f"{report['initial_rows']:,}")
    c2.metric("Clean Rows", f"{report['final_rows']:,}")
    c3.metric("Rows Removed", f"{report['rows_removed']:,}")
    c4.metric("Duplicates Removed", f"{report['duplicates_removed']:,}")

    # 2. Columns Renamed & Concept Matching
    with st.expander("🔄 Concept Matching & Column Renaming", expanded=True):
        renamed = report.get("columns_renamed", {})
        if not renamed:
            st.info("No columns required renaming. All column names are already standardised!")
        else:
            rename_data = [{"Original Column": k, "Renamed Standard Column": v} for k, v in renamed.items()]
            st.dataframe(rename_data, use_container_width=True, hide_index=True)

    # 3. Data Type & Date Conversions
    with st.expander("🏗️ Data Type & Date Conversions", expanded=False):
        conversions = report.get("data_type_conversions", {})
        date_convs = report.get("date_conversions", [])

        if not conversions and not date_convs:
            st.info("No data type conversions were required.")
        else:
            if conversions:
                st.markdown("**Type Conversions:**")
                conv_data = [{"Column": col, "Original Type": details["from"], "New Type": details["to"]} for col, details in conversions.items()]
                st.dataframe(conv_data, use_container_width=True, hide_index=True)
            if date_convs:
                st.markdown("**Date Conversions:**")
                st.write(", ".join([f"`{c}`" for c in date_convs]))

    # 4. Null & Invalid Values
    with st.expander("⚠️ Null & Invalid Values Handled", expanded=False):
        nulls = report.get("null_values_handled", {})
        invalids = report.get("invalid_values_found", {})

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**Null Values Handled:**")
            if not nulls:
                st.success("No missing values required handling. ✨")
            else:
                null_data = [{"Column": col, "Missing Values Handled": count} for col, count in nulls.items()]
                st.dataframe(null_data, use_container_width=True, hide_index=True)
        with col_b:
            st.markdown("**Invalid Business Values Found:**")
            if not invalids:
                st.success("No invalid business logical values detected. ✨")
            else:
                invalid_data = [{"Column": col, "Violating Records Found": count} for col, count in invalids.items()]
                st.dataframe(invalid_data, use_container_width=True, hide_index=True)

    # 5. Cleaning Warnings
    with st.expander("🚨 Cleaning Warnings", expanded=True):
        warnings = report.get("warnings", [])
        if not warnings:
            st.success("Cleaning completed with zero warnings! Clean dataset looks robust.")
        else:
            st.warning(f"Found {len(warnings)} cleaning warning(s) that require review:")
            for w in warnings:
                st.markdown(f"- {w}")

    # 6. Preview Cleaned Dataset
    st.subheader(f"📄 Preview of Cleaned Dataset (First 10 Rows)")
    st.dataframe(cleaned_df.head(10), use_container_width=True, hide_index=False)

    # 7. Download Button
    csv_bytes = cleaned_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Cleaned CSV File",
        data=csv_bytes,
        file_name=f"cleaned_{selected_name}",
        mime="text/csv",
        help="Download the standardised and cleaned dataset in CSV format."
    )


def _page_business_validation() -> None:
    """Render the business validation page.

    Enforces 20 retail business rules on the selected dataset, computes a
    data quality score, compiles passed/failed checks, and lists validation warnings.
    """
    import asyncio
    import pandas as pd

    st.header("🛡️ Business Validation")
    st.write("Evaluate the quality and business consistency of your retail dataset.")

    history: list[FileMetadata] = st.session_state.get("upload_history", [])

    if not history:
        st.info("No files uploaded yet. Go to **📁 Upload Data** first.")
        return

    file_options = {meta.filename: meta for meta in history}
    selected_name = st.selectbox(
        "Select a file to validate",
        options=list(file_options.keys()),
        help="Choose from your previously uploaded files.",
    )

    if not selected_name:
        return

    selected_meta = file_options[selected_name]

    # --- Check for Cleaned Data ---
    cleaned_df = st.session_state.get("cleaned_data")
    cleaned_file_name = st.session_state.get("cleaned_file_name")

    is_cleaned = (cleaned_df is not None) and (cleaned_file_name == selected_name)

    if is_cleaned:
        st.success(f"🧹 **Cleaned version** of '{selected_name}' is loaded and will be validated.")
        df_to_validate = cleaned_df
    else:
        st.info(f"ℹ️ No cleaned version of '{selected_name}' found. Validating the raw file directly.")
        try:
            if selected_meta.extension == ".csv":
                df_to_validate = pd.read_csv(selected_meta.file_path)
            else:
                df_to_validate = pd.read_excel(selected_meta.file_path, sheet_name=0)
        except Exception as exc:
            st.error(f"❌ Error reading raw file: {exc}")
            return

    # --- Run Validation Agent ---
    if st.button("🛡️ Run Business Validation", type="primary"):
        try:
            agent = DataValidationAgent()
            agent_input = AgentInput(data=df_to_validate, metadata={"filename": selected_name})

            with st.spinner("Enforcing business logical constraints and scoring data..."):
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        result = loop.run_until_complete(agent.execute(agent_input))
                    finally:
                        loop.close()
                except Exception:
                    result = asyncio.run(agent.execute(agent_input))

            if result.status == "success":
                st.session_state["validation_report"] = result.metadata["validation_report"]
                st.session_state["validated_file_name"] = selected_name
                st.success(f"✅ Validation completed for **{selected_name}**!")
            else:
                st.error(f"❌ Validation failed: {', '.join(result.errors)}")
                return

        except Exception as exc:
            st.error(f"❌ Unexpected validation error: {exc}")
            return

    # --- Render Report if Available ---
    report = st.session_state.get("validation_report")
    validated_file_name = st.session_state.get("validated_file_name")

    if report is None or validated_file_name != selected_name:
        st.info("Click **🛡️ Run Business Validation** to evaluate the dataset.")
        return

    # 1. Quality Score display
    st.divider()
    _render_validation_score_breakdown(report)

    # 2. Validation Summary Cards
    st.write("")
    sum_data = report["validation_summary"]
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Rules Checked", str(sum_data["total_rules_checked"]))
    col2.metric("Rules Passed", str(sum_data["passed_count"]))
    col3.metric("Rules Failed", str(sum_data["failed_count"]))
    col4.metric("Critical Errors", str(sum_data["critical_errors_count"]))
    col5.metric("Warnings Raised", str(sum_data["warnings_count"]))

    # 3. Errors Expander
    errors = report.get("errors", [])
    if errors:
        with st.expander(f"🔴 Critical Errors ({len(errors)})", expanded=True):
            for err in errors:
                st.error(f"❌ {err}")

    # 4. Warnings Expander
    warnings = report.get("warnings", [])
    if warnings:
        with st.expander(f"🟡 Validation Warnings ({len(warnings)})", expanded=True):
            for warn in warnings:
                st.warning(f"⚠️ {warn}")

    # 5. Failed Rules Details
    failed_rules = report.get("failed_rules", [])
    with st.expander(f"❌ Failed Rules Details ({len(failed_rules)})", expanded=False):
        if not failed_rules:
            st.success("No rules failed! Your dataset passes all retail business checks. 🎉")
        else:
            failed_data = [
                {
                    "Rule Identifier": r["rule"],
                    "Rule Description": r["description"],
                    "Severity": r["severity"].upper(),
                    "Message Details": r["message"],
                    "Records Affected": f"{r['affected_records']:,}",
                }
                for r in failed_rules
            ]
            st.dataframe(failed_data, use_container_width=True, hide_index=True)

    # 6. Passed Rules Details
    passed_rules = report.get("passed_rules", [])
    with st.expander(f"💚 Passed Rules Details ({len(passed_rules)})", expanded=False):
        if not passed_rules:
            st.warning("No rules passed.")
        else:
            passed_data = [
                {"Rule Identifier": r["rule"], "Rule Description": r["description"]}
                for r in passed_rules
            ]
            st.dataframe(passed_data, use_container_width=True, hide_index=True)


def _page_business_analytics() -> None:
    """Render the Business Analytics page.

    Calculates and displays core KPIs, sales trends, top lists (products, customers),
    inventory metrics, and charts using deterministic calculations.
    """
    import asyncio
    import pandas as pd
    import streamlit as st

    st.header("📊 Business Analytics")
    st.write("Deterministic retail business intelligence and performance reporting.")

    history: list[FileMetadata] = st.session_state.get("upload_history", [])

    if not history:
        st.info("No files uploaded yet. Go to **📁 Upload Data** first.")
        return

    file_options = {meta.filename: meta for meta in history}
    selected_name = st.selectbox(
        "Select a file for analytics",
        options=list(file_options.keys()),
        help="Choose from your previously uploaded files.",
    )

    if not selected_name:
        return

    selected_meta = file_options[selected_name]

    # --- Check for Cleaned / Validated Data ---
    cleaned_df = st.session_state.get("cleaned_data")
    cleaned_file_name = st.session_state.get("cleaned_file_name")

    is_cleaned = (cleaned_df is not None) and (cleaned_file_name == selected_name)

    if is_cleaned:
        st.success(f"🧹 **Cleaned version** of '{selected_name}' is loaded and will be analysed.")
        df_to_analyse = cleaned_df
    else:
        st.info(f"ℹ️ No cleaned version of '{selected_name}' found. Analysing raw file directly.")
        try:
            if selected_meta.extension == ".csv":
                df_to_analyse = pd.read_csv(selected_meta.file_path)
            else:
                df_to_analyse = pd.read_excel(selected_meta.file_path, sheet_name=0)
        except Exception as exc:
            st.error(f"❌ Error reading raw file: {exc}")
            return

    # --- Dataset Compatibility Check ---
    # The Business Analytics Agent requires 'date' and 'product' columns.
    # If they are absent, show a friendly incompatibility message instead of
    # silently failing inside the agent.
    cols = set(df_to_analyse.columns)
    missing_cols = []
    if "date" not in cols:
        missing_cols.append("`date`")
    if "product" not in cols:
        missing_cols.append("`product`")

    if missing_cols:
        st.warning(
            f"⚠️ **Incompatible Dataset** — The selected file **'{selected_name}'** is missing "
            f"the required column(s): {', '.join(missing_cols)}.\n\n"
            "The Business Analytics Agent is designed for **retail sales transaction files** "
            "that contain at minimum:\n"
            "- A **date** column (transaction date / invoice date)\n"
            "- A **product** column (product name, item, SKU, or description)\n"
            "- A **revenue** column (`amount`, `total`) *or* **price + quantity** columns\n\n"
            "**Files such as supplier lists, customer directories, or inventory catalogues "
            "are not supported.** Please upload or select a transactional sales dataset."
        )
        st.button("📊 Run Business Analytics", type="primary", disabled=True)
        return

    # --- Run Analytics Agent ---
    if st.button("📊 Run Business Analytics", type="primary"):
        try:
            agent = BusinessAnalyticsAgent()
            agent_input = AgentInput(data=df_to_analyse, metadata={"filename": selected_name})

            with st.spinner("Computing business metrics and parsing time series data..."):
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        result = loop.run_until_complete(agent.execute(agent_input))
                    finally:
                        loop.close()
                except Exception:
                    result = asyncio.run(agent.execute(agent_input))

            if result.status == "success":
                st.session_state["analytics_report"] = result.metadata["analytics_report"]
                st.session_state["analytics_file_name"] = selected_name
                st.success(f"✅ Analytics report generated for **{selected_name}**!")
            else:
                st.error(f"❌ Analytics engine failed: {', '.join(result.errors)}")
                return

        except Exception as exc:
            st.error(f"❌ Unexpected analytics error: {exc}")
            return

    # --- Render Analytics if Available ---
    report = st.session_state.get("analytics_report")
    analytics_file_name = st.session_state.get("analytics_file_name")

    if report is None or analytics_file_name != selected_name:
        st.info("Click **📊 Run Business Analytics** to calculate performance metrics.")
        return

    kpis = report["kpis"]
    charts = report["charts_data"]
    top_lists = report["top_lists"]
    trend_data = report["trend_data"]
    summary_stats = report["summary"]
    metrics_detail = report["metrics"]

    # ── 1. KPI Cards — Revenue & Transactions ─────────────────────────────────
    st.divider()
    st.subheader("📈 Your Business Numbers")
    st.caption("Key figures from your sales data — updated every time you run the analysis.")

    has_cost_data = kpis.get("total_cost", 0) > 0
    revenue_val = kpis.get("total_revenue", 0)
    cost_val = kpis.get("total_cost", 0)
    profit_val_kpi = kpis.get("gross_profit", 0)
    margin_val_kpi = kpis.get("profit_margin_pct", 0)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        label="Total Revenue",
        value=f"\u20b9{revenue_val:,.2f}",
        help="The total amount of money your customers paid you.",
    )
    c2.metric(
        label="Total Transactions",
        value=f"{kpis.get('total_transactions', 0):,}",
        help="How many individual sales or invoices are in your data.",
    )
    c3.metric(
        label="Average Sale Value",
        value=f"\u20b9{kpis.get('average_transaction_value', 0):,.2f}",
        help="The average amount per sale. A rising average means customers are buying more per visit.",
    )
    c4.metric(
        label="Average Selling Price",
        value=f"\u20b9{kpis.get('average_selling_price', 0):,.2f}",
        help="The average price at which you sold each unit of product.",
    )

    # ── Profit KPIs — safely handle missing cost data ─────────────────────────
    st.write("")
    c_p1, c_p2, c_p3 = st.columns(3)

    if has_cost_data:
        c_p1.metric(
            label="Cost (What you paid for goods)",
            value=f"\u20b9{cost_val:,.2f}",
            help="Total amount you paid to buy or produce the goods you sold.",
        )
        c_p2.metric(
            label="Gross Profit",
            value=f"\u20b9{profit_val_kpi:,.2f}",
            help="Revenue minus what you paid for goods. Money earned before other expenses.",
        )
        c_p3.metric(
            label="Profit Margin",
            value=f"{margin_val_kpi:.1f}%",
            help="For every \u20b9100 in sales, this is how much you keep as profit.",
        )
    else:
        c_p1.metric(label="Cost (What you paid for goods)", value="Not Available", help="Cannot calculate because cost data is missing from the file.")
        c_p2.metric(label="Gross Profit", value="Cannot Calculate", help="Cannot calculate because cost data is missing from the file.")
        c_p3.metric(label="Profit Margin", value="Unknown", help="Cannot calculate because cost data is missing from the file.")
        st.warning(
            "⚠️ **Profit cannot be calculated.** Your sales file does not include "
            "what you paid for the goods you sold (cost price). "
            "To see profit, add a column called `cost` or `unit_cost` to your file with "
            "the purchase price of each product. Example: SKU-1001, cost=45.00"
        )

    # ── Basket Size, concentration & segment additions ───────────────────────
    st.write("")
    st.subheader("📊 Purchase Behaviour & Customer Segments")
    st.caption("Deep dive into customer purchasing patterns and dependency risks.")

    col_pat1, col_pat2 = st.columns(2)

    with col_pat1:
        # A. Average Basket Size
        total_qty = 0.0
        qty_col = "quantity" if "quantity" in df_to_analyse.columns else None
        if qty_col and pd.api.types.is_numeric_dtype(df_to_analyse[qty_col]):
            total_qty = float(df_to_analyse[qty_col].sum())
        total_tx = kpis.get("total_transactions", 0)
        avg_basket = total_qty / total_tx if total_tx > 0 and total_qty > 0 else 0.0

        st.markdown("**🛒 Average Basket Size**")
        st.write("")
        c_bs1, c_bs2 = st.columns(2)
        if avg_basket > 0:
            c_bs1.metric(label="Products Per Order", value=f"{avg_basket:.1f}", help="Average number of products bought in a single transaction.")
            c_bs2.metric(label="Industry Average", value="2.8", help="Typical average items per invoice in small retail stores.")

            if avg_basket < 2.5:
                st.markdown(
                    """
                    <div class="insight-callout ic-yellow">
                        <strong>💡 Opportunity:</strong> Customers buy few items per order. 
                        Offering product bundles, multi-buy deals, or suggesting related items at checkout could help increase your average order value.
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    """
                    <div class="insight-callout ic-green">
                        <strong>✅ Healthy Basket:</strong> Your customers are buying multiple items per order. 
                        Keep cross-selling accessories or complementary items to maintain this level.
                    </div>
                    """,
                    unsafe_allow_html=True
                )
        else:
            st.info("ℹ️ Quantity data not available or incomplete in this sales file. Average basket size cannot be computed.")

    with col_pat2:
        # B. Revenue Concentration
        top_prods = top_lists.get("top_products", [])
        st.markdown("**🎯 Sales Concentration Risk**")
        st.write("")
        if top_prods:
            top_prod_contrib = top_prods[0].get("contribution_pct", 0.0)
            top_prod_name = top_prods[0].get("product", "Top Product")
            st.metric(label="Top Product Share of Sales", value=f"{top_prod_contrib:.1f}%", help="Percentage of total sales generated by your number one product.")

            if top_prod_contrib > 50:
                st.markdown(
                    f"""
                    <div class="insight-callout ic-red">
                        <strong>⚠️ High Dependency Risk:</strong> One product (<strong>{top_prod_name}</strong>) makes up over half your sales. 
                        Depending heavily on a single item is risky. If it goes out of stock, if supplier prices rise, or if customer tastes change, your business could lose a huge chunk of sales overnight.
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            elif top_prod_contrib > 30:
                st.markdown(
                    f"""
                    <div class="insight-callout ic-yellow">
                        <strong>⚠️ Moderate Dependency Risk:</strong> Product <strong>{top_prod_name}</strong> generates <strong>{top_prod_contrib:.1f}%</strong> of your sales. 
                        Consider promoting other products to diversify your income sources.
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    """
                    <div class="insight-callout ic-green">
                        <strong>✅ Balanced Portfolio:</strong> Your sales are spread across multiple products. 
                        This means your business is safe from sudden supply chain drops in any single item.
                    </div>
                    """,
                    unsafe_allow_html=True
                )
        else:
            st.info("ℹ️ Product listing data not available.")

    # C. Customer Segments
    st.write("")
    st.markdown("**👥 Customer Segment Breakdown**")
    cust_count = kpis.get("customer_count", 0)
    rep_count = kpis.get("repeat_customers", 0)

    if cust_count > 0:
        one_time_count = cust_count - rep_count
        rep_pct = (rep_count / cust_count) * 100
        one_time_pct = (one_time_count / cust_count) * 100
        vip_count = min(3, cust_count)
        vip_pct = (vip_count / cust_count) * 100

        c_seg1, c_seg2, c_seg3 = st.columns(3)

        c_seg1.markdown(
            f"""
            <div class="seg-card">
                <div class="sg-icon">👑</div>
                <div class="sg-label">VIP Customers</div>
                <div class="sg-count">{vip_count}</div>
                <div class="sg-pct">{vip_pct:.1f}% of total</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        c_seg2.markdown(
            f"""
            <div class="seg-card">
                <div class="sg-icon">🔄</div>
                <div class="sg-label">Repeat Customers</div>
                <div class="sg-count">{rep_count}</div>
                <div class="sg-pct">{rep_pct:.1f}% of total</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        c_seg3.markdown(
            f"""
            <div class="seg-card">
                <div class="sg-icon">👤</div>
                <div class="sg-label">One-Time Customers</div>
                <div class="sg-count">{one_time_count}</div>
                <div class="sg-pct">{one_time_pct:.1f}% of total</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        st.info("ℹ️ Customer details not found. Your sales file does not contain customer identifier columns (e.g. name or ID).")

    # 2. Charts (Monthly Trend, Category Share)
    st.write("")
    st.write("")
    col_chart_1, col_chart_2 = st.columns([2, 1])

    with col_chart_1:
        monthly_sales = charts.get("monthly_sales", {})
        num_months = len(monthly_sales)
        if num_months >= 2:
            st.subheader("📅 Monthly Revenue Trend")
            st.caption("How your total revenue changed month by month.")
            chart_df = pd.DataFrame(
                list(monthly_sales.items()),
                columns=["Month", "Revenue"]
            ).sort_values("Month")
            st.line_chart(chart_df.set_index("Month"), use_container_width=True)
        elif num_months == 1:
            month_name = list(monthly_sales.keys())[0]
            month_rev = list(monthly_sales.values())[0]
            st.subheader("📅 Revenue This Month")
            st.metric(
                label=f"Revenue — {month_name}",
                value=f"\u20b9{month_rev:,.2f}",
                help="Only one month of data is available. Upload more months to see trends.",
            )
            st.caption(
                "\u24d8 Monthly trend chart not shown — only one month of data is available. "
                "Add more months to see how revenue is changing over time."
            )
        else:
            st.info("No date-based data available for a trend chart.")

    with col_chart_2:
        st.subheader("🏷️ Top Products by Revenue")
        st.caption("Which products earn the most for you.")
        top_products = top_lists.get("top_products", [])
        if top_products:
            top_prod_df = pd.DataFrame(top_products)
            st.bar_chart(top_prod_df.set_index("product")["revenue"], use_container_width=True)
        else:
            st.info("No product details for chart.")

    # ── 3. Monthly Performance Table ──────────────────────────────────────────
    st.subheader("📋 Month-by-Month Summary")
    st.caption("Revenue and growth rate for each month in your data.")
    monthly_sales = charts.get("monthly_sales", {})
    growth = trend_data.get("monthly_growth", {})
    if monthly_sales:
        summary_rows = []
        for m in sorted(monthly_sales.keys()):
            g = growth.get(m, 0.0)
            summary_rows.append({
                "Month": m,
                "Revenue": f"\u20b9{monthly_sales[m]:,.2f}",
                "Change vs Previous Month": f"{g:+.1f}%" if g != 0 else "First month",
            })
        st.dataframe(summary_rows, use_container_width=True, hide_index=True)

    # 4. Top Lists Tabs
    st.write("")
    tab_products, tab_customers = st.tabs(["🛍️ Product Sales Analysis", "👥 Customer Analytics"])

    with tab_products:
        # ── Top Selling Products with rank badges ──────────────────────────────
        st.subheader("🏆 Your Best-Selling Products")
        st.caption("Ranked by how much revenue they bring in. Top 3 highlighted.")
        top_prods = top_lists.get("top_products", [])
        if not top_prods:
            st.info("No product metrics computed.")
        else:
            top_p_data = []
            for i, p in enumerate(top_prods):
                rank_tag = ("🥇 #1" if i == 0 else ("🥈 #2" if i == 1 else ("🥉 #3" if i == 2 else f"#{i+1}")))
                top_p_data.append({
                    "Rank": rank_tag,
                    "Product": p["product"],
                    "Revenue Earned": f"\u20b9{p['revenue']:,.2f}",
                    "Units Sold": f"{p['quantity']:,}",
                    "Share of Total Revenue": f"{p['contribution_pct']:.1f}%",
                })
            st.dataframe(top_p_data, use_container_width=True, hide_index=True)
            if top_prods:
                st.caption(
                    f"💡 **Tip:** {top_prods[0]['product']} is your top product. "
                    "Make sure it is always in stock and consider pairing it with lower-selling items."
                )

        st.write("")
        st.subheader("📉 Your Least-Selling Products")
        st.caption("These sell the least. Consider discounting, bundling, or removing them.")
        worst_prods = top_lists.get("worst_products", [])
        if worst_prods:
            worst_p_data = [
                {
                    "Product": p["product"],
                    "Revenue Earned": f"\u20b9{p['revenue']:,.2f}",
                    "Units Sold": f"{p['quantity']:,}",
                    "Share of Total Revenue": f"{p['contribution_pct']:.1f}%",
                    "Status": "\u26a0\ufe0f Low seller",
                }
                for p in worst_prods
            ]
            st.dataframe(worst_p_data, use_container_width=True, hide_index=True)
        else:
            st.info("Not enough product data to show least performers.")

    with tab_customers:
        st.subheader("👥 Your Customer Overview")
        customer_count_kpi = kpis.get('customer_count', 0)
        repeat_customers_kpi = kpis.get('repeat_customers', 0)
        repeat_rate_kpi = (repeat_customers_kpi / customer_count_kpi * 100) if customer_count_kpi > 0 else 0

        col_c1, col_c2, col_c3 = st.columns(3)
        col_c1.metric(
            label="Unique Customers",
            value=f"{customer_count_kpi:,}",
            help="Total number of different customers who bought from you.",
        )
        col_c2.metric(
            label="Repeat Customers",
            value=f"{repeat_customers_kpi:,}",
            help="Customers who bought from you more than once. High repeat count means your customers are happy.",
        )
        col_c3.metric(
            label="Repeat Customer Rate",
            value=f"{repeat_rate_kpi:.1f}%",
            help="Percentage of customers who came back to buy again. Above 30% is healthy for retail.",
        )

        if repeat_rate_kpi < 20 and customer_count_kpi > 0:
            st.warning(
                f"\u26a0\ufe0f Only **{repeat_rate_kpi:.0f}%** of your customers have bought more than once. "
                "Reach out to past customers with a special offer or discount."
            )
        elif repeat_rate_kpi >= 40:
            st.success(
                f"\u2705 **{repeat_rate_kpi:.0f}%** of your customers are repeat buyers — "
                "this shows your customers trust and like your business."
            )

        st.write("")
        st.subheader("\u2b50 Your Most Valuable Customers")
        st.caption("Ranked by total amount spent. These customers deserve extra attention.")
        top_custs = top_lists.get("top_customers", [])
        if not top_custs:
            st.info("No customer data found. Your file may not have a customer name column.")
        else:
            top_c_data = []
            for i, c in enumerate(top_custs):
                tag = "\u2b50 VIP" if i == 0 else ("🥈 #2" if i == 1 else ("🥉 #3" if i == 2 else f"#{i+1}"))
                top_c_data.append({
                    "Customer": c["customer"],
                    "Tag": tag,
                    "Total Spent": f"\u20b9{c['revenue']:,.2f}",
                    "Share of Revenue": f"{c['percentage']:.1f}%",
                })
            st.dataframe(top_c_data, use_container_width=True, hide_index=True)
            st.caption(
                f"💡 **Tip:** Your VIP customer contributes the most to your revenue. "
                "Make sure they receive good service and hear from you regularly."
            )

    # 5. Inventory Metrics (conditional display)
    inventory = metrics_detail.get("inventory", {})
    if inventory and inventory.get("inventory_value", 0.0) > 0.0:
        st.write("")
        st.subheader("📦 Inventory Valuation & Health")
        col_inv1, col_inv2, col_inv3 = st.columns(3)
        col_inv1.metric("Total Value of Stock You Hold", f"\u20b9{inventory['inventory_value']:,.2f}")
        col_inv2.metric("Low Stock Items Count", str(inventory["low_stock_count"]))
        col_inv3.metric("Overstocked Items Count", str(inventory["overstocked_count"]))

        col_inv_a, col_inv_b = st.columns(2)
        with col_inv_a:
            with st.expander("⚠️ Low Stock Products (< 10 units)", expanded=False):
                low_stock = inventory.get("low_stock_list", [])
                if not low_stock:
                    st.success("All inventory stock counts are healthy! ✨")
                else:
                    st.dataframe(low_stock, use_container_width=True, hide_index=True)

        with col_inv_b:
            with st.expander("📦 Overstocked Products (> 100 units)", expanded=False):
                over_stock = inventory.get("overstocked_list", [])
                if not over_stock:
                    st.info("No overstocked products found.")
                else:
                    st.dataframe(over_stock, use_container_width=True, hide_index=True)

    # 6. Detailed Time Analysis
    with st.expander("🕒 Detailed Time Analysis (Daily & Weekly)", expanded=False):
        col_t1, col_t2 = st.columns(2)
        with col_t1:
            st.markdown("**Weekly Sales:**")
            weekly_sales = charts.get("weekly_sales", {})
            if weekly_sales:
                weekly_rows = [{"Week": k, "Revenue": f"\u20b9{v:,.2f}"} for k, v in sorted(weekly_sales.items())]
                st.dataframe(weekly_rows, use_container_width=True, hide_index=True)
            else:
                st.info("No weekly sales details.")
        with col_t2:
            st.markdown("**Daily Sales:**")
            daily_sales = charts.get("daily_sales", {})
            if daily_sales:
                daily_rows = [{"Date": k, "Revenue": f"\u20b9{v:,.2f}"} for k, v in sorted(daily_sales.items())]
                st.dataframe(daily_rows, use_container_width=True, hide_index=True)
            else:
                st.info("No daily sales details.")


def _page_executive_intelligence() -> None:
    """Render the Executive Intelligence page.

    Sends the BusinessAnalyticsReport to Gemini via ExecutiveIntelligenceAgent
    and displays structured Chief Business Officer insights in cards.
    """
    import asyncio
    import streamlit as st

    st.header("🧠 Executive Intelligence")
    st.write("AI-powered Chief Business Officer recommendations and strategic overview.")

    # Check for analytics report in session state
    report = st.session_state.get("analytics_report")
    analytics_file_name = st.session_state.get("analytics_file_name")

    if not report:
        st.info("No analytics report found. Run **📊 Business Analytics** on your dataset first.")
        return

    st.success(f"📊 Analytics report for **{analytics_file_name}** is loaded and ready for interpretation.")

    # Trigger Generation
    if st.button("🧠 Generate Executive Insights", type="primary"):
        agent = ExecutiveIntelligenceAgent()
        agent_input = AgentInput(data=report, metadata={"filename": analytics_file_name})

        with st.spinner("Consulting Chief Business Officer agent (Gemini)..."):
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    result = loop.run_until_complete(agent.execute(agent_input))
                finally:
                    loop.close()
            except Exception:
                result = asyncio.run(agent.execute(agent_input))

        if result.status == "success":
            st.session_state["executive_report"] = result.metadata["executive_report"]
            st.session_state["executive_file_name"] = analytics_file_name
            st.success("✅ Executive report generated successfully!")
        else:
            st.error(f"❌ Executive agent failed: {', '.join(result.errors)}")
            return

    # Render Executive Report if available
    exec_report = st.session_state.get("executive_report")
    exec_file_name = st.session_state.get("executive_file_name")

    if exec_report is None or exec_file_name != analytics_file_name:
        st.info("Click **🧠 Generate Business Insights** to get your AI-powered report.")
        return

    score = int(exec_report.get("business_health_score", 70))
    summary = exec_report.get("executive_summary", "")
    revenue_analysis = exec_report.get("revenue_analysis", "")
    profit_analysis = exec_report.get("profit_analysis", "")
    inventory_analysis = exec_report.get("inventory_analysis", "")
    customer_analysis = exec_report.get("customer_analysis", "")
    opportunities = exec_report.get("top_opportunities", [])
    risks = exec_report.get("top_risks", [])
    impact = exec_report.get("estimated_business_impact", "")
    weekly = exec_report.get("weekly_focus", "")
    monthly = exec_report.get("monthly_focus", "")
    confidence = int(exec_report.get("confidence_score", 85))
    score_breakdown = exec_report.get("score_breakdown", [])
    data_alerts = exec_report.get("data_alerts", [])

    st.divider()

    # ── 1. Business Snapshot ──────────────────────────────────────────────────
    kpis = report.get("kpis", {})
    _render_business_snapshot(kpis, exec_report)

    st.divider()

    # ── 2. Business Health Score with Breakdown ───────────────────────────────
    col_hs1, col_hs2 = st.columns([1, 1])
    with col_hs1:
        _render_health_score_breakdown(score, score_breakdown)

    with col_hs2:
        html_checklist = f"""<div class="health-breakdown" style="height: 100%;">
<div style="font-size:0.85rem; color:#888; margin-bottom:0.75rem; font-weight:600; border-bottom: 1px solid #2a2a3d; padding-bottom: 0.4rem;">
📋 Data Availability Checklist:
</div>
<div class="avail-row">
<span class="ar-dim">Revenue Data</span>
{"<span class='ar-ok'>✔ Present</span>" if kpis.get("total_revenue", 0) > 0 else "<span class='ar-miss'>❌ Missing</span>"}
</div>
<div class="avail-row">
<span class="ar-dim">Cost & Profit Data</span>
{"<span class='ar-ok'>✔ Present</span>" if kpis.get("total_cost", 0) > 0 else "<span class='ar-miss'>⚠️ Cost Data Missing</span>"}
</div>
<div class="avail-row">
<span class="ar-dim">Inventory Stock Data</span>
{"<span class='ar-ok'>✔ Present</span>" if report.get("metrics", {}).get("inventory", {}).get("inventory_value", 0) > 0 else "<span class='ar-miss'>⚠️ Stock Data Missing</span>"}
</div>
<div class="avail-row">
<span class="ar-dim">Customer Identifiers</span>
{"<span class='ar-ok'>✔ Present</span>" if kpis.get("customer_count", 0) > 0 else "<span class='ar-miss'>⚠️ Customer Designations Missing</span>"}
</div>
</div>"""
        st.markdown(html_checklist, unsafe_allow_html=True)

    # Report reliability alongside score
    st.info(
        f"🧠 **Report Reliability:** {confidence}%  —  "
        "This shows how confident the AI is in these recommendations, based on how complete your data is."
    )

    st.divider()

    # ── 3. Executive Summary (plain English) ──────────────────────────────────
    st.subheader("📋 Business Summary")
    st.caption("A plain-English overview of how your business is doing right now.")
    if summary:
        st.markdown(
            f"""
            <div class="section-block">
                <div class="sb-content" style="font-size:0.95rem; line-height:1.6;">{summary}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── 4. Important Findings / Anomalies ─────────────────────────────────────
    _render_anomaly_findings(report, data_alerts)

    # ── 5. This Week / This Month ─────────────────────────────────────────────
    col_t1, col_t2 = st.columns(2)
    with col_t1:
        st.subheader("🎯 Focus This Week")
        if weekly and weekly != "N/A":
            st.warning(weekly)
    with col_t2:
        st.subheader("🗓️ Focus This Month")
        if monthly and monthly != "N/A":
            st.info(monthly)

    st.write("")

    # ── 6. Detailed Analysis in structured blocks ─────────────────────────────
    st.subheader("🔍 Detailed Business Analysis")
    st.caption(
        "Each section below is broken into: what we found, why it matters, and what to do about it."
    )
    col_a1, col_a2 = st.columns(2)
    with col_a1:
        with st.expander("📈 Revenue — How your sales are doing", expanded=True):
            _render_structured_analysis("Revenue", revenue_analysis, "📈")
        with st.expander("📦 Inventory — Stock levels and risk", expanded=True):
            _render_structured_analysis("Inventory & Stock", inventory_analysis, "📦")
    with col_a2:
        with st.expander("💰 Profit & Costs", expanded=True):
            _render_structured_analysis("Profit & Costs", profit_analysis, "💰")
        with st.expander("👥 Customers — Who is buying from you", expanded=True):
            _render_structured_analysis("Customers", customer_analysis, "👥")

    # ── 7. Growth Opportunities and Risks ────────────────────────────────────
    st.write("")
    col_g1, col_g2 = st.columns(2)

    with col_g1:
        st.subheader("🌟 Growth Opportunities")
        st.caption("Specific actions that could increase your revenue or reduce costs.")
        for i, opp in enumerate(opportunities[:5]):
            st.markdown(
                f"""
                <div class="section-block">
                    <div class="sb-key">Opportunity #{i+1}</div>
                    <div class="sb-content">{opp}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with col_g2:
        st.subheader("⚠️ Business Risks")
        st.caption("Things that could hurt your business if not addressed.")
        for i, risk in enumerate(risks[:5]):
            st.markdown(
                f"""
                <div class="finding-card">
                    <div class="fc-title">Risk #{i+1}</div>
                    <div class="fc-body">{risk}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # ── 8. Tomorrow's Action Plan ─────────────────────────────────────────────
    st.write("")
    _render_action_plan(exec_report)

    # ── 9. Expected Business Impact ───────────────────────────────────────────
    if impact and impact != "N/A":
        st.subheader("🎯 What Could Change If You Act?")
        st.success(impact)

    # ── Business Improvement Roadmap timeline ────────────────────────────────
    st.write("")
    st.subheader("📋 Business Improvement Roadmap")
    st.caption("Timelines for immediate, short-term, and strategic business improvements.")

    col_rm1, col_rm2, col_rm3 = st.columns(3)

    today_items = exec_report.get("tomorrow_actions", [])
    if not today_items:
        today_items = exec_report.get("priority_actions", [])[:2]
    today_html = "".join(f'<div class="rm-item"><span class="rm-num">☐</span><div>{item}</div></div>' for item in today_items[:4])

    col_rm1.markdown(
        f"""
        <div class="roadmap-col rm-today">
            <div class="rm-title">⚡ Today</div>
            {today_html or "<div class='rm-item'>No immediate actions scheduled.</div>"}
        </div>
        """,
        unsafe_allow_html=True
    )

    week_items = exec_report.get("priority_actions", [])
    week_html = "".join(f'<div class="rm-item"><span class="rm-num">☐</span><div>{item}</div></div>' for item in week_items[:4])

    col_rm2.markdown(
        f"""
        <div class="roadmap-col rm-week">
            <div class="rm-title">🗓️ This Week</div>
            {week_html or "<div class='rm-item'>No short-term actions scheduled.</div>"}
        </div>
        """,
        unsafe_allow_html=True
    )

    month_items = exec_report.get("top_opportunities", [])
    month_html = "".join(f'<div class="rm-item"><span class="rm-num">☐</span><div>{item}</div></div>' for item in month_items[:4])

    col_rm3.markdown(
        f"""
        <div class="roadmap-col rm-month">
            <div class="rm-title">🌟 This Month</div>
            {month_html or "<div class='rm-item'>No strategic actions scheduled.</div>"}
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        """
        <div class="report-disclaimer">
            ℹ️ <strong>Report Disclaimer:</strong> These recommendations are based only on the uploaded data. 
            Missing, inaccurate, or incomplete information may affect the accuracy and completeness of the conclusions.
        </div>
        """,
        unsafe_allow_html=True
    )



def _page_ai_review() -> None:
    """Render the AI Review Critic Agent page."""
    import asyncio
    import streamlit as st

    st.header("🔍 AI Review")
    st.write("Senior Business Consultant agent auditing the Executive CBO Report against deterministic analytics.")

    analytics_report = st.session_state.get("analytics_report")
    exec_report = st.session_state.get("executive_report")
    file_name = st.session_state.get("executive_file_name")

    if not analytics_report or not exec_report:
        st.info("Please generate the **🧠 Executive Intelligence** report first.")
        return

    st.success(f"📋 Executive Report for **{file_name}** loaded. Ready for Critic Audit.")

    # Trigger Generation manually
    if st.button("🔍 Run Consultant Audit", type="primary"):
        agent = CriticAgent()
        agent_input = AgentInput(
            data={
                "analytics_report": analytics_report,
                "executive_report": exec_report,
            },
            metadata={"filename": file_name},
        )

        with st.spinner("Auditing CBO report with Critic Consultant agent (Gemini)..."):
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                try:
                    result = loop.run_until_complete(agent.execute(agent_input))
                finally:
                    loop.close()
            except Exception:
                result = asyncio.run(agent.execute(agent_input))

        if result.status == "success":
            st.session_state["critic_report"] = result.metadata["critic_report"]
            st.session_state["critic_file_name"] = file_name
            st.success("✅ Critic audit completed successfully!")
        else:
            st.error(f"❌ Critic agent failed: {', '.join(result.errors)}")
            return

    # Render Critic Report if available
    critic_report = st.session_state.get("critic_report")
    critic_file_name = st.session_state.get("critic_file_name")

    if critic_report is None or critic_file_name != file_name:
        st.info("Click **🔍 Run Consultant Audit** to run audit review.")
        return

    status = critic_report.get("approval_status", "approved").strip().lower()
    confidence = int(critic_report.get("confidence_score", 90))
    reliability_pct = int(critic_report.get("report_reliability_pct", confidence))
    data_consistency = critic_report.get("data_consistency", "—")
    missing_insights = int(critic_report.get("missing_insights_count", 0))
    possible_errors = int(critic_report.get("possible_errors_count", 0))
    business_risk = critic_report.get("business_risk_level", "—")
    contradictions = critic_report.get("detected_contradictions", [])
    weak_recs = critic_report.get("weak_recommendations", [])
    missing_opps = critic_report.get("missing_opportunities", [])
    missing_risks = critic_report.get("missing_risks", [])
    improvements = critic_report.get("suggested_improvements", [])
    verdict = critic_report.get("final_verdict", "")

    st.divider()

    # ── 1. Verdict ────────────────────────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        if status == "approved":
            st.success("### ✅ This Report Is: **APPROVED**")
            st.caption("The AI advisor's recommendations match the data and are safe to act on.")
        else:
            st.error("### ❌ This Report Needs: **REVISION**")
            st.caption("Some recommendations do not match the data. See details below.")
    with col2:
        st.info(f"### 🎯 Reviewer Confidence: **{confidence}%**")

        # Confidence checklist breakdown
        kpis_ref = analytics_report.get("kpis", {})
        has_cost_ref = kpis_ref.get("total_cost", 0) > 0
        has_inventory_ref = analytics_report.get("metrics", {}).get("inventory", {}).get("inventory_value", 0) > 0

        html_confidence = f"""<div class="reliability-panel" style="margin-top:0.5rem; padding: 0.8rem 1.2rem;">
<div style="font-size:0.85rem; color:#888; margin-bottom:0.5rem; font-weight:600;">
Why this confidence level?
</div>
<div class="conf-row">
<span class="cr-icon cr-ok">✔</span>
<span>Analytics calculations are deterministic and exact</span>
</div>
<div class="conf-row">
<span class="cr-icon {"cr-ok" if possible_errors == 0 else "cr-warn"}">{"✔" if possible_errors == 0 else "⚠"}</span>
<span>{"No contradictions or errors detected in CBO claims" if possible_errors == 0 else f"Found {possible_errors} potential data contradictions"}</span>
</div>
<div class="conf-row">
<span class="cr-icon {"cr-ok" if missing_insights == 0 else "cr-warn"}">{"✔" if missing_insights == 0 else "⚠"}</span>
<span>{"All recommendations are backed by transactional facts" if missing_insights == 0 else f"Audit identified {missing_insights} missing opportunities/risks"}</span>
</div>
<div class="conf-row">
<span class="cr-icon {"cr-ok" if has_cost_ref else "cr-warn"}">{"✔" if has_cost_ref else "⚠"}</span>
<span>{"Profitability metrics are fully validated" if has_cost_ref else "Profit cannot be reviewed (cost data is missing)"}</span>
</div>
<div class="conf-row">
<span class="cr-icon {"cr-ok" if has_inventory_ref else "cr-warn"}">{"✔" if has_inventory_ref else "⚠"}</span>
<span>{"Inventory stock metrics are fully validated" if has_inventory_ref else "Inventory cannot be reviewed (stock data is missing)"}</span>
</div>
</div>"""
        st.markdown(html_confidence, unsafe_allow_html=True)

    # ── 2. Report Reliability Panel ───────────────────────────────────────────
    st.write("")
    st.subheader("📊 Report Reliability")
    st.caption(
        "This panel shows how trustworthy the AI advisor's report is, "
        "based on how complete your data was and how consistent the recommendations are."
    )

    # Color logic for risk level
    risk_color_map = {
        "Low": "#2ecc71", "Medium": "#f1c40f",
        "High": "#e74c3c", "Critical": "#e74c3c",
    }
    risk_color = risk_color_map.get(business_risk, "#aaa")
    consistency_color = {
        "Excellent": "#2ecc71", "Good": "#2ecc71",
        "Fair": "#f1c40f", "Poor": "#e74c3c",
    }.get(data_consistency, "#aaa")

    reliability_color = "#2ecc71" if reliability_pct >= 85 else ("#f1c40f" if reliability_pct >= 60 else "#e74c3c")

    st.markdown(
        f"""
        <div class="reliability-panel">
            <div class="rp-title">🔎 Report Reliability Dashboard</div>
            <div class="rp-row">
                <span>Report Reliability</span>
                <span class="rp-val" style="color:{reliability_color};">{reliability_pct}%</span>
            </div>
            <div class="rp-row">
                <span>Data Consistency</span>
                <span class="rp-val" style="color:{consistency_color};">{data_consistency}</span>
            </div>
            <div class="rp-row">
                <span>Missing Insights Found</span>
                <span class="rp-val">{missing_insights}</span>
            </div>
            <div class="rp-row">
                <span>Possible Errors Detected</span>
                <span class="rp-val" style="color:{'#e74c3c' if possible_errors > 0 else '#2ecc71'};">{possible_errors}</span>
            </div>
            <div class="rp-row">
                <span>Business Risk Level</span>
                <span class="rp-val" style="color:{risk_color};">{business_risk}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── 3. Consultant's Verdict ───────────────────────────────────────────────
    if verdict:
        st.subheader("📝 Consultant's Assessment")
        st.caption("A plain-English review of the full report.")
        st.markdown(
            f"""
            <div class="section-block">
                <div class="sb-content" style="font-size:0.92rem; line-height:1.6;">{verdict}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── 4. Detailed Issues ────────────────────────────────────────────────────
    st.write("")
    st.subheader("🔍 Detailed Review Findings")
    st.caption("What the reviewer checked and what was found.")
    col_i1, col_i2 = st.columns(2)

    with col_i1:
        with st.expander("❌ Claims That Don't Match the Data", expanded=True):
            if contradictions:
                for c in contradictions:
                    st.markdown(f"- {c}")
            else:
                st.success("✅ Every claim in the report matches the data exactly.")

        with st.expander("⚠️ Vague or Weak Recommendations", expanded=True):
            if weak_recs:
                for w in weak_recs:
                    st.markdown(f"- {w}")
            else:
                st.success("✅ All recommendations are specific and actionable.")

    with col_i2:
        with st.expander("💡 Opportunities the Report Missed", expanded=True):
            if missing_opps:
                for o in missing_opps:
                    st.markdown(f"- {o}")
            else:
                st.success("✅ No major opportunities were overlooked.")

        with st.expander("🚩 Risks the Report Ignored", expanded=True):
            if missing_risks:
                for r in missing_risks:
                    st.markdown(f"- {r}")
            else:
                st.success("✅ All major business risks were identified.")

    # ── 5. Suggested Improvements ─────────────────────────────────────────────
    st.write("")
    st.subheader("✍️ How to Improve This Report")
    if improvements:
        for imp in improvements:
            st.markdown(
                f"""
                <div class="action-item">
                    <span class="ai-num">→</span>{imp}
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.info("ℹ️ The reviewer found no suggested improvements — the report looks solid.")

    st.markdown(
        """
        <div class="report-disclaimer">
            ℹ️ <strong>Report Disclaimer:</strong> These recommendations are based only on the uploaded data. 
            Missing, inaccurate, or incomplete information may affect the accuracy and completeness of the conclusions.
        </div>
        """,
        unsafe_allow_html=True
    )


def _page_visualisations() -> None:
    """Render the visualisation gallery page built from session_state analytics data."""
    import pandas as pd

    st.header("📈 Visualisations")
    st.write("Interactive charts generated from your Business Analytics report.")

    report = st.session_state.get("analytics_report")
    analytics_file_name = st.session_state.get("analytics_file_name")

    if not report:
        st.info(
            "No analytics report found. Run **📊 Business Analytics** (or **🔄 Workflow Execution**) "
            "on your dataset first, then return here."
        )
        return

    st.success(f"📊 Visualising data from: **{analytics_file_name}**")
    st.divider()

    charts = report.get("charts_data", {})
    top_lists = report.get("top_lists", {})
    trend_data = report.get("trend_data", {})
    kpis = report.get("kpis", {})

    # ── 1. Monthly Revenue Trend ─────────────────────────────────────────────
    st.subheader("📅 Monthly Revenue Trend")
    monthly_sales = charts.get("monthly_sales", {})
    num_months = len(monthly_sales)

    if num_months >= 2:
        monthly_df = pd.DataFrame(
            list(monthly_sales.items()), columns=["Month", "Revenue"]
        ).sort_values("Month").reset_index(drop=True)
        st.line_chart(monthly_df.set_index("Month"), use_container_width=True, height=320)

        # Growth rates table below the chart
        growth = trend_data.get("monthly_growth", {})
        if growth:
            growth_rows = [
                {"Month": m, "Revenue": f"\u20b9{monthly_sales[m]:,.2f}",
                 "Change vs Previous Month": f"{growth.get(m, 0.0):+.1f}%" if growth.get(m, 0.0) != 0 else "First month"}
                for m in sorted(monthly_sales.keys())
            ]
            with st.expander("📋 Monthly Revenue Table", expanded=False):
                st.dataframe(growth_rows, use_container_width=True, hide_index=True)
    elif num_months == 1:
        st.info("ℹ️ Only one month of data is available. Upload additional months to view trend charts over time.")
        m_name = list(monthly_sales.keys())[0]
        m_rev = list(monthly_sales.values())[0]
        st.metric(label=f"Revenue for {m_name}", value=f"\u20b9{m_rev:,.2f}")
    else:
        st.info("No monthly time series data available.")

    st.write("")

    # ── 2. Product Performance ───────────────────────────────────────────────
    col_p1, col_p2 = st.columns(2)

    with col_p1:
        st.subheader("🏆 Top Products by Revenue")
        top_products = top_lists.get("top_products", [])
        if top_products:
            top_p_df = pd.DataFrame(top_products)
            st.bar_chart(
                top_p_df.set_index("product")["revenue"],
                use_container_width=True,
                height=300,
            )
            with st.expander("📋 Top Products Table", expanded=False):
                display = [
                    {
                        "Rank": i + 1,
                        "Product": p["product"],
                        "Revenue": f"\u20b9{p['revenue']:,.2f}",
                        "Quantity": f"{p['quantity']:,}",
                        "Share %": f"{p['contribution_pct']:.1f}%",
                    }
                    for i, p in enumerate(top_products)
                ]
                st.dataframe(display, use_container_width=True, hide_index=True)
        else:
            st.info("No product data available.")

    with col_p2:
        st.subheader("📉 Worst Products by Revenue")
        worst_products = top_lists.get("worst_products", [])
        if worst_products:
            worst_p_df = pd.DataFrame(worst_products)
            st.bar_chart(
                worst_p_df.set_index("product")["revenue"],
                use_container_width=True,
                height=300,
            )
            with st.expander("📋 Worst Products Table", expanded=False):
                display_w = [
                    {
                        "Rank": i + 1,
                        "Product": p["product"],
                        "Revenue": f"\u20b9{p['revenue']:,.2f}",
                        "Quantity": f"{p['quantity']:,}",
                    }
                    for i, p in enumerate(worst_products)
                ]
                st.dataframe(display_w, use_container_width=True, hide_index=True)
        else:
            st.info("No worst-products data available.")

    st.write("")

    # ── 3. Customer Revenue Distribution with Switcher ───────────────────────
    st.subheader("👥 Customer Revenue Distribution")
    top_customers = top_lists.get("top_customers", [])
    if top_customers:
        cust_df = pd.DataFrame(top_customers)
        cust_display = [
            {
                "Rank": i + 1,
                "Customer": c["customer"],
                "Revenue": f"\u20b9{c['revenue']:,.2f}",
                "Share %": f"{c['percentage']:.1f}%",
            }
            for i, c in enumerate(top_customers)
        ]

        chart_type = st.radio("Display format:", ["📊 Bar Chart", "🥧 Pie Share", "📋 Table"], horizontal=True, key="cust_chart_type")

        if chart_type == "📊 Bar Chart":
            st.bar_chart(
                cust_df.set_index("customer")["revenue"],
                use_container_width=True,
                height=280,
            )
        elif chart_type == "🥧 Pie Share":
            try:
                import plotly.express as px
                fig = px.pie(cust_df, names="customer", values="revenue", hole=0.3,
                             color_discrete_sequence=px.colors.sequential.RdBu)
                fig.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    font_color='#ccc',
                    margin=dict(t=10, b=10, l=10, r=10),
                    height=280
                )
                st.plotly_chart(fig, use_container_width=True)
            except Exception:
                st.warning("⚠️ Could not generate interactive Pie Chart. Falling back to table view.")
                st.dataframe(cust_display, use_container_width=True, hide_index=True)
        else:
            st.dataframe(cust_display, use_container_width=True, hide_index=True)
    else:
        st.info("No customer data available.")

    st.write("")

    # ── 4. Weekly Sales Trend & Comparison Cards ──────────────────────────────
    weekly_sales = charts.get("weekly_sales", {})
    daily_sales = charts.get("daily_sales", {})

    if weekly_sales or daily_sales:
        col_w, col_d = st.columns(2)
        with col_w:
            st.subheader("📆 Weekly Revenue")
            num_weeks = len(weekly_sales)
            if num_weeks > 3:
                wk_df = pd.DataFrame(
                    list(weekly_sales.items()), columns=["Week", "Revenue"]
                ).sort_values("Week").reset_index(drop=True)
                st.area_chart(wk_df.set_index("Week"), use_container_width=True, height=260)
            elif num_weeks > 0:
                # Show comparison cards for few weeks
                st.caption("Side-by-side comparison for available weeks:")
                w_cols = st.columns(num_weeks)
                sorted_weeks = sorted(weekly_sales.keys())
                for i, wk in enumerate(sorted_weeks):
                    val = weekly_sales[wk]
                    if i > 0:
                        prev_val = weekly_sales[sorted_weeks[i-1]]
                        pct_change = ((val - prev_val) / prev_val * 100) if prev_val > 0 else 0
                        delta_str = f"{pct_change:+.1f}% MoM"
                    else:
                        delta_str = None
                    w_cols[i].metric(label=f"Week {wk}", value=f"\u20b9{val:,.2f}", delta=delta_str)
            else:
                st.info("No weekly data.")
        with col_d:
            st.subheader("📈 Daily Revenue")
            if daily_sales:
                day_df = pd.DataFrame(
                    list(daily_sales.items()), columns=["Date", "Revenue"]
                ).sort_values("Date").reset_index(drop=True)
                st.line_chart(day_df.set_index("Date"), use_container_width=True, height=260)
            else:
                st.info("No daily data.")

    # ── Highlight anomalies in daily revenue ──────────────────────────────────
    if daily_sales:
        vals = list(daily_sales.values())
        import numpy as np
        avg_val = np.mean(vals) if vals else 0
        anomalies = []
        for date_key, rev in sorted(daily_sales.items()):
            if avg_val > 0 and rev < avg_val * 0.35:
                drop_pct = (avg_val - rev) / avg_val * 100
                anomalies.append((date_key, rev, drop_pct))

        if anomalies:
            st.write("")
            st.subheader("🚨 Detected Revenue Anomalies")
            st.caption("Significant sales drops that are statistical outliers compared to your average daily revenue.")
            for date_key, rev, drop_pct in anomalies[:3]:
                st.markdown(
                    f"""
                    <div class="finding-card">
                        <div class="fc-title">📉 Sales dropped {drop_pct:.0f}% on {date_key}</div>
                        <div class="fc-body">Revenue was <strong>\u20b9{rev:,.2f}</strong> (Average daily revenue: \u20b9{avg_val:,.2f}).</div>
                        <div class="fc-reasons">
                            <strong>Possible reasons:</strong>
                            <ul style="margin: 0.2rem 0 0 1rem; padding: 0;">
                                <li>Store was closed</li>
                                <li>Public holiday / local festival</li>
                                <li>Bad weather / operational disruption</li>
                                <li>Data entry omission / missing receipts</li>
                            </ul>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    st.write("")

    # ── 5. KPI Summary Strip ─────────────────────────────────────────────────
    st.subheader("📊 Key Performance Indicators")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Revenue", f"\u20b9{kpis.get('total_revenue', 0):,.2f}", help="The total amount paid by customers.")
    k2.metric("Gross Profit", f"\u20b9{kpis.get('gross_profit', 0):,.2f}" if kpis.get('total_cost', 0) > 0 else "Unknown", help="Revenue minus what you paid for goods.")
    k3.metric("Profit Margin", f"{kpis.get('profit_margin_pct', 0):.1f}%" if kpis.get('total_cost', 0) > 0 else "Unknown", help="For every \u20b9100 in sales, how much profit you keep.")
    k4.metric("Transactions", f"{kpis.get('total_transactions', 0):,}", help="The total number of individual sales transactions.")


def generate_docx_summary(filename: str, exec_report: dict) -> bytes:
    """Generate Word Document (.docx) format for the Executive Summary."""
    import docx
    from io import BytesIO
    from datetime import datetime
    doc = docx.Document()
    doc.add_heading("Executive Summary & Strategic Advisor Plan", level=1)
    doc.add_paragraph(f"Source Sales File: {filename}")
    doc.add_paragraph(f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}")
    doc.add_paragraph("-" * 50)

    doc.add_heading("CBO Strategic Verdict", level=2)
    doc.add_paragraph(exec_report.get("executive_summary", "No summary available."))

    doc.add_heading("Roadmap: Tomorrow's Immediate Actions", level=2)
    t_actions = exec_report.get("tomorrow_actions", [])
    if not t_actions:
        t_actions = exec_report.get("priority_actions", [])[:2]
    for i, act in enumerate(t_actions, 1):
        doc.add_paragraph(f"☐  {i}. {act}")

    doc.add_heading("Roadmap: Priority Actions This Week", level=2)
    p_actions = exec_report.get("priority_actions", [])
    for i, act in enumerate(p_actions, 1):
        doc.add_paragraph(f"☐  {i}. {act}")

    doc.add_heading("Strategic Growth Opportunities", level=2)
    opps = exec_report.get("top_opportunities", [])
    for i, opp in enumerate(opps, 1):
        doc.add_paragraph(f"•  {i}. {opp}")

    doc.add_heading("Projected Financial Impact", level=2)
    doc.add_paragraph(exec_report.get("estimated_business_impact", "N/A"))

    doc.add_paragraph("\nReport Disclaimer: These recommendations are based only on the uploaded data. Missing, inaccurate, or incomplete information may affect the accuracy and completeness of the conclusions.")

    bio = BytesIO()
    doc.save(bio)
    return bio.getvalue()


def generate_csv_export(analytics_report: dict) -> bytes:
    """Generate merged KPIs and analytical tables CSV dataset."""
    from io import StringIO
    import csv
    out = StringIO()
    writer = csv.writer(out)

    writer.writerow(["=== DETAILED BUSINESS DIAGNOSTIC REPORT ==="])
    writer.writerow([])

    writer.writerow(["--- CORE KEY PERFORMANCE INDICATORS ---"])
    kpis = analytics_report.get("kpis", {})
    for k, v in kpis.items():
        writer.writerow([k.replace("_", " ").title(), f"{v:.2f}" if isinstance(v, float) else v])
    writer.writerow([])

    writer.writerow(["--- TOP PRODUCTS ANALYSIS ---"])
    writer.writerow(["Rank", "Product Name", "Revenue (INR)", "Quantity Sold", "Contribution %"])
    top_prods = analytics_report.get("top_lists", {}).get("top_products", [])
    for i, p in enumerate(top_prods):
        writer.writerow([i+1, p.get("product"), p.get("revenue"), p.get("quantity"), p.get("contribution_pct")])
    writer.writerow([])

    writer.writerow(["--- TOP CUSTOMERS ANALYSIS ---"])
    writer.writerow(["Rank", "Customer ID/Name", "Revenue Contribution (INR)", "Revenue Share %"])
    top_custs = analytics_report.get("top_lists", {}).get("top_customers", [])
    for i, c in enumerate(top_custs):
        writer.writerow([i+1, c.get("customer"), c.get("revenue"), c.get("percentage")])

    return out.getvalue().encode("utf-8")


def generate_chart_png(analytics_report: dict) -> bytes:
    """Generate Matplotlib bar chart byte stream for Top Products."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from io import BytesIO

    top_prods = analytics_report.get("top_lists", {}).get("top_products", [])[:5]
    names = [p.get("product", "")[:12] for p in top_prods]
    revs = [p.get("revenue", 0.0) for p in top_prods]

    fig, ax = plt.subplots(figsize=(6, 3.5))
    colors_list = ['#1a1a2e', '#16213e', '#0f3460', '#533483', '#3f72af']
    bars = ax.bar(names, revs, color=colors_list[:len(names)], edgecolor='#dddddd', width=0.45)

    ax.set_title("Top 5 Products by Revenue (INR)", fontsize=10, fontweight='bold', color='#1a1a2e')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#cccccc')
    ax.spines['bottom'].set_color('#cccccc')
    ax.tick_params(axis='both', colors='#555555', labelsize=8)

    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2.0, height, f"₹{height:,.0f}", ha='center', va='bottom', fontsize=8, color='#333333')

    plt.tight_layout()
    bio = BytesIO()
    plt.savefig(bio, format='png', dpi=200, transparent=True)
    plt.close()
    return bio.getvalue()


def _page_reports() -> None:
    """Render the Reports page — generate and download PDF, DOCX, CSV, and PNG charts."""
    import asyncio
    from pathlib import Path
    from backend.agents.report_agent import ReportAgent
    from backend.config.settings import settings

    st.header("📄 Reports & Export Hub")
    st.write("Generate and download strategic executive briefings, raw metrics, and charts in professional formats.")

    executive_report = st.session_state.get("executive_report")
    analytics_report = st.session_state.get("analytics_report")
    file_name = (
        st.session_state.get("executive_file_name")
        or st.session_state.get("analytics_file_name")
        or st.session_state.get("workflow_file_name")
    )

    if not executive_report:
        st.info(
            "No Executive Report found. \n\n"
            "Please run **🧠 Executive Intelligence** first (or use **🔄 Workflow Execution**), "
            "then return here to access the Export Hub."
        )
        return

    st.success(f"✅ Report assets for **{file_name}** are loaded and ready for export.")
    st.write("")

    # ── Export Panel 4-Column Grid ──────────────────────────────────────────
    st.subheader("📥 Export Options")
    st.caption("Click to build and download your diagnostic outputs in professional business formats.")

    ec1, ec2, ec3, ec4 = st.columns(4)

    # Column 1: PDF Briefing
    with ec1:
        st.markdown(
            """
            <div class="export-card">
                <div class="ec-icon">📄</div>
                <div class="ec-title">Full PDF Report</div>
                <div class="ec-desc">Consulting-grade PDF briefing with charts, Cover Page and Table of Contents.</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.write("")
        # Trigger PDF generation button
        if st.button("Build PDF Briefing", type="primary", key="btn_pdf"):
            settings.ensure_directories()
            agent = ReportAgent()
            agent_input = AgentInput(
                data={
                    "filename": file_name,
                    "executive_report": executive_report,
                    "analytics_report": analytics_report,
                },
                metadata={"filename": file_name},
            )
            with st.spinner("Generating ReportLab canvas..."):
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    try:
                        result = loop.run_until_complete(agent.execute(agent_input))
                    finally:
                        loop.close()
                except Exception:
                    result = asyncio.run(agent.execute(agent_input))

            if result.status == "success":
                report_meta = result.data
                st.session_state["report_path"] = report_meta["report_path"]
                st.session_state["report_filename"] = report_meta["report_filename"]
                st.session_state["report_size_bytes"] = report_meta["size_bytes"]
                st.session_state["report_file_name"] = file_name
                st.success("✅ PDF built!")
            else:
                st.error("❌ PDF generation failed.")

        # If PDF built, show download button
        pdf_path_str = st.session_state.get("report_path")
        pdf_filename = st.session_state.get("report_filename")
        if pdf_path_str and st.session_state.get("report_file_name") == file_name:
            p_path = Path(pdf_path_str)
            if p_path.exists():
                with open(p_path, "rb") as f:
                    pdf_bytes = f.read()
                st.download_button(
                    label="📥 Download PDF",
                    data=pdf_bytes,
                    file_name=pdf_filename,
                    mime="application/pdf",
                    key="dl_pdf_btn"
                )

    # Column 2: Word DOCX
    with ec2:
        st.markdown(
            """
            <div class="export-card">
                <div class="ec-icon">📝</div>
                <div class="ec-title">Summary (DOCX)</div>
                <div class="ec-desc">Plain-English Strategic Summary and Roadmap checklists in Microsoft Word format.</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.write("")
        try:
            docx_data = generate_docx_summary(file_name, executive_report)
            st.download_button(
                label="📥 Download DOCX",
                data=docx_data,
                file_name=f"Executive_Summary_{Path(file_name).stem}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                key="btn_docx"
            )
        except Exception as e:
            st.error(f"Failed to build Word summary: {e}")

    # Column 3: CSV Metrics
    with ec3:
        st.markdown(
            """
            <div class="export-card">
                <div class="ec-icon">📊</div>
                <div class="ec-title">KPI Tables (CSV)</div>
                <div class="ec-desc">Raw core KPIs, products, and customer metric sheets merged into a clean CSV.</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.write("")
        if analytics_report:
            try:
                csv_data = generate_csv_export(analytics_report)
                st.download_button(
                    label="📥 Download CSV",
                    data=csv_data,
                    file_name=f"Analytical_KPIs_{Path(file_name).stem}.csv",
                    mime="text/csv",
                    key="btn_csv"
                )
            except Exception as e:
                st.error(f"Failed to build CSV: {e}")
        else:
            st.caption("No analytics report data found.")

    # Column 4: PNG Chart
    with ec4:
        st.markdown(
            """
            <div class="export-card">
                <div class="ec-icon">📷</div>
                <div class="ec-title">Product Chart (PNG)</div>
                <div class="ec-desc">High-resolution diagnostic bar chart of your top 5 revenue generating items.</div>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.write("")
        if analytics_report:
            try:
                png_data = generate_chart_png(analytics_report)
                st.download_button(
                    label="📥 Download PNG",
                    data=png_data,
                    file_name=f"Top_Products_Chart_{Path(file_name).stem}.png",
                    mime="image/png",
                    key="btn_png"
                )
            except Exception as e:
                st.error(f"Failed to build chart: {e}")
        else:
            st.caption("No analytics report data found.")

    # ── Report History ────────────────────────────────────────────────────────
    report_history = st.session_state.get("report_history", [])
    if report_history:
        st.divider()
        with st.expander(f"📂 Generated Reports This Session ({len(report_history)})", expanded=False):
            for i, meta in enumerate(reversed(report_history)):
                p = Path(meta["report_path"])
                size_kb = meta["size_bytes"] / 1024
                col_h1, col_h2 = st.columns([4, 1])
                with col_h1:
                    st.markdown(f"**{len(report_history) - i}.** `{meta['report_filename']}` — {size_kb:.1f} KB")
                with col_h2:
                    if p.exists():
                        with open(p, "rb") as f:
                            data = f.read()
                        st.download_button(
                            label="⬇️ Download",
                            data=data,
                            file_name=meta["report_filename"],
                            mime="application/pdf",
                            key=f"dl_hist_{i}",
                        )
                    else:
                        st.caption("File removed")


def _page_ask_my_data() -> None:
    """Render the '💬 Ask My Data' Retrieval-Augmented Chat page."""
    import json
    import streamlit as st
    from google import genai
    from backend.config.settings import settings

    st.header("💬 Ask My Data")
    st.write("Chat directly with the business insights, clean data metrics, validation logs, and advisor reports.")

    # Gate Check
    cleaning_rep = st.session_state.get("cleaning_report")
    validation_rep = st.session_state.get("validation_report")
    analytics_rep = st.session_state.get("analytics_report")
    executive_rep = st.session_state.get("executive_report")
    critic_rep = st.session_state.get("critic_report")

    if not (cleaning_rep or validation_rep or analytics_rep or executive_rep or critic_rep):
        st.warning(
            "⚠️ **No Analysis Data Available** — We cannot start the chat because you haven't run any "
            "diagnostics yet. Go to **🔄 Workflow Execution** (or individual tabs) to process your sales file first."
        )
        return

    # Initialise chat history
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    # Clear Chat button
    if st.button("🗑️ Clear Chat History"):
        st.session_state["chat_history"] = []
        st.rerun()

    # Suggestion Chips
    st.markdown("💡 **Suggested Questions:**")
    col_s1, col_s2, col_s3, col_s4, col_s5 = st.columns(5)

    suggestions = [
        "Explain in plain English why daily sales dropped on specific dates.",
        "What are the top products I should focus on?",
        "Who is my VIP customer and what is their revenue contribution?",
        "Provide a summary of data errors and missing parameters from my validation logs.",
        "Tell me the priority actions I need to execute tomorrow."
    ]

    clicked_suggestion = None
    if col_s1.button("📉 Why sales dropped?", use_container_width=True):
        clicked_suggestion = suggestions[0]
    if col_s2.button("🛍️ Top products?", use_container_width=True):
        clicked_suggestion = suggestions[1]
    if col_s3.button("👑 Best customers?", use_container_width=True):
        clicked_suggestion = suggestions[2]
    if col_s4.button("⚖️ Data quality?", use_container_width=True):
        clicked_suggestion = suggestions[3]
    if col_s5.button("⚡ Tomorrow's actions?", use_container_width=True):
        clicked_suggestion = suggestions[4]

    # Render existing history
    for msg in st.session_state["chat_history"]:
        role = msg["role"]
        avatar = "👤" if role == "user" else "🤖"
        with st.chat_message(role, avatar=avatar):
            st.write(msg["content"])

    # Capture chat input
    user_query = st.chat_input("Ask a question about your report...")
    if clicked_suggestion:
        user_query = clicked_suggestion

    if user_query:
        # Display user message
        with st.chat_message("user", avatar="👤"):
            st.write(user_query)
        st.session_state["chat_history"].append({"role": "user", "content": user_query})

        # Call Gemini API
        api_key = settings.GEMINI_API_KEY
        if not api_key:
            st.error("❌ Gemini API Key is missing. Configure GEMINI_API_KEY in your settings.")
            return

        # Context construction (RAG)
        reports_context = {
            "cleaning_report": cleaning_rep or {},
            "validation_report": validation_rep or {},
            "analytics_report": analytics_rep or {},
            "executive_report": executive_rep or {},
            "critic_report": critic_rep or {}
        }
        context_str = json.dumps(reports_context, indent=2)

        system_prompt = (
            "You are a friendly business advisor helping a small shop owner understand their numbers.\n"
            "You have been given the following reports that were already generated by our analysis system.\n"
            "Answer the user's question using ONLY the provided report context. Do NOT make up numbers or analyze the raw CSV file.\n"
            "If the answer cannot be found in the reports, answer exactly: 'I cannot find that information in your current reports. Please run the analysis again with a more complete dataset.'\n"
            "Keep your answers short (2-4 sentences). Use plain English and specific numbers from the reports.\n\n"
            f"[REPORT DETAILS]:\n{context_str}"
        )

        contents = [system_prompt]
        for h in st.session_state["chat_history"][:-1]:
            role_prefix = "User: " if h["role"] == "user" else "Advisor: "
            contents.append(f"{role_prefix}{h['content']}")
        contents.append(f"User: {user_query}")

        with st.spinner("Reviewing reports..."):
            try:
                client = genai.Client(api_key=api_key)
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents="\n".join(contents),
                )
                response_text = response.text.strip()
            except Exception as e:
                response_text = f"⚠️ Connection error: {e}"

        # Display model response
        with st.chat_message("assistant", avatar="🤖"):
            st.write(response_text)
        st.session_state["chat_history"].append({"role": "model", "content": response_text})
        st.rerun()


def _page_settings() -> None:
    """Render the settings / configuration page."""
    st.header("⚙️ Settings")

    with st.expander("Database Connection", expanded=False):
        st.text_input("PostgreSQL URL", placeholder="postgresql+psycopg2://user:pass@host/db", type="password")
        st.button("Test Connection", disabled=True)

    with st.expander("Gemini API", expanded=False):
        st.text_input("API Key", placeholder="Enter your Gemini API key", type="password")
        st.button("Validate Key", disabled=True)

    with st.expander("Application", expanded=False):
        st.selectbox("Environment", ["development", "staging", "production"], index=0, disabled=True)
        st.selectbox("Log Level", ["DEBUG", "INFO", "WARNING", "ERROR"], index=1, disabled=True)


# ─────────────────────────────────────────────────────────────────────────────
# Route to the selected page
# ─────────────────────────────────────────────────────────────────────────────
_PAGES: dict[str, callable] = {
    "🏠 Dashboard": _page_dashboard,
    "📁 Upload Data": _page_upload,
    "🔄 Workflow Execution": _page_workflow_execution,
    "🔍 Data Preview": _page_data_preview,
    "🧼 Cleaning Report": _page_cleaning_report,
    "🛡️ Business Validation": _page_business_validation,
    "📊 Business Analytics": _page_business_analytics,
    "🧠 Executive Intelligence": _page_executive_intelligence,
    "🔍 AI Review": _page_ai_review,
    "📈 Visualisations": _page_visualisations,
    "📄 Reports": _page_reports,
    "💬 Ask My Data": _page_ask_my_data,
    "⚙️ Settings": _page_settings,
}

# Render the active page
_PAGES.get(page, _page_dashboard)()
