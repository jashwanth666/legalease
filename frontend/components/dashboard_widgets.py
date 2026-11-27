"""Reusable enterprise Command Center widgets for LegalEase Executive Dashboard."""

import html
import streamlit as st

from frontend.components.risk_cards import clean_html


# Monochrome Lucide SVG icons (16px-18px, stroke-width 1.8)
LUCIDE_ICONS = {
    "file_stack": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 7h-3a2 2 0 0 1-2-2V2"/><path d="M21 6v6.5c0 .8-.7 1.5-1.5 1.5h-7c-.8 0-1.5-.7-1.5-1.5v-9c0-.8.7-1.5 1.5-1.5H17Z"/><path d="M7 8v8.8c0 .3.2.6.4.8.2.2.5.4.8.4H15"/><path d="M3 12v8.8c0 .3.2.6.4.8.2.2.5.4.8.4H11"/></svg>',
    "check_circle": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>',
    "shield_alert": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="M12 8v4"/><path d="M12 16h.01"/></svg>',
    "clock": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "gauge": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg>',
    "activity": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/></svg>',
    "alert_triangle": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>',
    "file_text": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/></svg>',
    "upload": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/></svg>',
}


COMMAND_CENTER_CSS = """
<style>
.le-cc-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 1rem;
    padding-bottom: 0.9rem;
    margin-bottom: 1rem;
    border-bottom: 1px solid #E2E8F0;
}

.le-cc-breadcrumb {
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #718096;
    margin-bottom: 0.2rem;
}

.le-cc-breadcrumb span {
    color: #356AE6;
}

.le-cc-title {
    margin: 0;
    font-size: 1.45rem;
    font-weight: 800;
    color: #101B35;
    letter-spacing: -0.025em;
    line-height: 1.15;
}

.le-cc-subtitle {
    margin: 0.2rem 0 0 0;
    font-size: 0.84rem;
    color: #718096;
}

.le-cc-status-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.74rem;
    font-weight: 600;
    color: #172033;
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 999px;
    padding: 0.28rem 0.75rem;
}

.le-cc-status-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #16A36A;
}

/* Metric Grid */
.le-metric-tile {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 0.9rem 1rem;
    height: 100%;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

.le-metric-tile:hover {
    border-color: #CBD5E1;
    box-shadow: 0 2px 8px rgba(16, 27, 53, 0.04);
}

.le-metric-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.45rem;
}

.le-metric-label {
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #718096;
}

.le-metric-icon {
    color: #64748B;
    display: inline-flex;
    align-items: center;
}

.le-metric-val {
    font-size: 1.55rem;
    font-weight: 800;
    color: #101B35;
    letter-spacing: -0.025em;
    line-height: 1.15;
    white-space: nowrap;
}

.le-metric-sub {
    margin-top: 0.3rem;
    font-size: 0.75rem;
    color: #718096;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

/* Panels */
.le-panel {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 1.1rem 1.2rem;
    margin-bottom: 0.85rem;
}

.le-panel-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.85rem;
}

.le-panel-title,
h3.le-panel-title {
    font-size: 0.95rem !important;
    font-weight: 700 !important;
    color: #101B35 !important;
    margin: 0 !important;
    line-height: 1.25 !important;
}

.le-panel-meta {
    font-size: 0.74rem;
    font-weight: 600;
    color: #718096;
}

/* Stacked Risk Composition Bar */
.le-stacked-bar {
    display: flex;
    height: 10px;
    width: 100%;
    border-radius: 999px;
    overflow: hidden;
    background: #F1F5F9;
    margin-bottom: 1rem;
}

.le-risk-row {
    display: grid;
    grid-template-columns: 105px 1fr 78px;
    align-items: center;
    gap: 0.65rem;
    margin-bottom: 0.55rem;
    font-size: 0.8rem;
}

.le-risk-row-label {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    font-weight: 600;
    color: #172033;
}

.le-risk-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
}

.le-risk-track {
    height: 8px;
    background: #F1F5F9;
    border-radius: 999px;
    overflow: hidden;
}

.le-risk-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.35s ease;
}

.le-risk-val {
    text-align: right;
    font-weight: 600;
    color: #172033;
    font-variant-numeric: tabular-nums;
}

.le-risk-pct {
    color: #718096;
    font-weight: 500;
    font-size: 0.74rem;
}

/* Summary & Activity Rows */
.le-summary-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 0.6rem;
    margin-bottom: 0.9rem;
}

.le-summary-item {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 0.6rem 0.75rem;
}

.le-summary-item-label {
    font-size: 0.71rem;
    font-weight: 600;
    color: #718096;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

.le-summary-item-val {
    font-size: 1.05rem;
    font-weight: 700;
    color: #101B35;
    margin-top: 0.15rem;
}

.le-activity-list {
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
}

.le-activity-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.75rem;
    padding: 0.45rem 0;
    border-top: 1px solid #F1F5F9;
    font-size: 0.78rem;
}

.le-activity-main {
    color: #172033;
    font-weight: 500;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.le-activity-time {
    color: #718096;
    font-size: 0.72rem;
    white-space: nowrap;
}

/* Contracts Data Grid */
.le-grid-wrap {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    overflow-x: auto;
    margin-bottom: 0.85rem;
}

.le-data-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.82rem;
    min-width: 780px;
}

.le-data-table th {
    text-align: left;
    padding: 0.68rem 0.85rem;
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #718096;
    background: #F8FAFC;
    border-bottom: 1px solid #E2E8F0;
    white-space: nowrap;
}

.le-data-table td {
    padding: 0.72rem 0.85rem;
    border-bottom: 1px solid #F1F5F9;
    color: #172033;
    vertical-align: middle;
}

.le-data-table tbody tr {
    transition: background-color 0.14s ease;
}

.le-data-table tbody tr:hover {
    background: #F8FAFC;
}

.le-data-table tbody tr.le-row-active {
    background: #EFF6FF;
}

.le-cell-filename {
    max-width: 240px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-weight: 600;
    color: #101B35;
}

.le-cell-id {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.76rem;
    color: #475569;
}

.le-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    padding: 0.16rem 0.52rem;
    border-radius: 999px;
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    white-space: nowrap;
}

@media (max-width: 768px) {
    .le-summary-grid {
        grid-template-columns: 1fr;
    }
    .le-risk-row {
        grid-template-columns: 90px 1fr 70px;
    }
}
</style>
"""


