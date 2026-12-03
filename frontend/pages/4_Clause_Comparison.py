"""Page 5: Semantic Benchmark Clause Comparison (FAISS Vector RAG)."""

import html
import streamlit as st

from frontend.components.clause_viewer import render_side_by_side_comparison
from frontend.components.risk_cards import clean_html
from frontend.components.sidebar import (
    get_api_client,
    render_disclaimer_footer,
    render_page_header,
    render_sidebar_context,
)
from frontend.components.ui_kit import LUCIDE_SVG, render_empty_state
from frontend.utils.api_client import APIError


client = get_api_client()
health, docs, selected_id = render_sidebar_context(client)

render_page_header(
    title="Clause Comparison",
    subtitle="Semantic alignment benchmarking: uploaded contract provisions compared against FAISS standard reference templates.",
    category="Benchmark RAG",
    active_doc_name=selected_id,
)

if health is None:
    st.error("Backend offline. Please start or connect to the LegalEase API server.")
    st.stop()

if not selected_id:
    st.markdown(
        clean_html(
            """
            <div class="le-card" style="text-align:center; padding:2.25rem;">
                <div style="display:inline-flex; align-items:center; justify-content:center; width:44px; height:44px; border-radius:12px; background:#EEF2FF; color:#4F46E5; margin-bottom:0.75rem;">
                    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg>
                </div>
                <div style="font-size:1.1rem; font-weight:700; color:#111827;">No Contract Selected</div>
                <div style="font-size:0.84rem; color:#748094; max-width:400px; margin:0.25rem auto 1rem auto;">
                    Please select a contract from the sidebar to inspect its benchmark clause comparisons.
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
    st.stop()

try:
    compare_data = client.get_comparisons(selected_id)
except APIError as exc:
    st.warning(f"Comparison data unavailable: {exc.message}")
    if st.button("Go to Document Analysis to Run Pipeline", type="primary"):
        st.switch_page("pages/Document_Analysis.py")
    st.stop()

# Stitch Illustrative Reference Notice Banner
st.markdown(
    clean_html(
        f"""
        <div style="background:#FFFBEB; border:1px solid #FDE68A; border-radius:12px; padding:0.75rem 1.1rem; margin-bottom:1rem; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:0.5rem;">
            <div style="display:flex; align-items:center; gap:0.6rem; font-size:0.82rem; color:#92400E;">
                <span style="color:#D97706; display:inline-flex;">{LUCIDE_SVG['alert_circle']}</span>
                <span><strong>Illustrative Reference Notice:</strong> {html.escape(compare_data.get('illustrative_notice', 'Reference templates are illustrative benchmarks, not universal legal standards.'))}</span>
            </div>
            <span style="font-size:0.7rem; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; color:#92400E; background:#FEF3C7; padding:0.2rem 0.6rem; border-radius:999px;">
                Benchmark Mode
            </span>
        </div>
        <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:0.85rem 1.15rem; margin-bottom:1rem; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
            <div>
                <span style="font-size:0.7rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#4F46E5;">Active Document</span>
                <div style="font-size:1.02rem; font-weight:700; color:#111827;">{html.escape(compare_data.get('filename', 'Contract'))}</div>
            </div>
            <div style="font-size:0.82rem; color:#6B7280;">
                Detected Type: <strong style="color:#111827;">{html.escape(compare_data.get('detected_contract_type', 'General'))}</strong> &bull;
                Compared Clauses: <strong style="color:#111827;">{compare_data.get('count', 0)}</strong>
            </div>
        </div>
        """
    ),
    unsafe_allow_html=True,
)

comparisons = compare_data.get("comparisons", [])
if not comparisons:
    render_empty_state(
        title="No Comparative Benchmarks Found",
        subtitle="The FAISS vector retriever found no relevant reference clauses matching the categories in this document.",
        icon_key="scale",
    )
else:
    categories = sorted({c.get("category", "Other") for c in comparisons})
    filter_col1, filter_col2, filter_col3 = st.columns([1.2, 1.3, 1.3])
    with filter_col1:
        selected_cats = st.multiselect("Filter by Clause Category", categories, default=categories)
    with filter_col2:
        search_q = st.text_input("Filter Comparison Text or Keywords", "")
    filtered = [
        c for c in comparisons
        if c.get("category") in selected_cats
        and (
            not search_q.strip()
            or search_q.lower() in c.get("clause_title", "").lower()
            or search_q.lower() in c.get("uploaded_clause", "").lower()
            or search_q.lower() in c.get("reference_clause", "").lower()
        )
    ]
    with filter_col3:
        clause_opts = ["All Filtered Clauses"] + [
            f"{c.get('clause_id', idx+1)} · {c.get('clause_title', 'Clause')[:36]}"
            for idx, c in enumerate(filtered)
        ]
        chosen_clause_opt = st.selectbox("Inspect Clause", options=clause_opts, key="cmp_single_clause")

    display_list = (
        filtered
        if chosen_clause_opt == "All Filtered Clauses"
        else [filtered[clause_opts.index(chosen_clause_opt) - 1]]
    )

    st.markdown(
        clean_html(
            f"""
            <div style="font-size:0.8rem; font-weight:600; color:#6B7280; margin:0.5rem 0 1.1rem 0;">
                Displaying <strong style="color:#111827;">{len(display_list)}</strong> of {len(comparisons)} comparative clauses
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    for idx, comp in enumerate(display_list):
        render_side_by_side_comparison(comp, idx)

render_disclaimer_footer()
