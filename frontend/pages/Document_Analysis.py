"""Page 3: Document Intelligence & Clause Extraction Overview."""

import html
import streamlit as st

from frontend.components.clause_viewer import render_clause_viewer
from frontend.components.sidebar import (
    get_api_client,
    render_disclaimer_footer,
    render_page_header,
    render_sidebar_context,
)
from frontend.utils.api_client import APIError


def _clean_html(raw_html: str) -> str:
    """Strip leading whitespace on each line so Markdown parser never renders HTML as an indented code block."""
    lines = [line.strip() for line in raw_html.splitlines() if line.strip()]
    return "\n".join(lines)


client = get_api_client()
health, docs, selected_id = render_sidebar_context(client)

render_page_header(
    title="Document Analysis",
    subtitle="Page-anchored clause segmentation, executive legal synthesis, and automated clause classification.",
    category="Intelligence",
    active_doc_name=selected_id,
)

if health is None:
    st.error("Backend offline. Please start or connect to the LegalEase API server.")
    st.stop()

# ── Document Selector + Delete ────────────────────────────────────────────────
if docs:
    # Build label → doc_id mapping
    def _doc_label(d: dict) -> str:
        status = d.get("processing_status", "uploaded")
        score = d.get("overall_risk_score")
        score_str = f" · {int(score)}/100" if score is not None else ""
        return f"{d['filename']}  ({status}{score_str})"

    doc_map: dict[str, str] = {_doc_label(d): d["document_id"] for d in docs}
    labels = list(doc_map.keys())

    # Find the index matching the currently-selected document
    current_label = next(
        (lbl for lbl, did in doc_map.items() if did == selected_id),
        labels[0],
    )
    current_index = labels.index(current_label)

    sel_col, del_col = st.columns([5, 1])
    with sel_col:
        chosen_label = st.selectbox(
            "Select Contract to Analyse",
            options=labels,
            index=current_index,
            key="da_doc_selector",
            label_visibility="collapsed",
            help="Choose a contract from your vault",
        )
    with del_col:
        delete_clicked = st.button(
            "Delete Contract",
            key="da_delete_btn",
            type="secondary",
            width="stretch",
            help="Permanently delete this contract from the vault",
        )

    chosen_id = doc_map[chosen_label]

    # Selector changed → update session state and rerun
    if chosen_id != selected_id:
        st.session_state["selected_document_id"] = chosen_id
        st.session_state.pop("sidebar_active_contract", None)
        st.rerun()

    selected_id = chosen_id  # keep local var in sync

    # Delete flow
    if delete_clicked:
        try:
            client.delete_document(selected_id)
            st.success(f"Contract **{chosen_label}** deleted successfully.")
            st.session_state.pop("selected_document_id", None)
            st.session_state.pop("sidebar_active_contract", None)
            st.rerun()
        except APIError as exc:
            st.error(exc.message)
# ── End Document Selector ─────────────────────────────────────────────────────