def render_metric_tile(label: str, value: str | int, subtitle: str, icon_key: str, accent: str = "#101B35") -> None:
    """Render a compact, information-dense enterprise metric tile."""
    icon_svg = LUCIDE_ICONS.get(icon_key, "")
    tile_html = f"""
    <div class="le-metric-tile">
        <div class="le-metric-top">
            <span class="le-metric-label">{html.escape(label)}</span>
            <span class="le-metric-icon">{icon_svg}</span>
        </div>
        <div class="le-metric-val" style="color:{accent};">{html.escape(str(value))}</div>
        <div class="le-metric-sub" title="{html.escape(subtitle)}">{html.escape(subtitle)}</div>
    </div>
    """
    st.markdown(clean_html(tile_html), unsafe_allow_html=True)


def render_portfolio_risk_panel(
    counts: dict[str, int],
    analyzed_count: int,
) -> None:
    """Render horizontal severity breakdown with stacked bar, counts, percentages, and tooltips."""
    tiers = [
        ("Critical", "critical", "#DC4545"),
        ("High", "high", "#E87536"),
        ("Medium", "medium", "#E69A32"),
        ("Low", "low", "#16A36A"),
        ("Uncertain", "uncertain", "#8B5CF6"),
        ("Routine", "no_notable_risk", "#64748B"),
    ]
    total_clauses = sum(counts.get(key, 0) for _, key, _ in tiers)

    if analyzed_count == 0 or total_clauses == 0:
        empty_html = """
        <div class="le-panel">
            <div class="le-panel-head">
                <h3 class="le-panel-title">Portfolio Risk Intelligence</h3>
                <span class="le-panel-meta">0 clauses analyzed</span>
            </div>
            <div style="padding:1.5rem 0.5rem; text-align:center; color:#718096; font-size:0.84rem;">
                Analyze an uploaded contract to populate clause-level severity distribution.
            </div>
        </div>
        """
        st.markdown(clean_html(empty_html), unsafe_allow_html=True)
        return

    segments_html = []
    rows_html = []
    for label, key, color in tiers:
        val = int(counts.get(key, 0))
        pct = (val / total_clauses) * 100.0 if total_clauses > 0 else 0.0
        if val > 0:
            segments_html.append(
                f'<div style="width:{pct:.2f}%; background:{color};" title="{label}: {val} clauses ({pct:.1f}%)"></div>'
            )
        rows_html.append(
            f"""
            <div class="le-risk-row" title="{label}: {val} clauses ({pct:.1f}%)">
                <div class="le-risk-row-label">
                    <span class="le-risk-dot" style="background:{color};"></span>
                    <span>{label}</span>
                </div>
                <div class="le-risk-track">
                    <div class="le-risk-fill" style="width:{pct:.1f}%; background:{color};"></div>
                </div>
                <div class="le-risk-val">{val} <span class="le-risk-pct">({pct:.0f}%)</span></div>
            </div>
            """
        )

    panel_html = f"""
    <div class="le-panel">
        <div class="le-panel-head">
            <h3 class="le-panel-title">Portfolio Risk Intelligence</h3>
            <span class="le-panel-meta">{total_clauses} total clauses</span>
        </div>
        <div class="le-stacked-bar">{''.join(segments_html)}</div>
        {''.join(rows_html)}
    </div>
    """
    st.markdown(clean_html(panel_html), unsafe_allow_html=True)


