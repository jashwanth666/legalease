"""Page 4: Stitch-Aligned Contract Risk Assessment & Evidence Verification."""

import html
import streamlit as st

from frontend.components.risk_cards import (
    RISK_COLORS,
    clean_html,
    render_risk_finding_card,
)
from frontend.components.sidebar import (
    get_api_client,
    render_disclaimer_footer,
    render_page_header,
    render_sidebar_context,
)
from frontend.components.ui_kit import (
    render_empty_state,
    render_stitch_donut_card,
    render_stitch_kpi_card,
)
from frontend.utils.api_client import APIError


client = get_api_client()
health, docs, selected_id = render_sidebar_context(client)

render_page_header(
    title="Risk Assessment",
    subtitle="AI legal risk detection, unfavorable clause scoring, and verified evidentiary proof.",
    category="Risk Engine",
    active_doc_name=selected_id,
)

if health is None:
    st.error("Backend offline. Please start or connect to the LegalEase API server.")
    st.stop()

if not selected_id:
    render_empty_state(
        title="No Contract Selected",
        subtitle="Please select an active contract from the sidebar to inspect its risk profile.",
        icon_key="shield_check",
    )
    st.stop()

try:
    analysis = client.get_analysis(selected_id)
except APIError as exc:
    st.warning(f"Analysis data not yet available for {selected_id}: {exc.message}")
    if st.button("Go to Document Analysis to Run Pipeline", type="primary"):
        st.switch_page("pages/Document_Analysis.py")
    st.stop()

dist = analysis.get("risk_distribution", {})
overall_score = float(analysis.get("overall_risk_score") or 0.0)
overall_level = str(analysis.get("overall_risk_level", "no_notable_risk")).lower()
analysis_mode = str(analysis.get("analysis_mode") or "deterministic_fallback")
fallback_used = bool(analysis.get("fallback_used"))
gemini_status = str(analysis.get("gemini_status") or "unknown")
findings = analysis.get("risk_findings", [])

v_sum = analysis.get("verification_summary") or {}
ver_rate = float(v_sum.get("verification_rate_percent") or 0.0)
ver_count = int(v_sum.get("total_verified") or 0)
tot_aud = int(v_sum.get("total_findings") or len(findings))

