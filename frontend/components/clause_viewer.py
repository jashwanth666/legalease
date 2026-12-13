"""Clause inspection viewer and enterprise side-by-side RAG benchmark comparison components."""

import html
import streamlit as st


def _clean_html(raw_html: str) -> str:
    """Strip leading whitespace on each line so Markdown parser never renders HTML as an indented code block."""
    lines = [line.strip() for line in raw_html.splitlines() if line.strip()]
    return "\n".join(lines)


def _loc_text(item: dict) -> str:
    """Safely format location for PDF or DOCX."""
    if item.get("location_type") == "docx_paragraph" or item.get("page_number") is None:
        pidx = item.get("paragraph_index")
        return f"DOCX Para {pidx}" if pidx else "DOCX Paragraph"
    return f"Page {item.get('page_number')}"


def render_clause_viewer(clauses: list[dict]) -> None:
    """Display modern filterable search bar and interactive cards for extracted legal clauses."""
    if not clauses:
        st.info("No extracted clauses available for this document.")
        return

    categories = sorted({c.get("category", "Other") for c in clauses})

    filter_col1, filter_col2 = st.columns([1, 2])
    with filter_col1:
        chosen_cats = st.multiselect("Filter by Clause Category", categories, default=categories)
    with filter_col2:
        search_q = st.text_input("🔍 Search within Clause Text, Headings, or IDs", "")

    filtered = [
        c
        for c in clauses
        if c.get("category") in chosen_cats
        and (
            not search_q.strip()
            or search_q.lower() in c.get("title", "").lower()
            or search_q.lower() in c.get("original_text", "").lower()
            or search_q.lower() in c.get("clause_id", "").lower()
        )
    ]

    count_html = f"""
    <div style="font-size:0.8rem; font-weight:600; color:#748094; margin:0.5rem 0 1rem 0;">
        Displaying <span style="color:#101B35; font-weight:700;">{len(filtered)}</span> of {len(clauses)} classified clauses
    </div>
    """
    st.markdown(_clean_html(count_html), unsafe_allow_html=True)

    for idx, cl in enumerate(filtered):
        source = cl.get("classification_source", "deterministic_fallback")
        conf = cl.get("confidence")
        conf_txt = f"{int(round(conf * 100))}%" if isinstance(conf, (int, float)) else "N/A"
        loc_txt = _loc_text(cl)
        is_uncertain = cl.get("segmentation_uncertain", False)

        seg_badge = (
            '<span style="background:#FFF7ED; color:#9A3412; border:1px solid #FED7AA; padding:0.15rem 0.5rem; border-radius:999px; font-size:0.72rem; font-weight:600;">⚠️ Uncertain Split</span>'
            if is_uncertain
            else '<span style="background:#ECFDF5; color:#065F46; border:1px solid #A7F3D0; padding:0.15rem 0.5rem; border-radius:999px; font-size:0.72rem; font-weight:600;">✓ Clean Segment</span>'
        )

        header_label = f"{cl.get('clause_id', 'CL')} • {cl.get('title', 'Untitled')} [{cl.get('category')} • {loc_txt}]"

        with st.expander(header_label, expanded=(idx < 2)):
            header_card_html = f"""
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem; background:#F8FAFC; border:1px solid #E6EAF0; border-radius:8px; padding:0.5rem 0.75rem; margin-bottom:0.75rem;">
                <div style="font-size:0.8rem; color:#172033;">
                    <strong>Category:</strong> <span style="color:#356AE6; font-weight:600;">{html.escape(str(cl.get('category', 'Other')))}</span> &bull;
                    <strong>Classification:</strong> <code>{html.escape(source)}</code> (Confidence {conf_txt})
                </div>
                <div>{seg_badge}</div>
            </div>
            """
            st.markdown(_clean_html(header_card_html), unsafe_allow_html=True)

            if cl.get("description"):
                st.markdown(f"**Clause Synopsis:** {cl['description']}")

            loc_card_html = f"""
            <div style="font-size:0.75rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#748094; margin-top:0.75rem; margin-bottom:0.25rem;">
                Verbatim Contract Text ({loc_txt})
            </div>
            """
            st.markdown(_clean_html(loc_card_html), unsafe_allow_html=True)
            st.code(cl.get("original_text", ""), language=None)


