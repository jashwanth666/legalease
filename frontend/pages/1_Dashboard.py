"""Page 1: LegalEase 3.0 Portfolio Overview & Contract Intelligence Dashboard."""

from collections import Counter
from datetime import datetime, timedelta, timezone
import html
import io
import csv
import streamlit as st

from frontend.components.dashboard_widgets import (
    COMMAND_CENTER_CSS,
    render_contracts_data_grid,
)
from frontend.components.risk_cards import clean_html
from frontend.components.sidebar import (
    get_api_client,
    render_disclaimer_footer,
    render_sidebar_context,
)
from frontend.components.ui_kit import (
    LUCIDE_SVG,
    render_empty_state,
    render_stitch_activity_chart,
    render_stitch_donut_card,
    render_stitch_kpi_card,
)
from frontend.utils.api_client import APIError


def _parse_dt(ts_str: str | None) -> datetime | None:
    if not ts_str:
        return None
    try:
        cleaned = str(ts_str).replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def _build_activity_bars(docs: list[dict]) -> list[dict]:
    """Build 7-day Contract Analysis Activity bars from real backend upload/update timestamps."""
    today = datetime.now(timezone.utc).date()
    days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
    counts: Counter = Counter()
    for d in docs:
        dt = _parse_dt(d.get("upload_date") or d.get("updated_at") or d.get("created_at"))
        if dt is not None:
            counts[dt.date()] += 1
    peak = max((counts.get(day, 0) for day in days), default=0)
    return [
        {
            "label": day.strftime("%a"),
            "count": counts.get(day, 0),
            "highlight": counts.get(day, 0) == peak and peak > 0,
        }
        for day in days
    ]


client = get_api_client()
health, docs, selected_id = render_sidebar_context(client)

st.markdown(COMMAND_CENTER_CSS, unsafe_allow_html=True)

if health is None:
    st.error("Backend offline. Please start or connect to the LegalEase API server.")
    st.stop()

# ── 1. Stitch Top Header & Action Bar ──────────────────────────────────────────
llm_model = health.get("llm_model") or "Deterministic Fallback"
llm_status = str(health.get("llm_status") or "configured").lower()
dot_color = "#10B981" if llm_status in {"connected", "configured"} else "#D97706"