if not selected_id:
    st.markdown(
        _clean_html(
            """
            <div class="le-card" style="text-align:center; padding:2.25rem;">
                <div style="display:inline-flex; align-items:center; justify-content:center; width:44px; height:44px; border-radius:12px; background:#EEF2FF; color:#4F46E5; margin-bottom:0.75rem;">
                    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/></svg>
                </div>
                <div style="font-size:1.1rem; font-weight:700; color:#111827;">No Contract Selected</div>
                <div style="font-size:0.84rem; color:#748094; max-width:400px; margin:0.25rem auto 1rem auto;">
                    Please select a contract from the sidebar or upload a new agreement.
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
    if st.button("Go to Upload Contract", type="primary"):
        st.switch_page("pages/2_Upload_Contract.py")
    st.stop()

try:
    doc_detail = client.get_document(selected_id)
except APIError as exc:
    st.error(exc.message)
    st.stop()

doc = doc_detail["document"]
extracted = doc_detail.get("extracted") or {}
proc_status = doc.get("processing_status", "uploaded")

# Contract Summary Banner Card
status_badge_color = "#16A36A" if proc_status == "analyzed" else ("#DC4545" if proc_status == "failed" else "#356AE6")

st.markdown(
    _clean_html(
        f"""
        <div class="le-card" style="border-top:3px solid {status_badge_color};">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.75rem;">
                <div>
                    <span style="font-size:0.75rem; font-weight:700; text-transform:uppercase; color:#748094; letter-spacing:0.05em;">
                        Contract Overview
                    </span>
                    <div style="font-size:1.2rem; font-weight:800; color:#101B35;">
                        {html.escape(doc['filename'])}
                    </div>
                </div>
                <div style="display:flex; align-items:center; gap:0.5rem;">
                    <span style="background:{status_badge_color}15; color:{status_badge_color}; border:1px solid {status_badge_color}40; padding:0.25rem 0.65rem; border-radius:999px; font-size:0.75rem; font-weight:700; text-transform:uppercase;">
                        {html.escape(proc_status)}
                    </span>
                </div>
            </div>
            <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(160px, 1fr)); gap:0.75rem; font-size:0.82rem; color:#748094; padding-top:0.5rem; border-top:1px solid #F1F4F9;">
                <div>Contract ID: <strong style="color:#101B35;">{html.escape(doc['document_id'])}</strong></div>
                <div>File Format: <strong style="color:#101B35;">{html.escape(doc['file_type'].upper())}</strong></div>
                <div>Pagination: <strong style="color:#101B35;">{doc.get('page_count', 0) if doc['file_type'] == 'pdf' else 'DOCX Paras'}</strong></div>
                <div>Analysis Mode: <strong style="color:#101B35;">{html.escape(doc.get('analysis_mode') or 'Pending')}</strong></div>
            </div>
        </div>
        """
    ),
    unsafe_allow_html=True,
)

if doc.get("last_error"):
    st.error(f"Last analysis execution error: {doc['last_error']}")

# Analysis Launch / Retry Actions & Real-Time Background Progress
_tracking_id = st.session_state.get("analysis_tracking_doc_id")
_just_launched = bool(st.session_state.get("analysis_just_launched")) and _tracking_id == selected_id
_is_running = proc_status in ("queued", "processing") or (_just_launched and proc_status == "uploaded")

# Completion popup when tracked analysis finishes
if _tracking_id == selected_id and proc_status in ("analyzed", "partially_analyzed"):
    st.session_state.pop("analysis_tracking_doc_id", None)
    st.session_state.pop("analysis_just_launched", None)
    st.session_state["analysis_complete_popup"] = {
        "filename": doc["filename"],
        "document_id": selected_id,
    }
elif _tracking_id == selected_id and proc_status == "failed":
    st.session_state.pop("analysis_tracking_doc_id", None)
    st.session_state.pop("analysis_just_launched", None)

_done_popup = st.session_state.get("analysis_complete_popup")
if _done_popup and _done_popup.get("document_id") == selected_id and not _is_running:
    st.toast(
        f"AI analysis complete for {_done_popup['filename']} ({selected_id}).",
        icon=":material/check_circle:",
    )
    _p_col1, _p_col2 = st.columns([4.5, 1.0])
    with _p_col1:
        st.success(
            f"Analysis completed for **{_done_popup['filename']}** (`{selected_id}`). "
            "Executive summary, classified clauses, and risk scores are ready."
        )
    with _p_col2:
        if st.button("Dismiss", key="dismiss_analysis_popup", width="stretch"):
            st.session_state.pop("analysis_complete_popup", None)
            st.rerun()

if _is_running:
    try:
        status_info = client.get_status(selected_id)
        current_stage = status_info.get("current_stage", "processing")
        stage_label = status_info.get("stage_label") or status_info.get("stage") or "Initializing AI pipeline..."
        progress_pct = max(5, min(100, int(float(status_info.get("progress_percent") or 10))))
        completed_stages = status_info.get("completed_stages", [])
        pending_stages = status_info.get("pending_stages", [])
        live_proc = status_info.get("processing_status", proc_status)

        if live_proc in ("analyzed", "partially_analyzed"):
            st.session_state.pop("analysis_tracking_doc_id", None)
            st.session_state.pop("analysis_just_launched", None)
            st.session_state["analysis_complete_popup"] = {
                "filename": doc["filename"],
                "document_id": selected_id,
            }
            st.rerun()
        elif live_proc == "failed":
            st.session_state.pop("analysis_tracking_doc_id", None)
            st.session_state.pop("analysis_just_launched", None)
            st.rerun()

        st.markdown(
            _clean_html(
                f"""
                <div class="le-card" style="border-left:4px solid #4F46E5; background:#FFFFFF; padding:1.25rem; margin-bottom:0.85rem;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem; flex-wrap:wrap; gap:0.5rem;">
                        <div>
                            <span style="font-size:0.72rem; font-weight:700; text-transform:uppercase; color:#4F46E5; letter-spacing:0.06em;">
                                AI PIPELINE BUFFERING &amp; PROCESSING
                            </span>
                            <div style="font-size:1.12rem; font-weight:800; color:#111827; margin-top:0.15rem;">
                                {html.escape(stage_label)}
                            </div>
                        </div>
                        <div style="display:flex; align-items:center; gap:0.6rem;">
                            <span style="background:#EEF2FF; color:#4F46E5; border:1px solid #C7D2FE; padding:0.2rem 0.6rem; border-radius:999px; font-size:0.72rem; font-weight:700;">
                                Live Progress
                            </span>
                            <span style="font-size:1.3rem; font-weight:800; color:#4F46E5;">
                                {progress_pct}%
                            </span>
                        </div>
                    </div>
                    <div style="font-size:0.78rem; color:#6B7280;">
                        Current stage: <code>{html.escape(str(current_stage))}</code> &bull; Please wait while clauses, risks, and comparisons are computed.
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
        st.progress(progress_pct / 100.0, text=f"{stage_label} ({progress_pct}%)")

        with st.expander(
            f"Execution Graph Stages ({len(completed_stages)} complete, {len(pending_stages)} remaining)",
            expanded=True,
        ):
            col_comp, col_pend = st.columns(2)
            with col_comp:
                st.markdown("<strong style='font-size:0.82rem; color:#0D9488;'>Completed Stages</strong>", unsafe_allow_html=True)
                if completed_stages:
                    for s in completed_stages:
                        st.markdown(f"<span style='font-size:0.8rem; color:#111827;'>&#10003; {html.escape(s.replace('_', ' ').title())}</span>", unsafe_allow_html=True)
                else:
                    st.caption("Initializing pipeline...")
            with col_pend:
                st.markdown("<strong style='font-size:0.82rem; color:#6B7280;'>Pending Stages</strong>", unsafe_allow_html=True)
                if pending_stages:
                    for s in pending_stages:
                        st.markdown(f"<span style='font-size:0.8rem; color:#6B7280;'>&bull; {html.escape(s.replace('_', ' ').title())}</span>", unsafe_allow_html=True)
                else:
                    st.caption("Finalizing results...")

        import time
        time.sleep(1.5)
        st.rerun()
    except APIError as exc:
        st.session_state.pop("analysis_tracking_doc_id", None)
        st.session_state.pop("analysis_just_launched", None)
        st.error(exc.message)
elif proc_status != "analyzed":
    if doc.get("ocr_required"):
        st.warning("This PDF contains no selectable digital text. Optical Character Recognition (OCR) is required.")
    else:
        st.info("This agreement is ingested but has not yet completed full AI analysis. Click below to start the pipeline.")
        btn_txt = "Retry Analysis" if proc_status in {"failed", "partially_analyzed"} else "Launch Full AI Analysis"
        if st.button(btn_txt, type="primary", key=f"launch_ai_btn_{selected_id}"):
            try:
                st.session_state["analysis_tracking_doc_id"] = selected_id
                st.session_state["analysis_just_launched"] = True
                st.session_state.pop("analysis_complete_popup", None)
                client.analyze_document(selected_id, wait=False)
                st.rerun()
            except APIError as exc:
                st.session_state.pop("analysis_tracking_doc_id", None)
                st.session_state.pop("analysis_just_launched", None)
                st.error(exc.message)

# Direct Shortcut to Detailed Risk Assessment
if proc_status == "analyzed":
    col_jump1, col_jump2 = st.columns([3, 1])
    with col_jump2:
        if st.button("Jump to Risk Assessment →", width="stretch"):
            st.switch_page("pages/3_Risk_Analysis.py")

# Modern Tabs for Executive Summary, Contract Metadata, Classified Clauses, and Raw Pages
tab_summary, tab_metadata, tab_clauses, tab_pages = st.tabs(
    ["Executive Legal Summary", "Contract Metadata", "Classified Clauses", "Raw Page Source Text"]
)

with tab_summary:
    if proc_status == "analyzed":
        try:
            analysis = client.get_analysis(selected_id)

            # Grounded Evidence Verification Summary Banner
            v_sum = analysis.get("verification_summary") or {}
            if v_sum:
                tot_aud = v_sum.get("total_findings", 0)
                ver_count = v_sum.get("total_verified", 0)
                unver_count = v_sum.get("total_unverified", 0)
                ver_rate = v_sum.get("verification_rate_percent", 0.0)
                meta_stats = v_sum.get("metadata") or {}
                risk_stats = v_sum.get("risks") or {}

                st.markdown(
                    _clean_html(
                        f"""
                        <div class="le-verification-banner">
                            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.55rem;">
                                <span style="font-size:0.78rem; font-weight:700; text-transform:uppercase; color:#101B35; letter-spacing:0.05em;">
                                    Grounded Evidence Verification
                                </span>
                                <span style="font-size:0.8rem; font-weight:700; color:{'#047857' if ver_rate >= 75 else '#B45309'}; background:{'#ECFDF5' if ver_rate >= 75 else '#FFFBEB'}; border:1px solid {'#A7F3D0' if ver_rate >= 75 else '#FDE68A'}; padding:0.18rem 0.65rem; border-radius:999px;">
                                    {ver_rate:.1f}% Verified Citations ({ver_count}/{tot_aud})
                                </span>
                            </div>
                            <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(130px, 1fr)); gap:0.5rem; font-size:0.78rem; color:#64748B;">
                                <div>Total Audited: <strong style="color:#0F172A;">{tot_aud}</strong></div>
                                <div>Grounded / Verified: <strong style="color:#047857;">{ver_count}</strong></div>
                                <div>Review Required: <strong style="color:#DC2626;">{unver_count}</strong></div>
                                <div>Metadata Verified: <strong style="color:#0F172A;">{meta_stats.get('verified', 0)}/{meta_stats.get('total', 0)}</strong></div>
                                <div>Risks Verified: <strong style="color:#0F172A;">{risk_stats.get('verified', 0)}/{risk_stats.get('total', 0)}</strong></div>
                            </div>
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )

            # Stitch Executive Summary + 2x2 Key Metadata Strip
            meta_preview = {}
            try:
                meta_preview = (client.get_metadata(selected_id).get("metadata") or {})
            except APIError:
                meta_preview = {}

            def _meta_val(key: str) -> str:
                item = meta_preview.get(key) or {}
                v = item.get("value")
                if item.get("is_missing") or v is None:
                    return "Not specified"
                return ", ".join(str(x) for x in v) if isinstance(v, list) else str(v)

            sum_col, meta_col = st.columns([1.45, 1.0], gap="medium")
            with sum_col:
                with st.container(border=True):
                    st.markdown(
                        _clean_html(
                            f"""
                            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
                                <span style="font-size:0.74rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#4F46E5;">Executive Legal Summary</span>
                                <span style="font-size:0.72rem; color:#6B7280;">{html.escape(analysis.get('detected_contract_type', 'General Agreement'))}</span>
                            </div>
                            """
                        ),
                        unsafe_allow_html=True,
                    )
                    st.markdown(analysis.get("executive_summary") or "No executive summary available.")
            with meta_col:
                st.markdown(
                    _clean_html(
                        f"""
                        <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.65rem;">
                            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:0.85rem;">
                                <div style="font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#6B7280;">Counterparty / Parties</div>
                                <div style="font-size:0.84rem; font-weight:700; color:#111827; margin-top:0.25rem;">{html.escape(_meta_val('party_names_and_roles')[:60])}</div>
                            </div>
                            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:0.85rem;">
                                <div style="font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#6B7280;">Effective Date</div>
                                <div style="font-size:0.84rem; font-weight:700; color:#111827; margin-top:0.25rem;">{html.escape(_meta_val('effective_date')[:40])}</div>
                            </div>
                            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:0.85rem;">
                                <div style="font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#6B7280;">Contract Value</div>
                                <div style="font-size:0.84rem; font-weight:700; color:#0D9488; margin-top:0.25rem;">{html.escape(_meta_val('contract_value')[:40])}</div>
                            </div>
                            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:0.85rem;">
                                <div style="font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#6B7280;">Governing Law</div>
                                <div style="font-size:0.84rem; font-weight:700; color:#111827; margin-top:0.25rem;">{html.escape(_meta_val('governing_law_and_jurisdiction')[:40])}</div>
                            </div>
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )
        except APIError as exc:
            st.error(exc.message)
    else:
        st.info("Executive summary will be generated once contract analysis is run.")

with tab_metadata:
    if proc_status in ("analyzed", "partially_analyzed"):
        try:
            meta_resp = client.get_metadata(selected_id)
            meta_data = meta_resp.get("metadata") or {}
            if not meta_data:
                st.info("No structured metadata is recorded for this document.")
            else:
                source = meta_data.get("extraction_source", "deterministic_fallback")
                completeness = meta_data.get("completeness_score", 0.0)
                source_badge = "AI Extraction" if source == "gemini" else "Deterministic Heuristic Extraction"

                st.markdown(
                    _clean_html(
                        f"""
                        <div style="background:#F8FAFC; border:1px solid #E6EAF0; border-radius:10px; padding:0.75rem 1rem; margin-bottom:1.25rem; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.75rem;">
                            <div style="font-size:0.85rem; color:#475569;">
                                Extraction Engine: <strong style="color:#101B35;">{html.escape(source_badge)}</strong>
                            </div>
                            <div style="font-size:0.85rem; color:#475569;">
                                Completeness Score: <strong style="color:#0EA5E9;">{int(completeness * 100)}%</strong>
                            </div>
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )

                field_display_names = [
                    ("contract_title_and_type", "Contract Title & Type"),
                    ("party_names_and_roles", "Parties & Roles"),
                    ("effective_date", "Effective Date"),
                    ("expiration_date", "Expiration Date"),
                    ("contract_duration", "Contract Duration"),
                    ("renewal_date_and_conditions", "Renewal Terms"),
                    ("contract_value", "Contract Value"),
                    ("payment_terms", "Payment Terms"),
                    ("governing_law_and_jurisdiction", "Governing Law"),
                    ("notice_period", "Notice Period"),
                    ("termination_conditions", "Termination Conditions"),
                    ("liability_limitations", "Liability Limitations"),
                    ("indemnification_terms", "Indemnification Terms"),
                    ("deliverables_and_responsibilities", "Key Deliverables"),
                    ("confidentiality_period", "Confidentiality Period"),
                    ("dispute_resolution_method", "Dispute Resolution"),
                ]

                col1, col2 = st.columns(2)
                for idx, (fkey, flabel) in enumerate(field_display_names):
                    target_col = col1 if idx % 2 == 0 else col2
                    fval = meta_data.get(fkey) or {}
                    val_text = fval.get("value")
                    is_missing = fval.get("is_missing", False) or val_text is None
                    is_verified = fval.get("verified", False)
                    quote = fval.get("source_quote")
                    page_no = fval.get("page_number")
                    para_no = fval.get("paragraph_index")
                    v_notes = fval.get("verification_notes")
                    loc_str = f"Page {page_no}" if page_no else (f"DOCX Para {para_no}" if para_no else None)

                    with target_col:
                        with st.container(border=True):
                            top_col1, top_col2 = st.columns([2, 1])
                            with top_col1:
                                st.caption(flabel)
                            with top_col2:
                                if is_missing:
                                    st.markdown("<span style='font-size:0.75rem; color:#94A3B8; float:right;'>⚪ Missing</span>", unsafe_allow_html=True)
                                elif is_verified:
                                    st.markdown("<span style='font-size:0.75rem; color:#16A36A; font-weight:700; float:right;'>🟢 Verified Grounded</span>", unsafe_allow_html=True)
                                elif v_notes and "location" in v_notes.lower():
                                    st.markdown("<span style='font-size:0.75rem; color:#D97706; font-weight:700; float:right;' title='Citation mismatch'>🟡 Unverified Citation</span>", unsafe_allow_html=True)
                                else:
                                    st.markdown("<span style='font-size:0.75rem; color:#DC4545; font-weight:700; float:right;' title='Insufficient evidence quote'>⚠️ Insufficient Evidence</span>", unsafe_allow_html=True)

                            if is_missing:
                                st.markdown("<em style='color:#94A3B8; font-size:0.85rem;'>Not specified in contract</em>", unsafe_allow_html=True)
                            else:
                                if isinstance(val_text, list):
                                    st.markdown(f"**{', '.join(str(v) for v in val_text)}**")
                                else:
                                    st.markdown(f"**{val_text}**")

                            if loc_str:
                                st.markdown(f"<span style='font-size:0.72rem; color:#64748B;'>Source: {loc_str}</span>", unsafe_allow_html=True)

                            if v_notes:
                                st.markdown(f"<div style='font-size:0.72rem; color:#94A3B8; margin-top:0.2rem;'><em>Audit Note: {html.escape(v_notes)}</em></div>", unsafe_allow_html=True)

                            if quote:
                                with st.expander("Verbatim Evidence Quote"):
                                    st.caption(f'"{html.escape(quote)}"')
        except APIError as exc:
            st.error(exc.message)
    else:
        st.info("Run contract analysis above to extract and verify structured contract metadata.")


with tab_clauses:
    if proc_status == "analyzed":
        try:
            clauses_resp = client.get_clauses(selected_id)
            pages_list = extracted.get("pages", [])
            if pages_list:
                doc_prev_col, clause_list_col = st.columns([1.0, 1.35], gap="medium")
                with doc_prev_col:
                    st.markdown(
                        "<div style='font-size:0.76rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#6B7280; margin-bottom:0.4rem;'>Document Page Preview</div>",
                        unsafe_allow_html=True,
                    )
                    page_labels = [
                        f"Page {p.get('page_number')}" if p.get("page_number") is not None else f"Section {i}"
                        for i, p in enumerate(pages_list, start=1)
                    ]
                    chosen_pg_idx = st.selectbox(
                        "Page",
                        options=list(range(len(pages_list))),
                        format_func=lambda idx: page_labels[idx],
                        label_visibility="collapsed",
                        key=f"da_split_page_{selected_id}",
                    )
                    pg_obj = pages_list[chosen_pg_idx]
                    pg_text = html.escape(pg_obj.get("text", "")[:4500])
                    st.markdown(
                        f"<div style='background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:1rem; max-height:540px; overflow-y:auto; font-size:0.81rem; line-height:1.6; color:#374151; white-space:pre-wrap;'>{pg_text}</div>",
                        unsafe_allow_html=True,
                    )
                with clause_list_col:
                    render_clause_viewer(clauses_resp.get("clauses", []))
            else:
                render_clause_viewer(clauses_resp.get("clauses", []))
        except APIError as exc:
            st.error(exc.message)
    else:
        st.info("Run contract analysis above to segment and classify the agreement's clauses.")

with tab_pages:
    pages = extracted.get("pages", [])
    if not pages:
        st.info("No raw extracted text is recorded for this document.")
    else:
        for idx, page in enumerate(pages, start=1):
            pno = page.get("page_number")
            title_lbl = f"Page {pno}" if pno is not None else "DOCX Paragraphs (Flowing Layout)"
            with st.expander(title_lbl, expanded=(idx == 1)):
                if page.get("headings"):
                    st.caption("Detected Section Headings: " + " | ".join(page["headings"]))
                st.text_area(
                    title_lbl,
                    value=page.get("text", ""),
                    height=200,
                    disabled=True,
                    key=f"page_txt_{selected_id}_{idx}",
                    label_visibility="collapsed",
                )

render_disclaimer_footer()