# Fallback Transparency Alert
if fallback_used:
    st.markdown(
        clean_html(
            f"""
            <div style="background:#FFFBEB; border:1px solid #FDE68A; border-left:4px solid #D97706; border-radius:10px; padding:0.75rem 1rem; margin-bottom:1.15rem; font-size:0.83rem; color:#92400E;">
                <strong>Deterministic Screening Active:</strong> Analysis executed in <code>{html.escape(analysis_mode)}</code> mode
                (Provider status: <code>{html.escape(gemini_status)}</code> &mdash; {html.escape(str(analysis.get('fallback_reason') or 'Heuristic fallback'))}).
                Findings are generated from deterministic heuristics, distinct from generative LLM synthesis.
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

# ── 1. Stitch 4-Card Top Summary Strip ─────────────────────────────────────────
level_badge_map = {
    "critical": ("Critical Risk", "#FEE2E2", "#991B1B", "#DC2626"),
    "high": ("High Risk", "#FFEDD5", "#9A3412", "#EA580C"),
    "medium": ("Medium Risk", "#FEF3C7", "#92400E", "#D97706"),
    "low": ("Low Risk", "#ECFDF5", "#065F46", "#16A34A"),
    "no_notable_risk": ("No Notable Risk", "#F3F4F6", "#374151", "#6B7280"),
}
lvl_label, lvl_bg, lvl_fg, lvl_accent = level_badge_map.get(
    overall_level, ("Reviewed", "#F3F4F6", "#374151", "#6B7280")
)

s1, s2, s3, s4 = st.columns(4, gap="medium")
with s1:
    render_stitch_kpi_card(
        label="Overall Risk Score",
        value=f"{overall_score:.0f} / 100",
        icon_key="shield_alert",
        accent_color=lvl_accent,
        icon_bg=lvl_bg,
        progress_pct=int(round(overall_score)),
    )
with s2:
    render_stitch_kpi_card(
        label="Risk Classification",
        value=lvl_label,
        icon_key="alert_triangle",
        accent_color=lvl_accent,
        icon_bg=lvl_bg,
        badge_text=analysis.get("detected_contract_type", "Agreement"),
        badge_bg="#EEF2FF",
        badge_color="#4F46E5",
    )
with s3:
    is_live_ai = analysis_mode == "gemini" and not fallback_used
    render_stitch_kpi_card(
        label="Analysis Mode",
        value="AI Analysis" if is_live_ai else "Fallback Mode",
        icon_key="cpu",
        accent_color="#4F46E5" if is_live_ai else "#D97706",
        icon_bg="#EEF2FF" if is_live_ai else "#FEF3C7",
        badge_text=analysis_mode,
        badge_bg="#EEF2FF" if is_live_ai else "#FFFBEB",
        badge_color="#4F46E5" if is_live_ai else "#92400E",
        sub_text=f"status: {gemini_status}",
    )
with s4:
    render_stitch_kpi_card(
        label="Evidence Verification",
        value=f"{ver_rate:.1f}%",
        icon_key="shield_check",
        accent_color="#0D9488",
        icon_bg="#CCFBF1",
        badge_text="Verified" if ver_rate >= 75 else "Review Needed",
        badge_bg="#ECFDF5" if ver_rate >= 75 else "#FFFBEB",
        badge_color="#065F46" if ver_rate >= 75 else "#92400E",
        sub_text=f"{ver_count} of {tot_aud} audited",
    )

st.markdown("<div style='height:14px;'></div>", unsafe_allow_html=True)

# ── 2. Stitch 3-Column Analytics Row ───────────────────────────────────────────
crit_n = int(dist.get("critical", 0))
high_n = int(dist.get("high", 0))
med_n = int(dist.get("medium", 0))
low_n = int(dist.get("low", 0))
unc_n = int(dist.get("uncertain", 0))

c_dist, c_factors, c_tiers = st.columns([1.05, 1.1, 0.95], gap="medium")

with c_dist:
    donut_segments = [
        {"label": "Critical", "count": crit_n, "color": "#DC2626"},
        {"label": "High", "count": high_n, "color": "#EA580C"},
        {"label": "Medium", "count": med_n, "color": "#D97706"},
        {"label": "Low", "count": low_n, "color": "#16A34A"},
        {"label": "Uncertain", "count": unc_n, "color": "#6B7280"},
    ]
    render_stitch_donut_card(
        title="Risk Distribution",
        subtitle=f"{len(findings)} total clauses screened",
        segments=donut_segments,
        center_value=len(findings),
        center_label="FINDINGS",
        badge_text="Breakdown",
    )

with c_factors:
    scored_findings = sorted(
        [f for f in findings if f.get("risk_score") is not None],
        key=lambda x: float(x.get("risk_score") or 0.0),
        reverse=True,
    )[:5]
    factor_rows = []
    for sf in scored_findings:
        sc = float(sf.get("risk_score") or 0.0)
        lvl = str(sf.get("risk_level", "medium")).lower()
        bar_c = RISK_COLORS.get(lvl, "#4F46E5")
        lbl = html.escape((sf.get("risk_title") or sf.get("clause_id") or "Clause")[:32])
        factor_rows.append(
            f"""
            <div style="margin-bottom:0.75rem;">
                <div style="display:flex; justify-content:space-between; font-size:0.78rem; margin-bottom:0.25rem;">
                    <span style="font-weight:600; color:#111827; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">{lbl}</span>
                    <strong style="color:{bar_c}; font-variant-numeric:tabular-nums;">{sc:.0f}</strong>
                </div>
                <div style="width:100%; height:6px; background:#F3F4F6; border-radius:999px; overflow:hidden;">
                    <div style="width:{min(100, int(round(sc)))}%; height:100%; background:{bar_c}; border-radius:999px;"></div>
                </div>
            </div>
            """
        )
    if not factor_rows:
        factor_rows.append('<div style="font-size:0.82rem; color:#6B7280;">No scored risk clauses detected in this contract.</div>')

    st.markdown(
        clean_html(
            f"""
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:1.25rem 1.35rem; box-shadow:0 1px 2px rgba(17,24,39,0.04); height:100%;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:0.9rem;">
                    <div>
                        <div style="font-size:0.98rem; font-weight:700; color:#111827;">Risk Factor Breakdown</div>
                        <div style="font-size:0.78rem; color:#6B7280; margin-top:0.15rem;">Top scored provisions (Score / 100)</div>
                    </div>
                </div>
                {''.join(factor_rows)}
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

with c_tiers:
    tier_defs = [
        ("Critical", crit_n, "#DC2626", "#FEF2F2"),
        ("High", high_n, "#EA580C", "#FFF7ED"),
        ("Medium", med_n, "#D97706", "#FFFBEB"),
        ("Low", low_n, "#16A34A", "#ECFDF5"),
        ("Uncertain", unc_n, "#6B7280", "#F3F4F6"),
    ]
    tier_rows = []
    for t_name, t_cnt, t_fg, t_bg in tier_defs:
        tier_rows.append(
            f"""
            <div style="display:flex; align-items:center; justify-content:space-between; padding:0.48rem 0.7rem; background:{t_bg}; border-radius:8px; margin-bottom:0.45rem;">
                <div style="display:flex; align-items:center; gap:0.5rem;">
                    <span style="width:8px; height:8px; border-radius:50%; background:{t_fg}; display:inline-block;"></span>
                    <span style="font-size:0.82rem; font-weight:600; color:#111827;">{t_name}</span>
                </div>
                <strong style="font-size:0.85rem; color:{t_fg}; font-variant-numeric:tabular-nums;">{t_cnt}</strong>
            </div>
            """
        )

    st.markdown(
        clean_html(
            f"""
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:1.25rem 1.35rem; box-shadow:0 1px 2px rgba(17,24,39,0.04); height:100%;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:0.85rem;">
                    <div>
                        <div style="font-size:0.98rem; font-weight:700; color:#111827;">Severity Overview</div>
                        <div style="font-size:0.78rem; color:#6B7280; margin-top:0.15rem;">Count by risk tier</div>
                    </div>
                </div>
                {''.join(tier_rows)}
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)

# ── 3. Filter Bar & Itemized Risk Findings ─────────────────────────────────────
if not findings:
    st.info("No risk findings identified for this document.")
else:
    available_levels = sorted({str(f.get("risk_level", "no_notable_risk")).lower() for f in findings})
    filter_opts = ["all"] + available_levels

    f_col1, f_col2 = st.columns([1.4, 2.0])
    with f_col1:
        chosen_tier = st.selectbox(
            "Filter Findings by Severity Level",
            filter_opts,
            format_func=lambda x: "All Severity Levels" if x == "all" else x.replace("_", " ").upper(),
            key="risk_tier_filter",
        )
    with f_col2:
        risk_search = st.text_input(
            "Search findings",
            placeholder="Search clause title, wording, or suggested action...",
            key="risk_kw_search",
        )

    filtered_findings = [
        f
        for f in findings
        if (chosen_tier == "all" or str(f.get("risk_level", "")).lower() == chosen_tier)
        and (
            not risk_search.strip()
            or risk_search.strip().lower() in (
                f"{f.get('risk_title', '')} {f.get('original_clause', '')} {f.get('explanation', '')}"
            ).lower()
        )
    ]

    st.markdown(
        clean_html(
            f"""
            <div style="font-size:0.8rem; font-weight:600; color:#6B7280; margin-bottom:0.85rem;">
                Showing <strong style="color:#111827;">{len(filtered_findings)}</strong> of {len(findings)} clause risk assessments
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    for idx, finding in enumerate(filtered_findings):
        render_risk_finding_card(finding, idx)

render_disclaimer_footer()
