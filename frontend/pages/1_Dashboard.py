# Page 1: LegalEase Enterprise Contract Intelligence Command Center.

import html
import streamlit as st

from frontend.components.dashboard_widgets import (
    COMMAND_CENTER_CSS,
    render_contracts_data_grid,
    render_intelligence_summary_panel,
    render_metric_tile,
    render_portfolio_risk_panel,
)
from frontend.components.risk_cards import clean_html
from frontend.components.sidebar import (
    get_api_client,
    inject_custom_css,
    render_disclaimer_footer,
    render_sidebar_context,
)
from frontend.utils.api_client import APIError


client = get_api_client()
health, docs, selected_id = render_sidebar_context(client)

inject_custom_css()
st.markdown(COMMAND_CENTER_CSS, unsafe_allow_html=True)

if health is None:
    st.error("Cannot connect to LegalEase FastAPI server. Ensure the backend is active at http://127.0.0.1:8000.")
    st.stop()

# 1. Compact Command Center Header
hdr_left, hdr_filter, hdr_refresh, hdr_cta = st.columns([2.6, 1.4, 0.95, 1.55], vertical_alignment="center")
with hdr_left:
    st.markdown(
        clean_html(
            """
            <div style="padding-bottom:0.35rem;">
                <div class="le-cc-breadcrumb">LEGALEASE / <span>OVERVIEW</span></div>
                <h1 class="le-cc-title">Contract Intelligence</h1>
                <p class="le-cc-subtitle">Monitor your portfolio, inspect clause exposure, and manage contract workflows.</p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

with hdr_filter:
    portfolio_scope = st.selectbox(
        "Portfolio Scope",
        ["All Contracts", "Analyzed Only", "Pending Review", "High & Critical Risk"],
        label_visibility="collapsed",
        key="cc_portfolio_scope",
    )

with hdr_refresh:
    if st.button("Refresh", use_container_width=True, key="cc_refresh_btn"):
        st.rerun()

with hdr_cta:
    if st.button("Upload Contract", type="primary", use_container_width=True, key="cc_upload_btn"):
        st.switch_page("pages/2_Upload_Contract.py")

st.markdown("<div style='border-bottom:1px solid #E2E8F0; margin-bottom:1rem;'></div>", unsafe_allow_html=True)

# Apply portfolio scope filter cleanly
if portfolio_scope == "Analyzed Only":
    scoped_docs = [d for d in docs if d.get("processing_status") == "analyzed"]
elif portfolio_scope == "Pending Review":
    scoped_docs = [d for d in docs if d.get("processing_status") in {"uploaded", "processing", "partially_analyzed"}]
elif portfolio_scope == "High & Critical Risk":
    scoped_docs = [d for d in docs if str(d.get("overall_risk_level") or "").lower() in {"high", "critical"}]
else:
    scoped_docs = list(docs)

# 2. Compute Real Portfolio Metrics
total_docs = len(scoped_docs)
analyzed_docs = [d for d in scoped_docs if d.get("processing_status") == "analyzed"]
pending_docs = [d for d in scoped_docs if d.get("processing_status") in {"uploaded", "processing", "partially_analyzed"}]
high_risk_contracts = sum(
    1 for d in analyzed_docs if str(d.get("overall_risk_level") or "").lower() in {"high", "critical"}
)
fallback_contracts = sum(1 for d in analyzed_docs if d.get("fallback_used"))
alert_contracts = sum(1 for d in scoped_docs if d.get("ocr_required") or d.get("processing_status") == "failed")

severity_counts = {
    "critical": 0,
    "high": 0,
    "medium": 0,
    "low": 0,
    "uncertain": 0,
    "no_notable_risk": 0,
}
risk_scores: list[float] = []
verified_rates: list[float] = []

for d in analyzed_docs:
    s = d.get("overall_risk_score")
    if s is not None:
        risk_scores.append(float(s))
    try:
        analysis = client.get_analysis(d["document_id"])
        dist = analysis.get("risk_distribution", {})
        for k in severity_counts:
            severity_counts[k] += int(dist.get(k, 0))
        v_sum = analysis.get("verification_summary") or {}
        if "verification_rate_percent" in v_sum:
            verified_rates.append(float(v_sum["verification_rate_percent"]))
    except APIError:
        pass

avg_risk_score = round(sum(risk_scores) / len(risk_scores), 1) if risk_scores else None
avg_verified_rate = round(sum(verified_rates) / len(verified_rates), 1) if verified_rates else None
high_crit_clauses = severity_counts["critical"] + severity_counts["high"]
analyzed_pct = int(round((len(analyzed_docs) / total_docs) * 100)) if total_docs > 0 else 0

# 5-Column Enterprise Metric Overview
m1, m2, m3, m4, m5 = st.columns(5)
with m1:
    pdf_count = sum(1 for d in scoped_docs if d.get("file_type") == "pdf")
    docx_count = sum(1 for d in scoped_docs if d.get("file_type") == "docx")
    render_metric_tile(
        label="Total Contracts",
        value=total_docs,
        subtitle=f"{pdf_count} PDF · {docx_count} DOCX",
        icon_key="file_stack",
    )
with m2:
    render_metric_tile(
        label="Analyzed",
        value=len(analyzed_docs),
        subtitle=f"{analyzed_pct}% of active scope",
        icon_key="check_circle",
        accent="#16A36A" if len(analyzed_docs) > 0 else "#101B35",
    )
with m3:
    render_metric_tile(
        label="High & Critical",
        value=high_crit_clauses,
        subtitle=f"{severity_counts['critical']} critical · {severity_counts['high']} high",
        icon_key="shield_alert",
        accent="#DC4545" if high_crit_clauses > 0 else "#16A36A",
    )
with m4:
    render_metric_tile(
        label="Pending Reviews",
        value=len(pending_docs),
        subtitle="Awaiting or in progress",
        icon_key="clock",
        accent="#D97706" if len(pending_docs) > 0 else "#101B35",
    )
with m5:
    score_val = f"{avg_risk_score}/100" if avg_risk_score is not None else "N/A"
    score_accent = "#DC4545" if (avg_risk_score or 0) >= 80 else ("#E87536" if (avg_risk_score or 0) >= 60 else "#356AE6")
    render_metric_tile(
        label="Avg Risk Score",
        value=score_val,
        subtitle="Across analyzed files",
        icon_key="gauge",
        accent=score_accent if avg_risk_score is not None else "#101B35",
    )

st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

# 3. Main Two-Column Analytics Section
analytics_left, analytics_right = st.columns([1.3, 1], gap="medium")
with analytics_left:
    render_portfolio_risk_panel(severity_counts, len(analyzed_docs))

with analytics_right:
    render_intelligence_summary_panel(
        high_risk_contracts=high_risk_contracts,
        fallback_contracts=fallback_contracts,
        alert_contracts=alert_contracts,
        verified_rate_avg=avg_verified_rate,
        recent_docs=scoped_docs,
    )

# 4. Compact Workflow Quick Actions Strip (Zero emojis)
st.markdown(
    clean_html(
        """
        <div style="font-size:0.74rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#718096; margin:0.4rem 0 0.45rem 0;">
            Quick Actions
        </div>
        """
    ),
    unsafe_allow_html=True,
)
qa1, qa2, qa3, qa4, qa5, qa6 = st.columns(6)
with qa1:
    if st.button("Upload Contract", use_container_width=True, key="qa_upload"):
        st.switch_page("pages/2_Upload_Contract.py")
with qa2:
    if st.button("Document Analysis", use_container_width=True, key="qa_doc"):
        st.switch_page("pages/Document_Analysis.py")
with qa3:
    if st.button("Risk Assessment", use_container_width=True, key="qa_risk"):
        st.switch_page("pages/3_Risk_Analysis.py")
with qa4:
    if st.button("Clause Comparison", use_container_width=True, key="qa_cmp"):
        st.switch_page("pages/4_Clause_Comparison.py")
with qa5:
    if st.button("Missing Clauses", use_container_width=True, key="qa_missing"):
        st.switch_page("pages/Missing_Clauses.py")
with qa6:
    if st.button("Reports", use_container_width=True, key="qa_reports"):
        st.switch_page("pages/5_Reports.py")

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

# 5. Professional Recent Contracts Data Grid & Document Management
st.markdown(
    clean_html(
        """
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
            <div>
                <h3 style="margin:0; font-size:0.98rem; font-weight:700; color:#101B35;">Recent Contracts</h3>
                <p style="margin:0.1rem 0 0 0; font-size:0.78rem; color:#718096;">Search, filter, sort, and manage uploaded portfolio agreements</p>
            </div>
        </div>
        """
    ),
    unsafe_allow_html=True,
)

tb_search, tb_status, tb_sort = st.columns([2.2, 1.2, 1.2])
with tb_search:
    search_query = st.text_input(
        "Search contracts",
        placeholder="Search by contract name or document ID...",
        label_visibility="collapsed",
        key="cc_grid_search",
    )
with tb_status:
    status_filter = st.selectbox(
        "Status",
        ["All Statuses", "analyzed", "uploaded", "processing", "partially_analyzed", "failed"],
        format_func=lambda x: x if x == "All Statuses" else x.replace("_", " ").title(),
        label_visibility="collapsed",
        key="cc_grid_status",
    )
with tb_sort:
    sort_by = st.selectbox(
        "Sort",
        ["Newest First", "Risk Score (High to Low)", "Risk Score (Low to High)", "Name (A to Z)"],
        label_visibility="collapsed",
        key="cc_grid_sort",
    )

filtered_docs = [
    d for d in scoped_docs
    if (status_filter == "All Statuses" or d.get("processing_status") == status_filter)
    and (
        not search_query.strip()
        or search_query.strip().lower() in d.get("filename", "").lower()
        or search_query.strip().lower() in d.get("document_id", "").lower()
    )
]

if sort_by == "Risk Score (High to Low)":
    filtered_docs.sort(key=lambda d: (d.get("overall_risk_score") is not None, d.get("overall_risk_score") or -1.0), reverse=True)
elif sort_by == "Risk Score (Low to High)":
    filtered_docs.sort(key=lambda d: (d.get("overall_risk_score") is None, d.get("overall_risk_score") or 999.0))
elif sort_by == "Name (A to Z)":
    filtered_docs.sort(key=lambda d: d.get("filename", "").lower())

render_contracts_data_grid(filtered_docs, selected_id)

# Inline Document Selection & Management Toolbar
if filtered_docs:
    doc_map = {f"{d['filename']} ({d['document_id']})": d["document_id"] for d in filtered_docs}
    doc_labels = list(doc_map.keys())
    cur_idx = 0
    if selected_id:
        for i, lbl in enumerate(doc_labels):
            if doc_map[lbl] == selected_id:
                cur_idx = i
                break

    act_sel, act_an, act_risk, act_rep, act_del = st.columns([2.2, 1, 1, 0.9, 0.9], vertical_alignment="center")
    with act_sel:
        chosen_doc_lbl = st.selectbox(
            "Manage Contract",
            doc_labels,
            index=cur_idx,
            label_visibility="collapsed",
            key="cc_manage_select",
        )
        managed_id = doc_map[chosen_doc_lbl]
        if managed_id != selected_id:
            st.session_state["selected_document_id"] = managed_id
            st.session_state.pop("sidebar_active_contract", None)
            st.rerun()

    with act_an:
        if st.button("Open Analysis", use_container_width=True, key="cc_act_analysis"):
            st.session_state["selected_document_id"] = managed_id
            st.switch_page("pages/Document_Analysis.py")
    with act_risk:
        if st.button("Risk Review", use_container_width=True, key="cc_act_risk"):
            st.session_state["selected_document_id"] = managed_id
            st.switch_page("pages/3_Risk_Analysis.py")
    with act_rep:
        if st.button("Reports", use_container_width=True, key="cc_act_reports"):
            st.session_state["selected_document_id"] = managed_id
            st.switch_page("pages/5_Reports.py")
    with act_del:
        if st.button("Delete", type="secondary", use_container_width=True, key="cc_act_delete"):
            try:
                client.delete_document(managed_id)
                if st.session_state.get("selected_document_id") == managed_id:
                    st.session_state["selected_document_id"] = None
                st.success(f"Deleted {managed_id}.")
                st.rerun()
            except APIError as exc:
                st.error(exc.message)

render_disclaimer_footer()
