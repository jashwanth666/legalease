"""Reusable SaaS KPI stat cards, risk badges, overall risk score gauges, and finding components."""

import html
import streamlit as st


RISK_COLORS = {
    "no_notable_risk": "#748094",
    "uncertain": "#8B5CF6",
    "low": "#16A36A",
    "medium": "#E69A32",
    "high": "#E87536",
    "critical": "#DC4545",
}

RISK_BG_COLORS = {
    "no_notable_risk": "#F1F5F9",
    "uncertain": "#F5F3FF",
    "low": "#ECFDF5",
    "medium": "#FFFBEB",
    "high": "#FFF7ED",
    "critical": "#FEF2F2",
}


def clean_html(raw_html: str) -> str:
    """Strip leading whitespace on each line so Markdown parser never renders HTML as an indented code block."""
    lines = [line.strip() for line in raw_html.splitlines() if line.strip()]
    return "\n".join(lines)


_clean_html = clean_html


def risk_badge_html(level: str) -> str:
    """Return an accessible, color-coded HTML status badge with dot indicator."""
    norm = (level or "no_notable_risk").lower()
    if norm not in RISK_COLORS:
        norm = "no_notable_risk"
    label = norm.replace("_", " ").upper()
    return f'<span class="le-badge le-badge-{norm}"><span class="le-badge-dot"></span>{label}</span>'


def format_location_label(item: dict) -> str:
    """Format PDF page numbers or DOCX paragraph references safely."""
    if item.get("location_type") == "docx_paragraph" or item.get("page_number") is None:
        pidx = item.get("paragraph_index")
        return f"DOCX Para {pidx}" if pidx else "DOCX Paragraph"
    return f"Page {item.get('page_number')}"


def render_kpi_card(
    label: str,
    value: str | int | float,
    subtitle: str = "",
    accent: str = "#356AE6",
    icon: str = "📊",
    trend: str = "",
) -> None:
    """Render a polished SaaS KPI stat card with top accent bar, icon, and large metric."""
    safe_label = html.escape(str(label))
    safe_val = html.escape(str(value))
    safe_sub = html.escape(str(subtitle))
    trend_html = f"<span style='color:{accent}; font-weight:700;'>{html.escape(trend)}</span> " if trend else ""

    val_style = "font-size:1.12rem; white-space:normal; line-height:1.25;" if len(str(value)) > 12 else ""

    card_html = f"""
    <div class="le-kpi-card" style="border-top: 3px solid {accent};">
        <div class="le-kpi-header">
            <span class="le-kpi-label">{safe_label}</span>
            <div class="le-kpi-icon-wrap" style="background:{accent}15; color:{accent}; font-size:0.75rem; font-weight:700;">
                {icon}
            </div>
        </div>
        <div class="le-kpi-value" style="{val_style}">{safe_val}</div>
        <div class="le-kpi-subtitle">
            {trend_html}{safe_sub}
        </div>
    </div>
    """
    st.markdown(_clean_html(card_html), unsafe_allow_html=True)


