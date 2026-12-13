"""Page 5: Semantic Benchmark Clause Comparison (FAISS Vector RAG)."""

import html
import streamlit as st

from frontend.components.clause_viewer import render_side_by_side_comparison
from frontend.components.risk_cards import clean_html
from frontend.components.sidebar import (
    get_api_client,
    render_disclaimer_footer,
    render_sidebar_context,
)
from frontend.components.ui_kit import LUCIDE_SVG, render_empty_state
from frontend.utils.api_client import APIError


client = get_api_client()
health, docs, selected_id = render_sidebar_context(client)

if health is None:
    st.error("Backend offline. Please start or connect to the LegalEase API server.")
    st.stop()

if not selected_id:
    render_empty_state(
        title="No Contract Selected",
        subtitle="Please select an active contract from the sidebar to inspect its benchmark clause comparisons.",
        icon_key="scale",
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
        <div style="background:#FFFBEB; border:1px solid #FDE68A; border-radius:12px; padding:0.7rem 1.05rem; margin-bottom:0.85rem; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:0.5rem;">
            <div style="display:flex; align-items:center; gap:0.55rem; font-size:0.81rem; color:#92400E;">
                <span style="color:#D97706; display:inline-flex;">{LUCIDE_SVG['alert_circle']}</span>
                <span><strong>Illustrative Reference Notice:</strong> {html.escape(compare_data.get('illustrative_notice', 'Reference templates are illustrative benchmarks, not universal legal standards.'))}</span>
            </div>
            <span style="font-size:0.68rem; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; color:#92400E; background:#FEF3C7; padding:0.2rem 0.6rem; border-radius:999px;">
                Benchmark Mode
            </span>
        </div>
        """
    ),
    unsafe_allow_html=True,
)

comparisons = compare_data.get("comparisons", [])

# Stitch Active Document + Clause Selector Bar
bar_doc, bar_clause, bar_btn = st.columns([1.8, 2.2, 0.9])
with bar_doc:
    st.markdown(
        clean_html(
            f"""
            <div style="display:flex; align-items:center; gap:0.65rem; background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:0.55rem 0.85rem;">
                <div style="width:32px; height:32px; border-radius:8px; background:#EEF2FF; color:#4F46E5; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
                    {LUCIDE_SVG['file_text']}
                </div>
                <div style="min-width:0;">
                    <div style="font-size:0.65rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#6B7280;">ACTIVE DOCUMENT</div>
                    <div style="font-size:0.86rem; font-weight:700; color:#111827; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">{html.escape(compare_data.get('filename', 'Contract'))}</div>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

if not comparisons:
    with bar_btn:
        if st.button("View Reports", type="primary", width="stretch", key="cmp_hdr_rep"):
            st.switch_page("pages/5_Reports.py")
    render_empty_state(
        title="No Comparative Benchmarks Found",
        subtitle="The FAISS vector retriever found no relevant reference clauses matching the categories in this document.",
        icon_key="scale",
    )
else:
    categories = ["All Categories"] + sorted({str(c.get("category") or "Other") for c in comparisons})
    f1, f2 = st.columns([1.1, 2.2])
    with f1:
        chosen_cat = st.selectbox("Category", options=categories, label_visibility="collapsed", key="cmp_cat_filter")
    with f2:
        search_q = st.text_input("Search", placeholder="Search uploaded clause, reference template, or differences...", label_visibility="collapsed", key="cmp_kw_search")

    filtered = [
        c for c in comparisons
        if (chosen_cat == "All Categories" or str(c.get("category") or "Other") == chosen_cat)
        and (
            not search_q.strip()
            or search_q.lower() in str(c.get("clause_title", "")).lower()
            or search_q.lower() in str(c.get("uploaded_clause", "")).lower()
            or search_q.lower() in str(c.get("reference_clause", "")).lower()
        )
    ]

    clause_opts = [
        f"{c.get('clause_id', idx + 1)} · {str(c.get('clause_title', 'Clause'))[:34]} ({int(round(float(c.get('similarity_score') or 0.0) * 100))}% Match)"
        for idx, c in enumerate(filtered)
    ]
    all_opt = f"All Filtered Clauses ({len(filtered)})"
    selector_opts = ([all_opt] + clause_opts) if filtered else [all_opt]

    # Default to the highest-similarity matched clause so the Stitch side-by-side view shines immediately
    default_sel_idx = 0
    if filtered:
        best_i = max(range(len(filtered)), key=lambda i: float(filtered[i].get("similarity_score") or 0.0))
        if float(filtered[best_i].get("similarity_score") or 0.0) > 0:
            default_sel_idx = best_i + 1

    with bar_clause:
        chosen_clause_opt = st.selectbox(
            "Inspect Clause",
            options=selector_opts,
            index=default_sel_idx,
            label_visibility="collapsed",
            key="cmp_single_clause",
        )
    with bar_btn:
        if st.button("Export Report", type="primary", width="stretch", key="cmp_hdr_rep"):
            st.switch_page("pages/5_Reports.py")

    if not filtered:
        st.info("No comparative clauses match your current category or search filter.")
    else:
        display_list = (
            filtered
            if chosen_clause_opt == all_opt
            else [filtered[selector_opts.index(chosen_clause_opt) - 1]]
        )

        st.markdown(
            clean_html(
                f"""
                <div style="font-size:0.78rem; font-weight:600; color:#6B7280; margin:0.25rem 0 0.85rem 0;">
                    Displaying <strong style="color:#111827;">{len(display_list)}</strong> of {len(comparisons)} comparative clauses &bull;
                    Detected Type: <strong style="color:#111827;">{html.escape(str(compare_data.get('detected_contract_type') or 'General'))}</strong>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        for idx, comp in enumerate(display_list):
            render_side_by_side_comparison(comp, idx)

render_disclaimer_footer()
