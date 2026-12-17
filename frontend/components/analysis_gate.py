"""Shared "analysis not ready yet" view for pages that need finished analysis results."""

import html

import streamlit as st

from frontend.components.risk_cards import clean_html
from frontend.components.ui_kit import LUCIDE_SVG
from frontend.utils.api_client import APIError

_STAGE_LABELS = {
    "queued": "Waiting to start",
    "processing": "Analysis in progress",
}
_DONE_STATES = {"analyzed", "partially_analyzed"}


def _card(accent: str, icon_bg: str, icon_fg: str, icon_key: str, eyebrow: str, title: str, body: str, right: str = "") -> str:
    svg = LUCIDE_SVG.get(icon_key, LUCIDE_SVG["file_text"])
    return clean_html(
        f"""
        <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-left:4px solid {accent}; border-radius:14px; padding:1.25rem 1.4rem; margin:0.4rem 0 0.9rem 0; box-shadow:0 1px 2px rgba(17,24,39,0.04);">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:1rem; flex-wrap:wrap;">
                <div style="display:flex; align-items:center; gap:0.9rem;">
                    <div style="display:inline-flex; align-items:center; justify-content:center; width:44px; height:44px; border-radius:12px; background:{icon_bg}; color:{icon_fg};">{svg}</div>
                    <div>
                        <div style="font-size:0.7rem; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; color:{accent};">{html.escape(eyebrow)}</div>
                        <div style="font-size:1.12rem; font-weight:800; color:#111827; margin-top:0.1rem;">{html.escape(title)}</div>
                        <div style="font-size:0.82rem; color:#6B7280; margin-top:0.15rem;">{body}</div>
                    </div>
                </div>
                {right}
            </div>
        </div>
        """
    )


def _go_to_analysis(label: str, key: str) -> None:
    if st.button(label, type="primary", key=key):
        st.switch_page("pages/Document_Analysis.py")


def _progress_view(client, document_id: str, page_title: str) -> None:
    """Live progress. Refreshes itself every few seconds and reloads the page when the analysis ends."""
    try:
        info = client.get_status(document_id)
    except APIError as exc:
        st.warning(f"Could not read the analysis status: {exc.message}")
        return

    state = str(info.get("processing_status") or "processing")
    if state in _DONE_STATES or state == "failed":
        st.rerun()

    stage_label = str(info.get("stage_label") or info.get("stage") or _STAGE_LABELS.get(state, "Analysis in progress"))
    pct = max(3, min(100, int(float(info.get("progress_percent") or 0))))
    done = info.get("completed_stages") or []
    pending = info.get("pending_stages") or []

    st.markdown(
        _card(
            "#4F46E5", "#EEF2FF", "#4F46E5", "clock",
            "Analysis in progress",
            f"{page_title} will appear as soon as this finishes",
            f"Currently: <strong>{html.escape(stage_label)}</strong>. You can stay on this page, it updates by itself.",
            right=f'<div style="font-size:1.6rem; font-weight:800; color:#4F46E5;">{pct}%</div>',
        ),
        unsafe_allow_html=True,
    )
    st.progress(pct / 100.0)
    st.caption(f"{len(done)} of {len(done) + len(pending)} stages complete" if (done or pending) else "Starting the pipeline...")


def render_analysis_gate(client, document_id: str, page_title: str, icon_key: str, error: APIError | None = None) -> None:
    """Explain why results are missing and what to do. Always stops the page script."""
    try:
        info = client.get_status(document_id)
    except APIError:
        info = {}
    state = str(info.get("processing_status") or "").lower()

    if state in _DONE_STATES:
        st.rerun()  # results became available between the two calls

    if state in {"queued", "processing"}:
        st.fragment(run_every=3)(_progress_view)(client, document_id, page_title)
        st.stop()

    if state == "failed":
        detail = html.escape(str(info.get("last_error") or "The analysis stopped before it finished."))
        st.markdown(
            _card("#DC2626", "#FEF2F2", "#DC2626", "alert_triangle", "Analysis failed", "This contract could not be analysed", detail),
            unsafe_allow_html=True,
        )
        _go_to_analysis("Retry on Document Analysis", f"gate_retry_{page_title}")
        st.stop()

    message = html.escape(error.message) if error else "This contract has not been analysed yet."
    st.markdown(
        _card("#D97706", "#FFFBEB", "#D97706", icon_key, "Not analysed yet", f"Run the analysis to see {page_title}", message),
        unsafe_allow_html=True,
    )
    _go_to_analysis("Go to Document Analysis", f"gate_start_{page_title}")
    st.stop()