def render_risk_score_gauge(
    score: float | int | None,
    level: str,
    limitations: str | None = None,
    mode: str | None = None,
) -> None:
    """Render a prominent hero risk score gauge with severity bands and progress meter."""
    norm_lvl = (level or "no_notable_risk").lower()
    color = RISK_COLORS.get(norm_lvl, "#748094")
    num_score = float(score) if score is not None else 0.0
    val_disp = f"{num_score:.1f}" if score is not None else "N/A"
    pct_fill = min(100.0, max(0.0, num_score))

    badge = risk_badge_html(norm_lvl)
    mode_text = f"Analyzed via: <strong>{html.escape(mode)}</strong>" if mode else ""
    lim_text = html.escape(limitations or "Transparent risk screening: 40% severity, 30% unfavorable wording, 20% missing protections, 10% ambiguity.")

    gauge_html = f"""
    <div class="le-card" style="padding:1.5rem; border:1px solid #E6EAF0; border-radius:14px; background:linear-gradient(180deg, #FFFFFF 0%, #FBFDFF 100%);">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:1rem;">
            <div>
                <div style="font-size:0.78rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#748094; margin-bottom:0.25rem;">
                    Composite Contract Risk Rating
                </div>
                <div style="display:flex; align-items:baseline; gap:0.75rem;">
                    <span style="font-size:2.8rem; font-weight:800; color:{color}; line-height:1; letter-spacing:-0.03em;">
                        {val_disp}
                    </span>
                    <span style="font-size:1.1rem; font-weight:600; color:#748094;">/ 100</span>
                    <div style="margin-left:0.5rem;">{badge}</div>
                </div>
            </div>
            <div style="text-align:right; font-size:0.8rem; color:#748094;">
                <div>{mode_text}</div>
                <div style="font-size:0.74rem; color:#94A3B8; margin-top:0.25rem;">Scale: 0 (Safe) to 100 (Critical Risk)</div>
            </div>
        </div>

        <div style="margin-top:1.25rem; background:#EDF2F7; height:12px; border-radius:999px; overflow:hidden; position:relative;">
            <div style="background:{color}; width:{pct_fill}%; height:100%; border-radius:999px; transition:width 0.6s ease;"></div>
        </div>

        <div style="display:flex; justify-content:space-between; margin-top:0.5rem; font-size:0.72rem; font-weight:600; color:#94A3B8;">
            <span style="color:#16A36A;">Low (0–29)</span>
            <span style="color:#E69A32;">Medium (30–59)</span>
            <span style="color:#E87536;">High (60–79)</span>
            <span style="color:#DC4545;">Critical (80–100)</span>
        </div>

        <div style="margin-top:1rem; padding-top:0.85rem; border-top:1px solid #F1F4F9; font-size:0.78rem; color:#748094;">
            <span style="font-weight:600; color:#172033;">Scoring Framework:</span> {lim_text}
        </div>
    </div>
    """
    st.markdown(_clean_html(gauge_html), unsafe_allow_html=True)


