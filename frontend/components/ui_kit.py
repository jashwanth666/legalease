"""Shared Stitch-aligned UI components and monochrome Lucide SVG icons for LegalEase 3.0."""

import html
import math
from typing import Any
import streamlit as st

from frontend.components.risk_cards import clean_html


LUCIDE_SVG: dict[str, str] = {
    "file_stack": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 7h-3a2 2 0 0 1-2-2V2"/><path d="M21 6v6.5c0 .8-.7 1.5-1.5 1.5h-7c-.8 0-1.5-.7-1.5-1.5v-9c0-.8.7-1.5 1.5-1.5H17Z"/><path d="M7 8v8.8c0 .3.2.6.4.8.2.2.5.4.8.4H15"/><path d="M3 12v8.8c0 .3.2.6.4.8.2.2.5.4.8.4H11"/></svg>',
    "check_circle": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>',
    "clock": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "shield_alert": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="M12 8v4"/><path d="M12 16h.01"/></svg>',
    "shield_check": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg>',
    "alert_circle": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" y2="12"/><line x1="12" x2="12.01" y1="16" y2="16"/></svg>',
    "alert_triangle": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>',
    "file_text": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/></svg>',
    "upload_cloud": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242"/><path d="M12 12v9"/><path d="m16 16-4-4-4 4"/></svg>',
    "scale": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg>',
    "server": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="8" x="2" y="2" rx="2" ry="2"/><rect width="20" height="8" x="2" y="14" rx="2" ry="2"/><line x1="6" x2="6.01" y1="6" y2="6"/><line x1="6" x2="6.01" y1="18" y2="18"/></svg>',
    "database": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/></svg>',
    "cpu": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="16" height="16" x="4" y="4" rx="2"/><rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/></svg>',
    "lock": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>',
    "check_square": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="m9 15 2 2 4-4"/></svg>',
    "zap": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/></svg>',
}