h_left, h_status, h_refresh, h_upload = st.columns([2.8, 2.2, 1.0, 1.6])
with h_left:
    st.markdown(
        clean_html(
            """
            <div style="padding-bottom:0.25rem;">
                <div style="font-size:0.72rem; font-weight:700; letter-spacing:0.08em; text-transform:uppercase; color:#4F46E5; margin-bottom:0.15rem;">
                    CONTRACT INTELLIGENCE
                </div>
                <h1 style="margin:0; font-size:1.55rem; font-weight:800; color:#111827; letter-spacing:-0.025em; line-height:1.15;">
                    Portfolio Overview
                </h1>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
with h_status:
    st.markdown(
        clean_html(
            f"""
            <div style="display:flex; justify-content:flex-end; align-items:center; height:100%; padding-top:0.65rem;">
                <span style="display:inline-flex; align-items:center; gap:0.45rem; background:#FFFFFF; border:1px solid #E5E7EB; border-radius:999px; padding:0.35rem 0.75rem; font-size:0.75rem; font-weight:600; color:#111827; box-shadow:0 1px 2px rgba(17,24,39,0.03);">
                    <span style="width:7px; height:7px; border-radius:50%; background:{dot_color}; display:inline-block;"></span>
                    AI Engine · {html.escape(llm_model)}
                </span>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
with h_refresh:
    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
    if st.button("Refresh", width="stretch", key="cc_refresh_btn"):
        st.session_state.pop("dash_analysis_cache", None)
        st.rerun()
with h_upload:
    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)
    if st.button("+ Upload Contract", type="primary", width="stretch", key="cc_upload_btn"):
        st.switch_page("pages/2_Upload_Contract.py")

st.markdown("<div style='border-bottom:1px solid #E5E7EB; margin:0.5rem 0 1rem 0;'></div>", unsafe_allow_html=True)

if not docs:
    render_empty_state(
        title="No Contracts in Workspace",
        subtitle="Upload a PDF or DOCX agreement to unlock automated clause segmentation, risk scoring, RAG template comparison, and PDF reporting.",
        icon_key="file_stack",
    )
    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    _, cta_mid, _ = st.columns([1.2, 1.2, 1.2])
    with cta_mid:
        if st.button("Upload First Contract", type="primary", width="stretch", key="dash_empty_upload"):
            st.switch_page("pages/2_Upload_Contract.py")
    render_disclaimer_footer()
    st.stop()

# ── Compute Live Portfolio Metrics ─────────────────────────────────────────────
total_docs = len(docs)
pdf_count = sum(1 for d in docs if str(d.get("file_type", "")).lower() == "pdf")
docx_count = sum(1 for d in docs if str(d.get("file_type", "")).lower() == "docx")
analyzed_docs = [d for d in docs if d.get("processing_status") == "analyzed"]
pending_docs = [d for d in docs if d.get("processing_status") in {"uploaded", "queued", "processing"}]
in_progress_docs = [d for d in docs if d.get("processing_status") in {"queued", "processing"}]
high_risk_docs = [
    d for d in analyzed_docs if str(d.get("overall_risk_level", "")).lower() in {"high", "critical"}
]
critical_docs = [
    d for d in analyzed_docs if str(d.get("overall_risk_level", "")).lower() == "critical"
]

completion_pct = int(round((len(analyzed_docs) / total_docs) * 100)) if total_docs else 0

# Aggregate clause-level severity distribution from analyzed contracts
analysis_cache = st.session_state.setdefault("dash_analysis_cache", {})
overview_by_doc: dict[str, dict] = {}
crit_clauses = 0
high_clauses = 0
med_clauses = 0
low_clauses = 0

for d in analyzed_docs:
    doc_id = d.get("document_id")
    if not doc_id:
        continue
    if d.get("critical_count") is not None:
        overview = {
            "critical": int(d.get("critical_count") or 0),
            "high": int(d.get("high_count") or 0),
            "medium": int(d.get("medium_count") or 0),
            "low": int(d.get("low_count") or 0),
        }
    else:
        if doc_id not in analysis_cache:
            try:
                analysis_cache[doc_id] = client.get_analysis(doc_id)
            except APIError:
                analysis_cache[doc_id] = {}
        overview = (analysis_cache.get(doc_id) or {}).get("risk_distribution") or {}
    overview_by_doc[doc_id] = overview
    crit_clauses += int(overview.get("critical") or 0)
    high_clauses += int(overview.get("high") or 0)
    med_clauses += int(overview.get("medium") or 0)
    low_clauses += int(overview.get("low") or 0)

total_scored_clauses = crit_clauses + high_clauses + med_clauses + low_clauses

# ── 2. Stitch 4-Card KPI Row ───────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4, gap="medium")
with k1:
    render_stitch_kpi_card(
        label="Total Contracts",
        value=total_docs,
        icon_key="file_stack",
        accent_color="#4F46E5",
        icon_bg="#EEF2FF",
        badge_text=f"{pdf_count} PDF · {docx_count} DOCX",
        badge_bg="#EEF2FF",
        badge_color="#4F46E5",
        sub_text="in vault",
    )
with k2:
    render_stitch_kpi_card(
        label="Analyzed Contracts",
        value=len(analyzed_docs),
        icon_key="check_circle",
        accent_color="#0D9488",
        icon_bg="#CCFBF1",
        badge_text=f"{completion_pct}% completion",
        badge_bg="#ECFDF5",
        badge_color="#065F46",
        progress_pct=completion_pct,
    )
with k3:
    render_stitch_kpi_card(
        label="Pending Review",
        value=len(pending_docs),
        icon_key="clock",
        accent_color="#D97706",
        icon_bg="#FEF3C7",
        badge_text=f"{len(in_progress_docs)} processing",
        badge_bg="#FFFBEB",
        badge_color="#92400E",
        sub_text="awaiting action",
    )
with k4:
    render_stitch_kpi_card(
        label="High / Critical Risk",
        value=len(high_risk_docs),
        icon_key="shield_alert",
        accent_color="#DC2626",
        icon_bg="#FEE2E2",
        badge_text="Requires attention" if high_risk_docs else "Clear",
        badge_bg="#FEF2F2" if high_risk_docs else "#ECFDF5",
        badge_color="#991B1B" if high_risk_docs else "#065F46",
        sub_text=f"{len(critical_docs)} critical",
        glow_bg=bool(high_risk_docs),
    )

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

# ── 3. Stitch Analytics Row: Donut Chart + Activity Bar Chart ──────────────────
a_left, a_right = st.columns([1.0, 1.35], gap="medium")
with a_left:
    donut_segments = [
        {"label": "Critical", "count": crit_clauses, "color": "#DC2626"},
        {"label": "High", "count": high_clauses, "color": "#EA580C"},
        {"label": "Medium", "count": med_clauses, "color": "#D97706"},
        {"label": "Low", "count": low_clauses, "color": "#16A34A"},
    ]
    render_stitch_donut_card(
        title="Portfolio Risk Distribution",
        subtitle=f"{len(analyzed_docs)} analyzed contracts by clause severity",
        segments=donut_segments,
        center_value=total_scored_clauses,
        center_label="CLAUSES",
        badge_text="Live",
    )
with a_right:
    bars = _build_activity_bars(docs)
    render_stitch_activity_chart(
        title="Contract Upload Activity",
        subtitle="7-day document upload volume (by upload date)",
        bars=bars,
    )

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

# ── 4. Stitch Monitoring Row: Risk Alerts & AI Processing + Activity Timeline ──
m_left, m_right = st.columns(2, gap="medium")
with m_left:
    queue_badge = f"{len(in_progress_docs)} Processing" if in_progress_docs else "Queue Ready"
    queue_items = []
    for job in in_progress_docs[:2]:
        pct = int(job.get("progress_percent") or 20)
        stage = str(job.get("current_stage") or "processing").replace("_", " ").title()
        queue_items.append(
            f"""
            <div style="background:#F8FAFC; border:1px solid #E5E7EB; border-radius:10px; padding:0.75rem 0.9rem; margin-bottom:0.6rem;">
                <div style="display:flex; justify-content:space-between; font-size:0.8rem; font-weight:600; color:#111827; margin-bottom:0.35rem;">
                    <span>{html.escape(job.get('filename', 'Contract'))}</span>
                    <span style="color:#4F46E5;">{pct}%</span>
                </div>
                <div style="width:100%; height:5px; background:#E5E7EB; border-radius:999px; overflow:hidden; margin-bottom:0.3rem;">
                    <div style="width:{pct}%; height:100%; background:#4F46E5; border-radius:999px;"></div>
                </div>
                <div style="font-size:0.72rem; color:#6B7280;">Stage: {html.escape(stage)}</div>
            </div>
            """
        )

    alert_items = []
    for hr in high_risk_docs[:2]:
        lvl = str(hr.get("overall_risk_level", "high")).upper()
        sc = float(hr.get("overall_risk_score") or 0.0)
        ov = overview_by_doc.get(hr.get("document_id", ""), {})
        hr_crit = int(ov.get("critical") or hr.get("critical_count") or 0)
        hr_high = int(ov.get("high") or hr.get("high_count") or 0)
        is_crit = lvl == "CRITICAL"
        bg_c = "#FEF2F2" if is_crit else "#FFF7ED"
        border_c = "#FECACA" if is_crit else "#FED7AA"
        pill_fg = "#DC2626" if is_crit else "#EA580C"
        alert_items.append(
            f"""
            <div style="background:{bg_c}; border:1px solid {border_c}; border-radius:10px; padding:0.75rem 0.9rem; margin-bottom:0.6rem; display:flex; align-items:flex-start; gap:0.65rem;">
                <span style="color:{pill_fg}; margin-top:2px; flex-shrink:0;">{LUCIDE_SVG['alert_circle']}</span>
                <div style="flex:1; min-width:0;">
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem;">
                        <span style="font-size:0.82rem; font-weight:700; color:#111827; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">{html.escape(hr.get('filename', 'Contract'))}</span>
                        <span style="font-size:0.7rem; font-weight:700; color:{pill_fg}; background:#FFFFFF; padding:2px 7px; border-radius:999px; border:1px solid {border_c}; flex-shrink:0;">{lvl} · {sc:.0f}/100</span>
                    </div>
                    <div style="font-size:0.75rem; color:#6B7280; margin-top:0.2rem;">
                        {hr_crit} critical · {hr_high} high risk findings flagged
                    </div>
                </div>
            </div>
            """
        )

    if not queue_items and not alert_items:
        alert_items.append(
            '<div style="font-size:0.82rem; color:#6B7280; padding:0.75rem 0;">No active high-risk alerts or queued background jobs.</div>'
        )

    st.markdown(
        clean_html(
            f"""
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:1.25rem 1.35rem; box-shadow:0 1px 2px rgba(17,24,39,0.04); height:100%;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:0.9rem;">
                    <div>
                        <div style="font-size:0.98rem; font-weight:700; color:#111827;">Risk Alerts &amp; AI Processing</div>
                        <div style="font-size:0.78rem; color:#6B7280; margin-top:0.15rem;">Active extraction queue &amp; flagged exposure</div>
                    </div>
                    <span style="display:inline-flex; align-items:center; gap:0.3rem; font-size:0.72rem; font-weight:700; color:#4F46E5; background:#EEF2FF; padding:0.2rem 0.6rem; border-radius:8px;">
                        {LUCIDE_SVG['zap']} {html.escape(queue_badge)}
                    </span>
                </div>
                {''.join(queue_items)}
                {''.join(alert_items)}
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

with m_right:
    timeline_rows = []
    for d in docs[:4]:
        st_lbl = str(d.get("processing_status", "uploaded")).lower()
        ts = str(d.get("upload_date") or d.get("updated_at") or d.get("created_at") or "")[:16].replace("T", " ")
        if st_lbl == "analyzed":
            icon_bg, icon_fg, icon_svg = "#ECFDF5", "#16A34A", LUCIDE_SVG["check_circle"]
            verb = "Analysis completed"
        elif st_lbl == "failed":
            icon_bg, icon_fg, icon_svg = "#FEF2F2", "#DC2626", LUCIDE_SVG["alert_circle"]
            verb = "Analysis failed"
        else:
            icon_bg, icon_fg, icon_svg = "#EEF2FF", "#4F46E5", LUCIDE_SVG["file_text"]
            verb = "Uploaded to vault"
        sc_note = (
            f"Risk Score: {float(d['overall_risk_score']):.0f}/100"
            if d.get("overall_risk_score") is not None
            else f"Format: {str(d.get('file_type', '')).upper()}"
        )
        timeline_rows.append(
            f"""
            <div style="display:flex; align-items:flex-start; gap:0.75rem; padding:0.45rem 0; border-bottom:1px solid #F3F4F6;">
                <div style="width:28px; height:28px; border-radius:50%; background:{icon_bg}; color:{icon_fg}; display:flex; align-items:center; justify-content:center; flex-shrink:0; margin-top:2px;">
                    {icon_svg}
                </div>
                <div style="flex:1; min-width:0;">
                    <div style="font-size:0.82rem; color:#111827;">
                        <strong>{verb}</strong> · <span style="color:#4F46E5; font-weight:600;">{html.escape(d.get('filename', 'Contract'))}</span>
                    </div>
                    <div style="font-size:0.73rem; color:#6B7280; margin-top:0.15rem;">
                        {html.escape(ts or 'Recent')} &bull; {html.escape(sc_note)}
                    </div>
                </div>
            </div>
            """
        )

    st.markdown(
        clean_html(
            f"""
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:1.25rem 1.35rem; box-shadow:0 1px 2px rgba(17,24,39,0.04); height:100%;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:0.75rem;">
                    <div>
                        <div style="font-size:0.98rem; font-weight:700; color:#111827;">Recent Activity Timeline</div>
                        <div style="font-size:0.78rem; color:#6B7280; margin-top:0.15rem;">Chronological audit trail across workspace</div>
                    </div>
                </div>
                {''.join(timeline_rows)}
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

# ── 5. Stitch Recent Contracts Table & Actions ─────────────────────────────────
rc_head, rc_export = st.columns([4, 1])
with rc_head:
    st.markdown(
        clean_html(
            """
            <div style="margin-bottom:0.4rem;">
                <h3 style="margin:0; font-size:1.02rem; font-weight:700; color:#111827;">Recent Contracts</h3>
                <p style="margin:0.15rem 0 0 0; font-size:0.78rem; color:#6B7280;">Latest uploaded agreements, risk scores, and workspace actions</p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
with rc_export:
    csv_buf = io.StringIO()
    writer = csv.writer(csv_buf)
    writer.writerow(["Document ID", "Filename", "Type", "Status", "Analysis Mode", "Risk Score", "Risk Level"])
    for d in docs:
        writer.writerow([
            d.get("document_id", ""),
            d.get("filename", ""),
            d.get("file_type", ""),
            d.get("processing_status", ""),
            d.get("analysis_mode", ""),
            d.get("overall_risk_score", ""),
            d.get("overall_risk_level", ""),
        ])
    st.download_button(
        "Export CSV",
        data=csv_buf.getvalue().encode("utf-8"),
        file_name="legalease_portfolio.csv",
        mime="text/csv",
        width="stretch",
        key="dash_export_csv",
    )

f1, f2, f3 = st.columns([2.4, 1.1, 1.1])
with f1:
    search_query = st.text_input(
        "Search contracts",
        placeholder="Search contracts, IDs, or clauses...",
        label_visibility="collapsed",
        key="cc_search_input",
    )
with f2:
    status_filter = st.selectbox(
        "Status filter",
        options=["All Statuses", "Analyzed", "Uploaded", "Processing", "Failed"],
        label_visibility="collapsed",
        key="cc_status_filter",
    )
with f3:
    sort_by = st.selectbox(
        "Sort order",
        options=["Newest First", "Highest Risk First", "Name (A-Z)"],
        label_visibility="collapsed",
        key="cc_sort_by",
    )

filtered_docs = list(docs)
if search_query.strip():
    q = search_query.strip().lower()
    filtered_docs = [
        d
        for d in filtered_docs
        if q in str(d.get("filename", "")).lower() or q in str(d.get("document_id", "")).lower()
    ]
if status_filter != "All Statuses":
    target_st = status_filter.lower()
    if target_st == "processing":
        filtered_docs = [d for d in filtered_docs if d.get("processing_status") in {"queued", "processing"}]
    else:
        filtered_docs = [d for d in filtered_docs if d.get("processing_status") == target_st]

if sort_by == "Highest Risk First":
    filtered_docs.sort(key=lambda d: float(d.get("overall_risk_score") or -1.0), reverse=True)
elif sort_by == "Name (A-Z)":
    filtered_docs.sort(key=lambda d: str(d.get("filename", "")).lower())

render_contracts_data_grid(filtered_docs, selected_id=selected_id)

if filtered_docs:
    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    act_sel, act_open, act_risk, act_rep, act_del = st.columns([2.6, 1.0, 1.0, 0.9, 0.9])
    with act_sel:
        doc_labels = {f"{d['filename']} ({d['document_id']})": d["document_id"] for d in filtered_docs}
        default_idx = 0
        for idx, d in enumerate(filtered_docs):
            if d["document_id"] == selected_id:
                default_idx = idx
                break
        chosen_lbl = st.selectbox(
            "Selected contract",
            options=list(doc_labels.keys()),
            index=default_idx,
            label_visibility="collapsed",
            key="cc_action_doc_sel",
        )
        chosen_id = doc_labels[chosen_lbl]
    with act_open:
        if st.button("Open Analysis", width="stretch", key="cc_act_analysis"):
            st.session_state["selected_document_id"] = chosen_id
            st.switch_page("pages/Document_Analysis.py")
    with act_risk:
        if st.button("Risk Review", width="stretch", key="cc_act_risk"):
            st.session_state["selected_document_id"] = chosen_id
            st.switch_page("pages/3_Risk_Analysis.py")
    with act_rep:
        if st.button("Reports", width="stretch", key="cc_act_reports"):
            st.session_state["selected_document_id"] = chosen_id
            st.switch_page("pages/5_Reports.py")
    with act_del:
        if st.button("Delete", type="secondary", width="stretch", key="cc_act_delete"):
            try:
                client.delete_document(chosen_id)
                if st.session_state.get("selected_document_id") == chosen_id:
                    st.session_state.pop("selected_document_id", None)
                st.success(f"Deleted {chosen_id}.")
                st.rerun()
            except APIError as exc:
                st.error(exc.message)

render_disclaimer_footer()