def render_risk_finding_card(finding: dict, index: int) -> None:
    """Render an individual risk finding matching the Stitch Risk Assessment card layout."""
    level = str(finding.get("risk_level", "no_notable_risk")).lower()
    color = RISK_COLORS.get(level, "#6B7280")
    score = finding.get("risk_score")
    clause_id = str(finding.get("clause_id") or "")
    category = str(finding.get("category") or "General")
    title = str(finding.get("risk_title") or finding.get("clause_title") or clause_id)
    loc_label = format_location_label(finding)
    verified = finding.get("verified", True)
    v_notes = finding.get("verification_notes")

    badge = risk_badge_html(level)
    if score is not None:
        score_pill = (
            f"<span style='background:{color}14; color:{color}; border:1px solid {color}35; "
            f"font-size:0.76rem; font-weight:800; padding:0.22rem 0.6rem; border-radius:999px; font-variant-numeric:tabular-nums;'>"
            f"{float(score):.0f} / 100</span>"
        )
    else:
        score_pill = "<span style='background:#F3F4F6; color:#6B7280; font-size:0.74rem; font-weight:600; padding:0.22rem 0.6rem; border-radius:999px;'>Unscored</span>"

    _chk_svg = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>'
    _warn_svg = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" y2="12"/><line x1="12" x2="12.01" y1="16" y2="16"/></svg>'
    _loc_svg = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>'
    _act_svg = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z"/></svg>'

    if verified:
        ver_pill = f'<span style="display:inline-flex; align-items:center; gap:0.3rem; background:#ECFDF5; color:#065F46; border:1px solid #A7F3D0; padding:0.2rem 0.6rem; border-radius:999px; font-size:0.72rem; font-weight:700;">{_chk_svg} Verified Citation</span>'
    elif v_notes and "location" in v_notes.lower():
        ver_pill = f'<span style="display:inline-flex; align-items:center; gap:0.3rem; background:#FFFBEB; color:#92400E; border:1px solid #FDE68A; padding:0.2rem 0.6rem; border-radius:999px; font-size:0.72rem; font-weight:700;" title="{html.escape(v_notes)}">{_warn_svg} Unverified Citation</span>'
    else:
        note_title = html.escape(v_notes) if v_notes else "Insufficient verbatim quote match"
        ver_pill = f'<span style="display:inline-flex; align-items:center; gap:0.3rem; background:#FEF2F2; color:#991B1B; border:1px solid #FECACA; padding:0.2rem 0.6rem; border-radius:999px; font-size:0.72rem; font-weight:700;" title="{note_title}">{_warn_svg} Insufficient Evidence</span>'

    notes_html = f"<div style='font-size:0.75rem; color:#D97706; margin-top:0.35rem;'><em>Audit Note: {html.escape(v_notes)}</em></div>" if (v_notes and not verified) else ""

    orig_text = str(finding.get("original_clause") or "").strip()
    orig_preview = (orig_text[:420] + "...") if len(orig_text) > 420 else orig_text
    if not orig_preview:
        orig_preview = "Original clause text unavailable."

    explanation = str(finding.get("explanation") or "No detailed explanation provided.")
    impact = str(finding.get("potential_impact") or "Potential commercial or legal exposure requires review.")
    suggested = str(finding.get("suggested_action") or "Review wording with legal counsel.")

    finding_html = f"""
    <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; box-shadow:0 1px 3px rgba(17,24,39,0.04); margin-bottom:1.1rem; overflow:hidden;">
        <div style="padding:1.25rem 1.35rem 1.05rem 1.35rem;">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:0.65rem; margin-bottom:0.35rem;">
                <div style="display:flex; align-items:center; gap:0.6rem; flex-wrap:wrap;">
                    {badge}
                    <span style="font-size:1.05rem; font-weight:700; color:#111827; letter-spacing:-0.01em;">
                        {html.escape(title)}
                    </span>
                </div>
                <div style="display:flex; align-items:center; gap:0.5rem; flex-wrap:wrap;">
                    {ver_pill}
                    {score_pill}
                </div>
            </div>
            <div style="display:flex; align-items:center; gap:0.45rem; font-size:0.76rem; color:#6B7280; margin-bottom:0.9rem;">
                <span style="color:#4F46E5; display:inline-flex;">{_loc_svg}</span>
                <span>{html.escape(loc_label)}</span>
                <span>&bull;</span>
                <span>{html.escape(category)}</span>
                <span>&bull;</span>
                <code>{html.escape(clause_id)}</code>
            </div>

            <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-left:3px solid {color}; border-radius:10px; padding:0.85rem 1rem; margin-bottom:1rem;">
                <div style="font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#6B7280; margin-bottom:0.35rem;">
                    ORIGINAL CONTRACT CLAUSE
                </div>
                <div style="font-size:0.84rem; color:#1F2937; font-style:italic; line-height:1.55;">
                    &ldquo;{html.escape(orig_preview)}&rdquo;
                </div>
            </div>

            <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:1.1rem;">
                <div>
                    <div style="font-size:0.7rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#6B7280; margin-bottom:0.3rem;">
                        RISK EXPLANATION
                    </div>
                    <div style="font-size:0.83rem; color:#374151; line-height:1.55;">
                        {html.escape(explanation)}
                        {notes_html}
                    </div>
                </div>
                <div>
                    <div style="font-size:0.7rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#6B7280; margin-bottom:0.3rem;">
                        POTENTIAL IMPACT
                    </div>
                    <div style="font-size:0.83rem; color:#374151; line-height:1.55;">
                        {html.escape(impact)}
                    </div>
                </div>
            </div>
        </div>
        <div style="background:#F9FAFB; border-top:1px solid #F3F4F6; padding:0.75rem 1.35rem; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.65rem;">
            <div style="display:flex; align-items:center; gap:0.5rem; font-size:0.82rem; color:#111827; flex:1; min-width:240px;">
                <span style="color:#4F46E5; display:inline-flex; flex-shrink:0;">{_act_svg}</span>
                <span><strong style="color:#374151;">Suggested Action:</strong> {html.escape(suggested)}</span>
            </div>
        </div>
    </div>
    """
    st.markdown(_clean_html(finding_html), unsafe_allow_html=True)

    if len(orig_text) > 420:
        with st.expander(f"Read full verbatim clause ({clause_id} • {loc_label})"):
            st.code(orig_text, language=None)