def render_empty_state(title: str, subtitle: str, icon_key: str = "file_text") -> None:
    """Render a Stitch-styled empty state card with a monochrome Lucide SVG icon."""
    svg = LUCIDE_SVG.get(icon_key, LUCIDE_SVG["file_text"])
    st.markdown(
        clean_html(
            f"""
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:2.5rem 1.5rem; text-align:center; box-shadow:0 1px 2px rgba(17,24,39,0.03);">
                <div style="display:inline-flex; align-items:center; justify-content:center; width:46px; height:46px; border-radius:12px; background:#EEF2FF; color:#4F46E5; margin-bottom:0.85rem;">
                    {svg}
                </div>
                <div style="font-size:1.05rem; font-weight:700; color:#111827; margin-bottom:0.3rem;">
                    {html.escape(title)}
                </div>
                <div style="font-size:0.84rem; color:#6B7280; max-width:440px; margin:0 auto; line-height:1.5;">
                    {html.escape(subtitle)}
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


def render_stitch_kpi_card(
    label: str,
    value: str | int | float,
    icon_key: str,
    accent_color: str = "#4F46E5",
    icon_bg: str = "#EEF2FF",
    badge_text: str = "",
    badge_bg: str = "#ECFDF5",
    badge_color: str = "#065F46",
    sub_text: str = "",
    progress_pct: int | None = None,
    glow_bg: bool = False,
) -> None:
    """Render a Stitch-faithful KPI card with top label, icon badge, bold metric, and pill/progress."""
    svg = LUCIDE_SVG.get(icon_key, LUCIDE_SVG["file_text"])
    badge_html = (
        f'<span style="display:inline-flex;align-items:center;padding:2px 8px;border-radius:999px;font-size:0.72rem;font-weight:700;background:{badge_bg};color:{badge_color};">{html.escape(badge_text)}</span>'
        if badge_text
        else ""
    )
    sub_html = (
        f'<span style="font-size:0.76rem;color:#6B7280;">{html.escape(sub_text)}</span>'
        if sub_text
        else ""
    )
    progress_html = ""
    if progress_pct is not None:
        clamped = max(0, min(100, int(progress_pct)))
        progress_html = (
            f'<div style="width:100%;height:5px;background:#F3F4F6;border-radius:999px;overflow:hidden;margin-top:0.55rem;">'
            f'<div style="width:{clamped}%;height:100%;background:{accent_color};border-radius:999px;"></div>'
            f"</div>"
        )
    glow_style = (
        "background:linear-gradient(135deg, #FFFFFF 68%, rgba(220,38,38,0.06) 100%);"
        if glow_bg
        else "background:#FFFFFF;"
    )
    val_color = "#DC2626" if glow_bg else "#111827"
    card = f"""
    <div style="{glow_style} border:1px solid #E5E7EB; border-radius:14px; padding:1.15rem 1.25rem; box-shadow:0 1px 2px rgba(17,24,39,0.04); height:100%; display:flex; flex-direction:column; justify-content:space-between;">
        <div style="display:flex; align-items:center; justify-content:space-between; gap:0.5rem; margin-bottom:0.65rem;">
            <span style="font-size:0.72rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#6B7280;">
                {html.escape(label)}
            </span>
            <div style="width:32px; height:32px; border-radius:9px; background:{icon_bg}; color:{accent_color}; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
                {svg}
            </div>
        </div>
        <div style="font-size:1.75rem; font-weight:800; color:{val_color}; letter-spacing:-0.03em; line-height:1.15; margin-bottom:0.45rem;">
            {html.escape(str(value))}
        </div>
        <div style="display:flex; align-items:center; gap:0.45rem; flex-wrap:wrap;">
            {badge_html}
            {sub_html}
        </div>
        {progress_html}
    </div>
    """
    st.markdown(clean_html(card), unsafe_allow_html=True)


def render_stitch_donut_card(
    title: str,
    subtitle: str,
    segments: list[dict[str, Any]],
    center_value: int | str,
    center_label: str = "TOTAL",
    badge_text: str = "Live",
) -> None:
    """Render Stitch Portfolio Risk Distribution card with pure SVG donut chart and legend."""
    total = sum(int(s.get("count", 0)) for s in segments)
    radius = 46
    circumference = 2 * math.pi * radius
    offset = 0.0
    circles = []

    if total > 0:
        for seg in segments:
            cnt = int(seg.get("count", 0))
            if cnt <= 0:
                continue
            frac = cnt / total
            dash = frac * circumference
            gap = circumference - dash
            circles.append(
                f'<circle cx="60" cy="60" r="{radius}" fill="transparent" '
                f'stroke="{seg["color"]}" stroke-width="14" '
                f'stroke-dasharray="{dash:.2f} {gap:.2f}" '
                f'stroke-dashoffset="{-offset:.2f}" '
                f'transform="rotate(-90 60 60)" />'
            )
            offset += dash
    else:
        circles.append(
            f'<circle cx="60" cy="60" r="{radius}" fill="transparent" '
            f'stroke="#E5E7EB" stroke-width="14" />'
        )

    legend_rows = []
    for seg in segments:
        cnt = int(seg.get("count", 0))
        pct = (cnt / total * 100.0) if total > 0 else 0.0
        legend_rows.append(
            f"""
            <div style="display:grid; grid-template-columns:10px 1fr auto auto; align-items:center; gap:0.55rem; font-size:0.82rem; padding:0.22rem 0;">
                <span style="width:8px; height:8px; border-radius:50%; background:{seg['color']}; display:inline-block;"></span>
                <span style="color:#374151; font-weight:500;">{html.escape(seg['label'])}</span>
                <strong style="color:#111827; font-variant-numeric:tabular-nums;">{cnt}</strong>
                <span style="color:#6B7280; font-size:0.76rem; min-width:42px; text-align:right; font-variant-numeric:tabular-nums;">{pct:.1f}%</span>
            </div>
            """
        )

    card = f"""
    <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:1.25rem 1.35rem; box-shadow:0 1px 2px rgba(17,24,39,0.04); height:100%;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:0.75rem; margin-bottom:1rem;">
            <div>
                <div style="font-size:0.98rem; font-weight:700; color:#111827;">{html.escape(title)}</div>
                <div style="font-size:0.78rem; color:#6B7280; margin-top:0.15rem;">{html.escape(subtitle)}</div>
            </div>
            <span style="font-size:0.72rem; font-weight:700; color:#4F46E5; background:#EEF2FF; padding:0.2rem 0.6rem; border-radius:8px;">
                {html.escape(badge_text)}
            </span>
        </div>
        <div style="display:flex; align-items:center; gap:1.5rem; flex-wrap:wrap;">
            <div style="position:relative; width:132px; height:132px; flex-shrink:0;">
                <svg viewBox="0 0 120 120" width="132" height="132">
                    {''.join(circles)}
                </svg>
                <div style="position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; pointer-events:none;">
                    <span style="font-size:1.35rem; font-weight:800; color:#111827; line-height:1;">{html.escape(str(center_value))}</span>
                    <span style="font-size:0.65rem; font-weight:700; letter-spacing:0.08em; color:#6B7280; margin-top:0.2rem;">{html.escape(center_label)}</span>
                </div>
            </div>
            <div style="flex:1; min-width:170px;">
                {''.join(legend_rows)}
            </div>
        </div>
    </div>
    """
    st.markdown(clean_html(card), unsafe_allow_html=True)


def render_stitch_activity_chart(
    title: str,
    subtitle: str,
    bars: list[dict[str, Any]],
) -> None:
    """Render Stitch Contract Analysis Activity vertical bar chart from real document counts."""
    max_val = max((int(b.get("count", 0)) for b in bars), default=1) or 1
    bar_html = []
    for b in bars:
        cnt = int(b.get("count", 0))
        pct = max(10, int(round((cnt / max_val) * 100))) if cnt > 0 else 8
        is_peak = b.get("highlight", False)
        fill = "#4F46E5" if is_peak else "#E0E7FF"
        label_color = "#111827" if is_peak else "#6B7280"
        weight = "700" if is_peak else "500"
        bar_html.append(
            f"""
            <div style="flex:1; display:flex; flex-direction:column; align-items:center; gap:0.4rem;">
                <span style="font-size:0.7rem; font-weight:700; color:{'#4F46E5' if is_peak else '#6B7280'};">{cnt}</span>
                <div style="width:100%; max-width:34px; height:120px; display:flex; align-items:flex-end;">
                    <div style="width:100%; height:{pct}%; background:{fill}; border-radius:8px 8px 4px 4px; transition:height 0.2s ease;"></div>
                </div>
                <span style="font-size:0.72rem; font-weight:{weight}; color:{label_color}; white-space:nowrap;">{html.escape(str(b.get('label', '')))}</span>
            </div>
            """
        )

    card = f"""
    <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:1.25rem 1.35rem; box-shadow:0 1px 2px rgba(17,24,39,0.04); height:100%;">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:0.75rem; margin-bottom:1rem;">
            <div>
                <div style="font-size:0.98rem; font-weight:700; color:#111827;">{html.escape(title)}</div>
                <div style="font-size:0.78rem; color:#6B7280; margin-top:0.15rem;">{html.escape(subtitle)}</div>
            </div>
            <span style="font-size:0.72rem; font-weight:600; color:#374151; background:#F3F4F6; padding:0.2rem 0.6rem; border-radius:8px;">
                Recent Activity
            </span>
        </div>
        <div style="display:flex; align-items:flex-end; justify-content:space-between; gap:0.6rem; padding-top:0.4rem;">
            {''.join(bar_html)}
        </div>
    </div>
    """
    st.markdown(clean_html(card), unsafe_allow_html=True)


def render_stitch_step_indicator(steps: list[str], active_index: int = 0) -> None:
    """Render the Stitch 5-step horizontal workflow indicator."""
    items = []
    for idx, label in enumerate(steps):
        num = idx + 1
        if idx < active_index:
            circle_bg, circle_fg, border_c = "#0D9488", "#FFFFFF", "#0D9488"
            text_c, weight = "#0D9488", "700"
        elif idx == active_index:
            circle_bg, circle_fg, border_c = "#4F46E5", "#FFFFFF", "#4F46E5"
            text_c, weight = "#111827", "700"
        else:
            circle_bg, circle_fg, border_c = "#F3F4F6", "#6B7280", "#E5E7EB"
            text_c, weight = "#6B7280", "500"

        items.append(
            f"""
            <div style="display:flex; align-items:center; gap:0.55rem; flex:1; min-width:130px;">
                <span style="width:26px; height:26px; border-radius:50%; background:{circle_bg}; color:{circle_fg}; border:1px solid {border_c}; display:inline-flex; align-items:center; justify-content:center; font-size:0.76rem; font-weight:700; flex-shrink:0;">
                    {num}
                </span>
                <span style="font-size:0.8rem; font-weight:{weight}; color:{text_c}; white-space:nowrap;">
                    {html.escape(label)}
                </span>
            </div>
            """
        )

    bar = f"""
    <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:0.9rem 1.25rem; margin-bottom:1.25rem; display:flex; align-items:center; justify-content:space-between; gap:0.75rem; flex-wrap:wrap; box-shadow:0 1px 2px rgba(17,24,39,0.03);">
        {''.join(items)}
    </div>
    """
    st.markdown(clean_html(bar), unsafe_allow_html=True)