def render_intelligence_summary_panel(
    high_risk_contracts: int,
    fallback_contracts: int,
    alert_contracts: int,
    verified_rate_avg: float | None,
    recent_docs: list[dict],
) -> None:
    """Render Contract Intelligence Summary and real-timestamp Recent Activity feed."""
    ver_disp = f"{verified_rate_avg:.1f}%" if verified_rate_avg is not None else "—"
    activity_rows = []
    for d in recent_docs[:4]:
        status = d.get("processing_status", "uploaded")
        action_verb = {
            "analyzed": "Analysis completed",
            "processing": "Analysis running",
            "partially_analyzed": "Partial analysis",
            "failed": "Analysis failed",
        }.get(status, "Contract uploaded")
        raw_ts = str(d.get("upload_date", ""))[:16].replace("T", " ")
        fname = html.escape(d.get("filename", d.get("document_id", "")))
        doc_id = html.escape(d.get("document_id", ""))
        activity_rows.append(
            f"""
            <div class="le-activity-row">
                <div class="le-activity-main" title="{fname} ({doc_id})">
                    <strong>{action_verb}:</strong> {fname}
                </div>
                <div class="le-activity-time">{html.escape(raw_ts or doc_id)}</div>
            </div>
            """
        )

    activity_html = (
        f'<div class="le-activity-list">{"".join(activity_rows)}</div>'
        if activity_rows
        else '<div style="font-size:0.8rem; color:#718096; padding-top:0.25rem;">No recent document activity recorded.</div>'
    )

    panel_html = f"""
    <div class="le-panel">
        <div class="le-panel-head">
            <h3 class="le-panel-title">Contract Intelligence Summary</h3>
            <span class="le-panel-meta">Portfolio signals</span>
        </div>
        <div class="le-summary-grid">
            <div class="le-summary-item">
                <div class="le-summary-item-label">High-Risk Contracts</div>
                <div class="le-summary-item-val" style="color:{'#DC4545' if high_risk_contracts > 0 else '#101B35'};">{high_risk_contracts}</div>
            </div>
            <div class="le-summary-item">
                <div class="le-summary-item-label">Avg Evidence Grounded</div>
                <div class="le-summary-item-val">{ver_disp}</div>
            </div>
            <div class="le-summary-item">
                <div class="le-summary-item-label">Heuristic Fallback</div>
                <div class="le-summary-item-val">{fallback_contracts}</div>
            </div>
            <div class="le-summary-item">
                <div class="le-summary-item-label">OCR / Error Alerts</div>
                <div class="le-summary-item-val" style="color:{'#D97706' if alert_contracts > 0 else '#16A36A'};">{alert_contracts}</div>
            </div>
        </div>
        <div style="font-size:0.72rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#718096; margin-bottom:0.35rem;">
            Recent Activity
        </div>
        {activity_html}
    </div>
    """
    st.markdown(clean_html(panel_html), unsafe_allow_html=True)


