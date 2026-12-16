"""Contract upload, 5-step ingestion indicator, staged document panel, and user-initiated LangGraph analysis."""

from datetime import datetime, timezone
import html
import streamlit as st

from frontend.components.ui_kit import LUCIDE_SVG, render_stitch_step_indicator
from frontend.utils.api_client import APIError, LegalEaseAPIClient


def _clean_html(raw_html: str) -> str:
    """Strip leading whitespace on each line so Markdown parser never renders HTML as an indented code block."""
    lines = [line.strip() for line in raw_html.splitlines() if line.strip()]
    return "\n".join(lines)


def _format_size(num_bytes: int) -> str:
    """Format bytes into readable KB/MB."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _dismiss_upload_popup() -> None:
    st.session_state.pop("upload_success_popup", None)


_ANALYSIS_STEPS = [
    ("shield_alert", "Risk scoring", "Every clause rated and explained"),
    ("scale", "Template comparison", "Checked against reference clauses"),
    ("check_square", "Missing clauses", "Standard protections you lack"),
    ("file_text", "Summary & PDF report", "Cited findings, ready to share"),
]


def _upload_dialog_html(info: dict) -> str:
    file_type = str(info.get("file_type") or info["filename"].rsplit(".", 1)[-1]).upper()
    steps = "".join(
        f"""
        <div style="display:flex; gap:0.6rem; align-items:flex-start; padding:0.55rem 0.6rem; border-radius:10px; background:#F8FAFC; border:1px solid #EEF2F7;">
            <div style="width:28px; height:28px; border-radius:8px; background:#EEF2FF; color:#4F46E5; display:flex; align-items:center; justify-content:center; flex-shrink:0; transform:scale(0.85);">{LUCIDE_SVG[icon]}</div>
            <div style="min-width:0;">
                <div style="font-size:0.8rem; font-weight:700; color:#111827; line-height:1.2;">{title}</div>
                <div style="font-size:0.72rem; color:#6B7280; line-height:1.3; margin-top:0.1rem;">{desc}</div>
            </div>
        </div>
        """
        for icon, title, desc in _ANALYSIS_STEPS
    )
    return _clean_html(
        f"""
        <div style="text-align:center; margin:-0.25rem 0 1rem 0;">
            <div style="display:inline-flex; align-items:center; justify-content:center; width:56px; height:56px; border-radius:999px; background:#ECFDF5; color:#059669; box-shadow:0 0 0 8px #F0FDF8; margin-bottom:0.75rem;">{LUCIDE_SVG['check_circle']}</div>
            <div style="font-size:1.2rem; font-weight:800; color:#111827; letter-spacing:-0.01em;">Your contract is in the vault</div>
            <div style="font-size:0.84rem; color:#6B7280; margin-top:0.25rem;">Validated and text extracted. Ready for AI analysis.</div>
        </div>
        <div style="display:flex; align-items:center; gap:0.75rem; padding:0.8rem 0.9rem; border:1px solid #E5E7EB; border-radius:12px; background:#FFFFFF; margin-bottom:1rem;">
            <div style="width:40px; height:40px; border-radius:10px; background:#EEF2FF; color:#4F46E5; display:flex; align-items:center; justify-content:center; flex-shrink:0;">{LUCIDE_SVG['file_text']}</div>
            <div style="min-width:0; flex:1;">
                <div style="font-size:0.9rem; font-weight:700; color:#111827; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="{html.escape(info['filename'])}">{html.escape(info['filename'])}</div>
                <div style="font-size:0.74rem; color:#6B7280; margin-top:0.15rem;">{html.escape(info['document_id'])} &bull; {html.escape(info['summary'])}</div>
            </div>
            <span style="background:#ECFDF5; color:#047857; border:1px solid #A7F3D0; padding:0.15rem 0.55rem; border-radius:999px; font-size:0.68rem; font-weight:700; flex-shrink:0;">{html.escape(file_type)}</span>
        </div>
        <div style="font-size:0.7rem; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; color:#6B7280; margin-bottom:0.5rem;">What the analysis covers</div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.5rem; margin-bottom:0.9rem;">{steps}</div>
        <div style="display:flex; align-items:center; gap:0.4rem; font-size:0.74rem; color:#6B7280; margin-bottom:0.35rem;">
            <span style="display:inline-flex; transform:scale(0.7); color:#9CA3AF;">{LUCIDE_SVG['clock']}</span>
            Usually takes a minute or two. You can follow the progress on this page.
        </div>
        """
    )


@st.dialog("Upload complete", width="medium", on_dismiss=_dismiss_upload_popup)
def _upload_complete_dialog(client: LegalEaseAPIClient, info: dict) -> None:
    """Popup shown right after an upload: start the AI analysis now, or leave it for later."""
    st.markdown(_upload_dialog_html(info), unsafe_allow_html=True)

    col_later, col_start = st.columns([1, 1.6])
    with col_later:
        later = st.button("Not now", width="stretch", key="dialog_skip_analysis")
    with col_start:
        start = st.button(
            "Start AI Analysis",
            type="primary",
            width="stretch",
            icon=":material/auto_awesome:",
            key="dialog_start_analysis",
        )

    if later:
        _dismiss_upload_popup()
        st.rerun()

    if start:
        try:
            client.analyze_document(info["document_id"])
        except APIError as exc:
            st.error(f"Could not start the analysis: {exc.message}")
            return
        _dismiss_upload_popup()
        st.toast(f"Analysis started for {info['filename']}.", icon=":material/rocket_launch:")
        st.rerun()


def render_upload_workflow(client: LegalEaseAPIClient) -> None:
    """Render Stitch 5-step workflow, two-column dropzone + staged document panel, and analysis trigger."""
    max_upload_mb = 30
    try:
        health_info = client.health()
        max_upload_mb = int(health_info.get("max_upload_size_mb") or 30)
    except APIError:
        pass

    in_progress_docs: list[dict] = []
    try:
        in_progress_docs = [
            d for d in client.list_documents()
            if d.get("processing_status") in {"queued", "processing"}
        ]
    except APIError:
        in_progress_docs = []

    analysis_in_progress = len(in_progress_docs) > 0
    upload_in_progress = bool(st.session_state.get("upload_in_progress", False))
    uploader_nonce = int(st.session_state.get("uploader_nonce", 0))

    if analysis_in_progress:
        active_job = in_progress_docs[0]
        st.warning(
            f"Analysis is currently running for **{active_job.get('filename', 'Contract')}** "
            f"(`{active_job.get('document_id', '')}`). New uploads are paused until the current file finishes."
        )

    # After an upload finishes, open a popup that offers to start the analysis right away
    popup_info = st.session_state.get("upload_success_popup")
    if popup_info and not upload_in_progress and not analysis_in_progress:
        _upload_complete_dialog(client, popup_info)

    last_upload = st.session_state.get("last_upload_response")
    selected_id = st.session_state.get("selected_document_id")
    doc = None
    if selected_id:
        try:
            doc = client.get_document(selected_id)["document"]
        except APIError:
            doc = last_upload if (last_upload and last_upload.get("document_id") == selected_id) else None

    proc_status = (doc or {}).get("processing_status", "uploaded")

    # Determine active step index for Stitch 5-step workflow indicator
    if analysis_in_progress:
        step_idx = 3
    elif doc and proc_status == "analyzed":
        step_idx = 4
    elif doc:
        step_idx = 2
    else:
        step_idx = 0

    render_stitch_step_indicator(
        ["Upload document", "Validate document", "Extract content", "Analyze contract", "Review results"],
        active_index=step_idx,
    )

    col_drop, col_staged = st.columns([1.35, 1.0], gap="large")

    with col_drop:
        upload_zone_html = f"""
        <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:1.25rem; box-shadow:0 1px 2px rgba(17,24,39,0.03);">
            <div style="border:2px dashed #CBD5E1; border-radius:12px; padding:2rem 1.25rem; text-align:center; background:#FAFBFC;">
                <div style="display:inline-flex; align-items:center; justify-content:center; width:48px; height:48px; border-radius:12px; background:#EEF2FF; color:#4F46E5; margin-bottom:0.85rem;">
                    {LUCIDE_SVG['upload_cloud']}
                </div>
                <div style="font-size:1.08rem; font-weight:700; color:#111827; margin-bottom:0.3rem;">
                    Drag and drop your contract here, or browse files
                </div>
                <div style="font-size:0.83rem; color:#6B7280; max-width:440px; margin:0 auto 1rem auto; line-height:1.45;">
                    Supports native PDFs, scanned documents with OCR detection, and Microsoft Word (.docx) files.
                </div>
                <div style="display:flex; justify-content:center; gap:0.45rem; flex-wrap:wrap;">
                    <span style="background:#FFFFFF; border:1px solid #E5E7EB; color:#374151; font-size:0.72rem; font-weight:600; padding:0.22rem 0.6rem; border-radius:999px;">PDF</span>
                    <span style="background:#FFFFFF; border:1px solid #E5E7EB; color:#374151; font-size:0.72rem; font-weight:600; padding:0.22rem 0.6rem; border-radius:999px;">DOCX</span>
                    <span style="background:#FFFFFF; border:1px solid #E5E7EB; color:#374151; font-size:0.72rem; font-weight:600; padding:0.22rem 0.6rem; border-radius:999px;">Max {max_upload_mb} MB</span>
                    <span style="background:#ECFDF5; border:1px solid #A7F3D0; color:#065F46; font-size:0.72rem; font-weight:600; padding:0.22rem 0.6rem; border-radius:999px;">Tenant-Scoped Vault</span>
                </div>
            </div>
        </div>
        """
        st.markdown(_clean_html(upload_zone_html), unsafe_allow_html=True)

        uploaded_file = st.file_uploader(
            "Browse Files",
            type=["pdf", "docx"],
            help=f"Upload standard PDF or DOCX agreements. File size limit is {max_upload_mb} MB.",
            label_visibility="collapsed",
            key=f"contract_file_uploader_{uploader_nonce}",
            disabled=analysis_in_progress or upload_in_progress,
        )

        # If a user selects a new file, clear any old upload confirmation banner
        if uploaded_file is not None and st.session_state.get("upload_success_popup"):
            st.session_state.pop("upload_success_popup", None)

    with col_staged:
        if upload_in_progress and st.session_state.get("pending_upload_file"):
            pending = st.session_state["pending_upload_file"]
            st.markdown(
                _clean_html(
                    f"""
                    <div style="background:#FFFFFF; border:1px solid #C7D2FE; border-radius:14px; padding:1.25rem; box-shadow:0 1px 3px rgba(79,70,229,0.08); margin-bottom:0.75rem;">
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
                            <span style="font-size:0.72rem; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; color:#4F46E5;">UPLOADING TO VAULT</span>
                            <span style="background:#EEF2FF; color:#4F46E5; border:1px solid #C7D2FE; padding:0.18rem 0.6rem; border-radius:999px; font-size:0.72rem; font-weight:700;">Buffering...</span>
                        </div>
                        <div style="font-size:0.9rem; font-weight:700; color:#111827; margin-bottom:0.35rem; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">
                            {html.escape(pending['name'])}
                        </div>
                        <div style="font-size:0.78rem; color:#6B7280;">
                            Please wait while this file is validated, indexed, and updated to the vault before uploading the next file.
                        </div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )
            buf_bar = st.progress(30, text=f"Buffering & uploading {pending['name']} to vault...")
            try:
                resp = client.upload_document(
                    filename=pending["name"],
                    content=pending["bytes"],
                    content_type=pending["type"],
                )
                buf_bar.progress(100, text=f"{resp['filename']} updated to vault.")
                loc_summary = (
                    f"{resp['page_count']} pages indexed"
                    if resp["file_type"] == "pdf"
                    else "DOCX paragraphs indexed"
                )
                st.session_state["selected_document_id"] = resp["document_id"]
                st.session_state["last_upload_response"] = resp
                st.session_state["upload_success_popup"] = {
                    "filename": resp["filename"],
                    "document_id": resp["document_id"],
                    "summary": loc_summary,
                    "file_type": resp["file_type"],
                }
                st.session_state["uploader_nonce"] = uploader_nonce + 1
                st.session_state.pop("sidebar_active_contract", None)
                st.session_state.pop("pending_upload_file", None)
                st.session_state["upload_in_progress"] = False
                st.rerun()
            except APIError as exc:
                buf_bar.empty()
                st.session_state.pop("pending_upload_file", None)
                st.session_state["upload_in_progress"] = False
                if exc.status_code == 401 or "does not exist" in str(exc.message).lower():
                    st.session_state.pop("auth_token", None)
                    st.session_state.pop("user", None)
                    st.session_state.pop("selected_document_id", None)
                    client.set_token(None)
                    st.rerun()
                st.error(f"Upload failed: {exc.message}")

        elif uploaded_file is not None and not analysis_in_progress:
            raw_bytes = uploaded_file.getvalue()
            ext = uploaded_file.name.rsplit(".", 1)[-1].upper() if "." in uploaded_file.name else "UNKNOWN"
            now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            exceeds_limit = len(raw_bytes) > max_upload_mb * 1024 * 1024
            is_empty = len(raw_bytes) == 0
            valid_ext = ext in {"PDF", "DOCX"}
            precheck_ok = (not exceeds_limit) and (not is_empty) and valid_ext
            if exceeds_limit:
                val_label = "Exceeds Size Limit"
                val_color = "#DC2626"
                stage_badge_bg, stage_badge_fg, stage_badge_border = "#FEF2F2", "#991B1B", "#FECACA"
                stage_badge_txt = "Size Limit Failed"
            elif is_empty:
                val_label = "Empty File (0 B)"
                val_color = "#DC2626"
                stage_badge_bg, stage_badge_fg, stage_badge_border = "#FEF2F2", "#991B1B", "#FECACA"
                stage_badge_txt = "Invalid File"
            elif not valid_ext:
                val_label = "Unsupported Format"
                val_color = "#DC2626"
                stage_badge_bg, stage_badge_fg, stage_badge_border = "#FEF2F2", "#991B1B", "#FECACA"
                stage_badge_txt = "Unsupported Type"
            else:
                val_label = "Size Limit Passed"
                val_color = "#0D9488"
                stage_badge_bg, stage_badge_fg, stage_badge_border = "#EEF2FF", "#4F46E5", "#C7D2FE"
                stage_badge_txt = "Staged Locally"

            staged_html = f"""
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:1.25rem; box-shadow:0 1px 2px rgba(17,24,39,0.03); margin-bottom:0.75rem;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.85rem;">
                    <span style="font-size:0.72rem; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; color:#6B7280;">STAGED DOCUMENT</span>
                    <span style="background:{stage_badge_bg}; color:{stage_badge_fg}; border:1px solid {stage_badge_border}; padding:0.18rem 0.6rem; border-radius:999px; font-size:0.72rem; font-weight:700;">{stage_badge_txt}</span>
                </div>
                <div style="background:#F8FAFC; border:1px solid #E5E7EB; border-radius:10px; padding:0.85rem; margin-bottom:0.9rem; display:flex; align-items:center; gap:0.75rem;">
                    <div style="width:36px; height:36px; border-radius:8px; background:#EEF2FF; color:#4F46E5; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
                        {LUCIDE_SVG['file_text']}
                    </div>
                    <div style="min-width:0; flex:1;">
                        <div style="font-size:0.9rem; font-weight:700; color:#111827; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">{html.escape(uploaded_file.name)}</div>
                        <div style="font-size:0.75rem; color:#6B7280; margin-top:0.15rem;">{_format_size(len(raw_bytes))} &bull; {ext} &bull; {now_str}</div>
                    </div>
                </div>
                <div style="display:flex; justify-content:space-between; font-size:0.76rem; font-weight:600; margin-bottom:0.35rem;">
                    <span style="color:#374151;">Client Pre-Check (Size &amp; Extension)</span>
                    <span style="color:{val_color};">{val_label}</span>
                </div>
                <div style="width:100%; height:6px; background:#E5E7EB; border-radius:999px; overflow:hidden; margin-bottom:0.4rem;">
                    <div style="width:100%; height:100%; background:{val_color}; border-radius:999px;"></div>
                </div>
                <div style="font-size:0.71rem; color:#6B7280;">Server-side parsing &amp; content validation run upon upload.</div>
            </div>
            """
            st.markdown(_clean_html(staged_html), unsafe_allow_html=True)

            if exceeds_limit:
                st.error(f"File exceeds the {max_upload_mb} MB upload limit ({_format_size(len(raw_bytes))}).")
            elif not precheck_ok:
                st.error("Please select a non-empty PDF or DOCX file.")

            if st.button(
                "Confirm & Upload Contract to Vault",
                type="primary",
                width="stretch",
                disabled=(not precheck_ok) or analysis_in_progress or upload_in_progress,
            ):
                st.session_state["pending_upload_file"] = {
                    "name": uploaded_file.name,
                    "bytes": raw_bytes,
                    "type": uploaded_file.type or "application/octet-stream",
                }
                st.session_state["upload_in_progress"] = True
                st.session_state.pop("upload_success_popup", None)
                st.rerun()

        elif doc:
            status_colors = {
                "uploaded": ("#4F46E5", "#EEF2FF"),
                "processing": ("#D97706", "#FFFBEB"),
                "queued": ("#D97706", "#FFFBEB"),
                "analyzed": ("#0D9488", "#CCFBF1"),
                "partially_analyzed": ("#EA580C", "#FFF7ED"),
                "failed": ("#DC2626", "#FEF2F2"),
            }
            st_fg, st_bg = status_colors.get(proc_status, ("#6B7280", "#F3F4F6"))
            page_txt = f"{doc.get('page_count', 0)} pages" if doc["file_type"] == "pdf" else "DOCX Paras"

            active_html = f"""
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:1.25rem; box-shadow:0 1px 2px rgba(17,24,39,0.03); margin-bottom:0.75rem;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.85rem;">
                    <span style="font-size:0.72rem; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; color:#6B7280;">ACTIVE DOCUMENT IN VAULT</span>
                    <span style="background:{st_bg}; color:{st_fg}; padding:0.18rem 0.65rem; border-radius:999px; font-size:0.72rem; font-weight:700; text-transform:uppercase;">{html.escape(proc_status)}</span>
                </div>
                <div style="background:#F8FAFC; border:1px solid #E5E7EB; border-radius:10px; padding:0.85rem; margin-bottom:0.9rem; display:flex; align-items:center; gap:0.75rem;">
                    <div style="width:36px; height:36px; border-radius:8px; background:#EEF2FF; color:#4F46E5; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
                        {LUCIDE_SVG['file_text']}
                    </div>
                    <div style="min-width:0; flex:1;">
                        <div style="font-size:0.92rem; font-weight:700; color:#111827; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">{html.escape(doc['filename'])}</div>
                        <div style="font-size:0.75rem; color:#6B7280; margin-top:0.15rem;">{html.escape(doc['document_id'])} &bull; {html.escape(doc['file_type'].upper())} &bull; {html.escape(page_txt)}</div>
                    </div>
                </div>
                <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.5rem; font-size:0.78rem; background:#F9FAFB; border-radius:8px; padding:0.65rem 0.8rem;">
                    <div><span style="color:#6B7280;">Extraction</span><br><strong style="color:#111827;">Indexed</strong></div>
                    <div><span style="color:#6B7280;">Analysis Mode</span><br><strong style="color:#111827;">{html.escape(doc.get('analysis_mode') or 'Pending')}</strong></div>
                </div>
            </div>
            """
            st.markdown(_clean_html(active_html), unsafe_allow_html=True)

            if doc.get("last_error"):
                st.error(f"Previous analysis reported an error: {doc['last_error']}")

            if doc.get("ocr_required"):
                st.warning(
                    "No selectable text detected in this PDF. Optical Character Recognition (OCR) is required before semantic analysis."
                )
            elif not analysis_in_progress:
                is_analyzed = proc_status == "analyzed"
                btn_label = (
                    "Re-analyze Contract"
                    if is_analyzed
                    else ("Retry Analysis" if proc_status in {"failed", "partially_analyzed"} else "Initiate AI Analysis")
                )
                if st.button(btn_label, type="primary", width="stretch", disabled=False):
                    progress_bar = st.progress(0.1, text="Queuing contract intelligence pipeline...")
                    try:
                        client.analyze_document(selected_id)
                        import time
                        max_wait_seconds = 600
                        start_time = time.time()
                        last_logged_stage = None

                        while time.time() - start_time < max_wait_seconds:
                            status_resp = client.get_status(selected_id)
                            proc_st = status_resp.get("processing_status", "")
                            current_stage = status_resp.get("current_stage")
                            progress_pct = max(0, min(100, int(float(status_resp.get("progress_percent") or 10))))
                            is_complete = proc_st in {"analyzed", "partially_analyzed"}
                            has_failed = proc_st == "failed"

                            if current_stage != last_logged_stage:
                                stage_label = status_resp.get("stage") or (
                                    current_stage.replace("_", " ").title() if current_stage else "Processing"
                                )
                                progress_bar.progress(progress_pct, text=f"Stage: {stage_label} ({progress_pct}%)")
                                last_logged_stage = current_stage

                            if is_complete:
                                progress_bar.progress(100, text="Analysis complete.")
                                st.success(f"Analysis completed in {int(time.time() - start_time)}s.")
                                time.sleep(0.5)
                                st.rerun()

                            if has_failed:
                                err = status_resp.get("last_error") or "Unknown pipeline failure"
                                progress_bar.empty()
                                st.error(f"Analysis pipeline failed: {err}")
                                break

                            time.sleep(1.0)
                        else:
                            st.warning("Analysis is taking longer than usual. Monitor progress on Document Analysis.")
                    except APIError as exc:
                        progress_bar.empty()
                        st.error(f"Failed to initiate analysis: {exc.message}")
        else:
            placeholder_html = f"""
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:14px; padding:1.75rem 1.25rem; text-align:center; box-shadow:0 1px 2px rgba(17,24,39,0.03);">
                <div style="display:inline-flex; align-items:center; justify-content:center; width:40px; height:40px; border-radius:10px; background:#F3F4F6; color:#6B7280; margin-bottom:0.65rem;">
                    {LUCIDE_SVG['file_text']}
                </div>
                <div style="font-size:0.95rem; font-weight:700; color:#111827; margin-bottom:0.25rem;">No Document Staged</div>
                <div style="font-size:0.8rem; color:#6B7280; line-height:1.45;">
                    Select a PDF/DOCX file on the left or load a preloaded sample contract below to stage it for analysis.
                </div>
            </div>
            """
            st.markdown(_clean_html(placeholder_html), unsafe_allow_html=True)

    if analysis_in_progress:
        import time

        active_job = in_progress_docs[0]
        try:
            st_info = client.get_status(active_job["document_id"])
            pct = max(0, min(100, int(float(st_info.get("progress_percent") or 10))))
            stg = st_info.get("stage") or "Processing"
            st.progress(pct, text=f"Analyzing {active_job.get('filename', 'Contract')}: {stg} ({pct}%)")
        except APIError:
            pass
        time.sleep(2.0)
        st.rerun()