def render_side_by_side_comparison(comp: dict, idx: int) -> None:
    """Render Stitch-aligned two-column Uploaded Clause vs. Retrieved Reference Benchmark workspace."""
    cid = str(comp.get("clause_id") or f"CL-{idx + 1}")
    title = str(comp.get("clause_title") or cid)
    cat = str(comp.get("category") or "Other")
    loc_txt = _loc_text(comp)
    sim = comp.get("similarity_score")
    sim_pct = f"{int(round(float(sim) * 100))}%" if isinstance(sim, (int, float)) else "N/A"

    is_insufficient = comp.get("insufficient_evidence", False)
    v_notes = comp.get("verification_notes")
    _chk_svg = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>'
    _warn_svg = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" y2="12"/><line x1="12" x2="12.01" y1="16" y2="16"/></svg>'

    if is_insufficient or (not comp.get("verified", True) and not v_notes):
        badge_html = f'<span style="display:inline-flex; align-items:center; gap:0.3rem; background:#FEF2F2; color:#991B1B; border:1px solid #FECACA; padding:0.2rem 0.6rem; border-radius:999px; font-size:0.72rem; font-weight:700;">{_warn_svg} Insufficient Evidence</span>'
    elif comp.get("verified", True):
        badge_html = f'<span style="display:inline-flex; align-items:center; gap:0.3rem; background:#ECFDF5; color:#065F46; border:1px solid #A7F3D0; padding:0.2rem 0.6rem; border-radius:999px; font-size:0.72rem; font-weight:700;">{_chk_svg} Verified Grounded</span>'
    else:
        badge_html = f'<span style="display:inline-flex; align-items:center; gap:0.3rem; background:#FFFBEB; color:#92400E; border:1px solid #FDE68A; padding:0.2rem 0.6rem; border-radius:999px; font-size:0.72rem; font-weight:700;" title="{html.escape(v_notes or "")}">{_warn_svg} Unverified Citation</span>'

    uploaded_text = str(comp.get("uploaded_clause") or "").strip() or "No uploaded clause text available."
    word_count = len(uploaded_text.split())
    ref_source = str(comp.get("reference_source") or "standard_template")
    ref_text = str(comp.get("reference_clause") or "").strip() or "No illustrative reference clause met the minimum similarity threshold."
    diffs = comp.get("differences") or []
    implications = comp.get("potential_implications")
    recommendation = comp.get("recommendation")

    diff_items_html = "".join(
        f"""
        <div style="background:#F8FAFC; border:1px solid #E5E7EB; border-left:3px solid #6366F1; border-radius:8px; padding:0.6rem 0.85rem; font-size:0.81rem; color:#374151; line-height:1.45; margin-bottom:0.45rem;">
            {html.escape(str(d))}
        </div>
        """
        for d in diffs
    )
    diffs_section = (
        f"""
        <div style="margin-top:0.9rem;">
            <div style="font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#6B7280; margin-bottom:0.45rem;">
                KEY DIFFERENCES
            </div>
            {diff_items_html}
        </div>
        """
        if diffs
        else ""
    )

    imp_section = (
        f"""
        <div style="margin-top:0.85rem; background:#FFFBEB; border:1px solid #FDE68A; border-radius:10px; padding:0.75rem 0.95rem;">
            <div style="font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#92400E; margin-bottom:0.25rem;">
                POTENTIAL IMPLICATIONS
            </div>
            <div style="font-size:0.82rem; color:#78350F; line-height:1.5;">
                {html.escape(str(implications))}
            </div>
        </div>
        """
        if implications
        else ""
    )

    rec_section = (
        f"""
        <div style="margin-top:0.75rem; background:#F0FDFA; border:1px solid #99F6E4; border-radius:10px; padding:0.75rem 0.95rem;">
            <div style="font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#0F766E; margin-bottom:0.25rem;">
                RECOMMENDATIONS
            </div>
            <div style="font-size:0.82rem; color:#115E59; line-height:1.5;">
                {html.escape(str(recommendation))}
            </div>
        </div>
        """
        if recommendation
        else ""
    )

    left_col, right_col = st.columns(2, gap="medium")
    with left_col:
        st.markdown(
            _clean_html(
                f"""
                <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-top:3px solid #4F46E5; border-radius:14px; padding:1.25rem 1.35rem; box-shadow:0 1px 3px rgba(17,24,39,0.04); margin-bottom:1rem;">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem; padding-bottom:0.85rem; border-bottom:1px solid #F3F4F6; margin-bottom:0.85rem;">
                        <div style="display:flex; align-items:center; gap:0.45rem;">
                            <span style="width:8px; height:8px; border-radius:50%; background:#4F46E5; display:inline-block;"></span>
                            <span style="font-size:0.95rem; font-weight:700; color:#111827;">Uploaded Contract Clause</span>
                        </div>
                        <span style="background:#EEF2FF; color:#4F46E5; font-size:0.72rem; font-weight:700; padding:0.2rem 0.6rem; border-radius:8px;">
                            {html.escape(loc_txt)}
                        </span>
                    </div>
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem; margin-bottom:0.75rem;">
                        <div style="display:flex; align-items:center; gap:0.4rem; flex-wrap:wrap;">
                            <span style="background:#F3F4F6; color:#374151; font-size:0.72rem; font-weight:600; padding:0.18rem 0.55rem; border-radius:6px;">{html.escape(cat)}</span>
                            <span style="font-size:0.82rem; font-weight:700; color:#111827;">{html.escape(title)}</span>
                        </div>
                        {badge_html}
                    </div>
                    <div style="font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#6B7280; margin-bottom:0.35rem;">
                        VERBATIM ORIGINAL TEXT
                    </div>
                    <div style="background:#F8FAFC; border:1px solid #E5E7EB; border-radius:10px; padding:0.9rem 1rem; font-size:0.83rem; color:#1F2937; line-height:1.6; margin-bottom:0.9rem; max-height:260px; overflow-y:auto;">
                        &ldquo;{html.escape(uploaded_text)}&rdquo;
                    </div>
                    <div style="display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:0.55rem;">
                        <div style="background:#F9FAFB; border:1px solid #F3F4F6; border-radius:8px; padding:0.55rem 0.7rem;">
                            <div style="font-size:0.68rem; color:#6B7280;">Word Count</div>
                            <div style="font-size:0.84rem; font-weight:700; color:#111827; margin-top:0.1rem;">{word_count} words</div>
                        </div>
                        <div style="background:#F9FAFB; border:1px solid #F3F4F6; border-radius:8px; padding:0.55rem 0.7rem;">
                            <div style="font-size:0.68rem; color:#6B7280;">Clause ID</div>
                            <div style="font-size:0.84rem; font-weight:700; color:#111827; margin-top:0.1rem;"><code>{html.escape(cid)}</code></div>
                        </div>
                        <div style="background:#F9FAFB; border:1px solid #F3F4F6; border-radius:8px; padding:0.55rem 0.7rem;">
                            <div style="font-size:0.68rem; color:#6B7280;">Category</div>
                            <div style="font-size:0.84rem; font-weight:700; color:#111827; margin-top:0.1rem; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">{html.escape(cat)}</div>
                        </div>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    with right_col:
        st.markdown(
            _clean_html(
                f"""
                <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-top:3px solid #0D9488; border-radius:14px; padding:1.25rem 1.35rem; box-shadow:0 1px 3px rgba(17,24,39,0.04); margin-bottom:1rem;">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem; padding-bottom:0.85rem; border-bottom:1px solid #F3F4F6; margin-bottom:0.85rem;">
                        <div style="display:flex; align-items:center; gap:0.45rem;">
                            <span style="width:8px; height:8px; border-radius:50%; background:#0D9488; display:inline-block;"></span>
                            <span style="font-size:0.95rem; font-weight:700; color:#111827;">Retrieved Reference Clause</span>
                        </div>
                        <span style="background:#CCFBF1; color:#0F766E; font-size:0.72rem; font-weight:700; padding:0.2rem 0.6rem; border-radius:8px;">
                            {sim_pct} Similarity
                        </span>
                    </div>
                    <div style="background:#F0FDFA; border:1px solid #CCFBF1; border-radius:8px; padding:0.5rem 0.75rem; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem; margin-bottom:0.85rem;">
                        <span style="font-size:0.76rem; font-weight:600; color:#115E59;">Reference: <code>{html.escape(ref_source)}</code></span>
                        <span style="font-size:0.7rem; font-weight:700; color:#0D9488;">Illustrative Benchmark</span>
                    </div>
                    <div style="font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#6B7280; margin-bottom:0.35rem;">
                        REFERENCE CLAUSE TEXT
                    </div>
                    <div style="background:#F8FAFC; border:1px solid #E5E7EB; border-radius:10px; padding:0.9rem 1rem; font-size:0.83rem; color:#1F2937; line-height:1.6; max-height:220px; overflow-y:auto;">
                        &ldquo;{html.escape(ref_text)}&rdquo;
                    </div>
                    {diffs_section}
                    {imp_section}
                    {rec_section}
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    if recommendation:
        with st.expander(f"Copy suggested redline / recommendation ({cid})"):
            st.code(str(recommendation), language=None)