def _status_badge_html(status: str) -> str:
    norm = (status or "uploaded").lower()
    palette = {
        "analyzed": ("#ECFDF5", "#065F46", "#A7F3D0"),
        "processing": ("#EFF6FF", "#1E40AF", "#BFDBFE"),
        "partially_analyzed": ("#FFFBEB", "#92400E", "#FDE68A"),
        "failed": ("#FEF2F2", "#991B1B", "#FECACA"),
        "uploaded": ("#F1F5F9", "#475569", "#CBD5E1"),
    }
    bg, fg, bd = palette.get(norm, ("#F1F5F9", "#475569", "#CBD5E1"))
    label = norm.replace("_", " ").upper()
    return f'<span class="le-pill" style="background:{bg}; color:{fg}; border:1px solid {bd};">{html.escape(label)}</span>'


def _risk_cell_html(score: float | None, level: str | None) -> str:
    if score is None or not level:
        return '<span style="color:#94A3B8;">—</span>'
    norm = level.lower()
    palette = {
        "critical": ("#FEF2F2", "#DC4545"),
        "high": ("#FFF7ED", "#E87536"),
        "medium": ("#FFFBEB", "#D97706"),
        "low": ("#ECFDF5", "#16A36A"),
    }
    bg, fg = palette.get(norm, ("#F1F5F9", "#64748B"))
    return (
        f'<span class="le-pill" style="background:{bg}; color:{fg};">'
        f'{score:.1f}/100 &bull; {html.escape(norm.upper())}</span>'
    )


def render_contracts_data_grid(docs: list[dict], selected_id: str | None) -> None:
    """Render professional enterprise contract table with status badges, risk pills, and tooltips."""
    if not docs:
        empty_html = """
        <div class="le-panel" style="text-align:center; padding:2rem;">
            <div style="font-size:0.95rem; font-weight:700; color:#101B35;">No Matching Contracts</div>
            <div style="font-size:0.82rem; color:#718096; margin-top:0.25rem;">
                Adjust your search or status filter, or upload a new contract to get started.
            </div>
        </div>
        """
        st.markdown(clean_html(empty_html), unsafe_allow_html=True)
        return

    rows_html = []
    for d in docs:
        doc_id = d["document_id"]
        fname = d.get("filename", "")
        ftype = (d.get("file_type") or "").upper()
        pages = f"{d.get('page_count', 0)} pp" if d.get("file_type") == "pdf" else "DOCX"
        status_html = _status_badge_html(d.get("processing_status", "uploaded"))
        mode = d.get("analysis_mode") or "Pending"
        risk_html = _risk_cell_html(d.get("overall_risk_score"), d.get("overall_risk_level"))
        row_cls = "le-row-active" if doc_id == selected_id else ""

        rows_html.append(
            f"""
            <tr class="{row_cls}">
                <td class="le-cell-id">{html.escape(doc_id)}</td>
                <td><div class="le-cell-filename" title="{html.escape(fname)}">{html.escape(fname)}</div></td>
                <td>{html.escape(ftype)}</td>
                <td>{html.escape(pages)}</td>
                <td>{status_html}</td>
                <td><code>{html.escape(mode)}</code></td>
                <td>{risk_html}</td>
            </tr>
            """
        )

    table_html = f"""
    <div class="le-grid-wrap">
        <table class="le-data-table">
            <thead>
                <tr>
                    <th>Document ID</th>
                    <th>Contract Name</th>
                    <th>Format</th>
                    <th>Pages</th>
                    <th>Analysis Status</th>
                    <th>AI Analysis Mode</th>
                    <th>Risk Score</th>
                </tr>
            </thead>
            <tbody>
                {''.join(rows_html)}
            </tbody>
        </table>
    </div>
    """
    st.markdown(clean_html(table_html), unsafe_allow_html=True)
