"""Page 7: Executive PDF Audit Reports & Export Hub."""

import html
import streamlit as st

from frontend.components.risk_cards import RISK_COLORS, clean_html, render_kpi_card, risk_badge_html
from frontend.components.sidebar import (
    get_api_client,
    render_disclaimer_footer,
    render_page_header,
    render_sidebar_context,
)
from frontend.components.ui_kit import LUCIDE_SVG
from frontend.utils.api_client import APIError


client = get_api_client()
health, docs, selected_id = render_sidebar_context(client)

render_page_header(
    title="Executive Reports",
    subtitle="Download audit-ready, publication-grade PDF contract summaries, risk scoring tables, and comparative benchmarks.",
    category="Audit Reports",
    active_doc_name=selected_id,
)

if health is None:
    st.error("Backend offline. Please start or connect to the LegalEase API server.")
    st.stop()

# Active Contract Report Hero Section (Stitch 2-column Reports Center)
if selected_id:
    try:
        analysis = client.get_analysis(selected_id)
        score_val = analysis.get("overall_risk_score")
        level_val = str(analysis.get("overall_risk_level", "low")).lower()
        mode_val = analysis.get("analysis_mode", "deterministic_fallback")
        report_ready = analysis.get("report_available", False)
        overview = analysis.get("risk_distribution") or {}
        total_clauses = int(analysis.get("clause_count") or len(analysis.get("clauses") or []) or sum(int(v or 0) for v in overview.values()))
        crit_c = int(overview.get("critical") or 0)
        high_c = int(overview.get("high") or 0)
        med_c = int(overview.get("medium") or 0)
        low_c = int(overview.get("low") or 0)

        r_badge = risk_badge_html(level_val)
        rep_left, rep_right = st.columns([1.35, 1.0], gap="medium")

        with rep_left:
            st.markdown(
                clean_html(
                    f"""
                    <div class="le-card" style="border-top:3px solid #4F46E5; background:#FFFFFF; margin-bottom:0.85rem; padding:1.35rem;">
                        <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.85rem;">
                            <div>
                                <div style="font-size:0.72rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#4F46E5;">ACTIVE CONTRACT AUDIT DOSSIER</div>
                                <div style="font-size:1.18rem; font-weight:800; color:#111827; margin-top:0.2rem;">{html.escape(analysis['filename'])}</div>
                            </div>
                            <div style="display:flex; align-items:center; gap:0.5rem;">
                                {r_badge}
                                <span style="font-size:0.82rem; font-weight:700; color:#111827; background:#F8FAFC; border:1px solid #E5E7EB; padding:0.25rem 0.65rem; border-radius:6px;">
                                    Score: {score_val}/100
                                </span>
                            </div>
                        </div>
                        <div style="display:grid; grid-template-columns:repeat(4, minmax(0,1fr)); gap:0.65rem; margin-bottom:0.95rem;">
                            <div style="background:#FEF2F2; border:1px solid #FECACA; border-radius:8px; padding:0.55rem 0.7rem;">
                                <div style="font-size:0.68rem; font-weight:700; color:#991B1B; text-transform:uppercase;">Critical</div>
                                <div style="font-size:1.1rem; font-weight:800; color:#DC2626;">{crit_c}</div>
                            </div>
                            <div style="background:#FFF7ED; border:1px solid #FED7AA; border-radius:8px; padding:0.55rem 0.7rem;">
                                <div style="font-size:0.68rem; font-weight:700; color:#9A3412; text-transform:uppercase;">High</div>
                                <div style="font-size:1.1rem; font-weight:800; color:#EA580C;">{high_c}</div>
                            </div>
                            <div style="background:#FFFBEB; border:1px solid #FDE68A; border-radius:8px; padding:0.55rem 0.7rem;">
                                <div style="font-size:0.68rem; font-weight:700; color:#92400E; text-transform:uppercase;">Medium</div>
                                <div style="font-size:1.1rem; font-weight:800; color:#D97706;">{med_c}</div>
                            </div>
                            <div style="background:#ECFDF5; border:1px solid #A7F3D0; border-radius:8px; padding:0.55rem 0.7rem;">
                                <div style="font-size:0.68rem; font-weight:700; color:#065F46; text-transform:uppercase;">Low</div>
                                <div style="font-size:1.1rem; font-weight:800; color:#16A34A;">{low_c}</div>
                            </div>
                        </div>
                        <div style="font-size:0.8rem; color:#6B7280; border-top:1px solid #F3F4F6; padding-top:0.7rem;">
                            Document ID: <code>{html.escape(selected_id)}</code> &bull;
                            Type: <strong>{html.escape(analysis.get('detected_contract_type', 'General'))}</strong> &bull;
                            Clauses: <strong>{total_clauses}</strong> &bull;
                            Engine: <code>{html.escape(mode_val)}</code>
                        </div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

            if not report_ready:
                st.warning("PDF generation has not run or was skipped because the analysis pipeline has not yet completed.")
            else:
                pdf_bytes = client.download_report_bytes(selected_id)
                st.download_button(
                    label=f"Download Formal PDF Report (LegalEase_Report_{selected_id}.pdf)",
                    data=pdf_bytes,
                    file_name=f"LegalEase_Report_{selected_id}.pdf",
                    mime="application/pdf",
                    type="primary",
                    width="stretch",
                )

        with rep_right:
            status_pill_bg = "#ECFDF5" if report_ready else "#FFFBEB"
            status_pill_fg = "#065F46" if report_ready else "#92400E"
            status_pill_txt = "PDF Ready for Export" if report_ready else "Pending Analysis"
            st.markdown(
                clean_html(
                    f"""
                    <div class="le-card" style="background:#FFFFFF; padding:1.35rem; height:100%;">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.85rem;">
                            <div style="font-size:0.96rem; font-weight:700; color:#111827;">Report Generation Status</div>
                            <span style="font-size:0.72rem; font-weight:700; background:{status_pill_bg}; color:{status_pill_fg}; padding:0.2rem 0.6rem; border-radius:999px;">
                                {status_pill_txt}
                            </span>
                        </div>
                        <div style="font-size:0.8rem; color:#6B7280; margin-bottom:0.85rem; line-height:1.45;">
                            Every ReportLab executive dossier compiles verified clause evidence, Python-computed risk scores, and RAG benchmark gaps.
                        </div>
                        <div style="display:flex; flex-direction:column; gap:0.5rem;">
                            <div style="display:flex; align-items:center; gap:0.5rem; font-size:0.8rem; color:#111827;">
                                <span style="color:#0D9488;">{LUCIDE_SVG['check_circle']}</span> Executive Risk Overview &amp; Score Breakdown
                            </div>
                            <div style="display:flex; align-items:center; gap:0.5rem; font-size:0.8rem; color:#111827;">
                                <span style="color:#0D9488;">{LUCIDE_SVG['check_circle']}</span> Clause-by-Clause Findings &amp; Severity Badges
                            </div>
                            <div style="display:flex; align-items:center; gap:0.5rem; font-size:0.8rem; color:#111827;">
                                <span style="color:#0D9488;">{LUCIDE_SVG['check_circle']}</span> Missing Standard Clause Gap Checklist
                            </div>
                            <div style="display:flex; align-items:center; gap:0.5rem; font-size:0.8rem; color:#111827;">
                                <span style="color:#0D9488;">{LUCIDE_SVG['check_circle']}</span> RAG Reference Clause Comparisons
                            </div>
                        </div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

    except APIError as exc:
        st.info(f"Report dossier unavailable for active contract: {exc.message}")

st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

# Catalog of All Generated Reports
st.markdown(
    """
    <div class="le-section-header">
        <div>
            <h3 class="le-section-title">All Generated PDF Audit Reports</h3>
            <p class="le-section-subtitle">Catalog of available document summaries across all analyzed agreements</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

try:
    reports = client.list_reports()
except APIError as exc:
    st.error(exc.message)
    reports = []

if not reports:
    st.markdown(
        """
        <div class="le-card" style="text-align:center; padding:2.5rem;">
            <div style="display:inline-flex; align-items:center; justify-content:center; width:44px; height:44px; border-radius:12px; background:#EEF2FF; color:#4F46E5; margin-bottom:0.75rem;">
                <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 7h-3a2 2 0 0 1-2-2V2"/><path d="M9 18a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h7l4 4v10a2 2 0 0 1-2 2Z"/><path d="M3 7.6v12.8A1.6 1.6 0 0 0 4.6 22h9.8"/></svg>
            </div>
            <div style="font-size:1.1rem; font-weight:700; color:#111827;">No Reports Generated Yet</div>
            <div style="font-size:0.84rem; color:#748094; max-width:400px; margin:0.25rem auto 1rem auto;">
                Full PDF reports are automatically compiled with ReportLab whenever a contract completes analysis.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    for idx, rep in enumerate(reports):
        doc_id = rep["document_id"]
        fname = rep.get("filename", doc_id)
        ctype = rep.get("detected_contract_type") or "General Agreement"
        created_at = rep.get("created_at") or "Recently"
        score = rep.get("overall_risk_score")
        level = str(rep.get("overall_risk_level") or "low").lower()
        badge = risk_badge_html(level)

        st.markdown(
            f"""
            <div class="le-card" style="margin-bottom:0.85rem;">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                    <div>
                        <div style="display:flex; align-items:center; gap:0.5rem;">
                            <span style="display:inline-flex; color:#4F46E5;">{LUCIDE_SVG['file_text']}</span>
                            <span style="font-size:1.02rem; font-weight:700; color:#111827;">{html.escape(fname)}</span>
                            <code style="font-size:0.75rem;">{html.escape(doc_id)}</code>
                        </div>
                        <div style="font-size:0.8rem; color:#748094; margin-top:0.2rem; margin-left:1.6rem;">
                            Type: <strong>{html.escape(ctype)}</strong> &bull; Generated: {html.escape(created_at)}
                        </div>
                    </div>
                    <div style="display:flex; align-items:center; gap:0.75rem;">
                        {badge}
                        <span style="font-size:0.85rem; font-weight:700; color:#101B35;">
                            {score if score is not None else '—'}/100
                        </span>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        dl_col1, dl_col2 = st.columns([4, 1])
        with dl_col2:
            try:
                rep_data = client.download_report_bytes(doc_id)
                st.download_button(
                    label="Download PDF",
                    data=rep_data,
                    file_name=f"LegalEase_Report_{doc_id}.pdf",
                    mime="application/pdf",
                    key=f"dl_rep_{doc_id}_{idx}",
                    width="stretch",
                )
            except APIError:
                st.caption("Download unavailable")

render_disclaimer_footer()
