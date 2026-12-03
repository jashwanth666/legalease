"""Page 8: Enterprise Platform Configuration & Security Settings."""

import html
import streamlit as st

from frontend.components.risk_cards import clean_html, render_kpi_card
from frontend.components.sidebar import (
    get_api_client,
    render_disclaimer_footer,
    render_page_header,
    render_sidebar_context,
)
from frontend.components.ui_kit import LUCIDE_SVG
from frontend.utils.api_client import APIError, DEFAULT_API_BASE_URL


client = get_api_client()
health, docs, selected_id = render_sidebar_context(client)

render_page_header(
    title="Platform Settings",
    subtitle="Configure API endpoints, inspect active AI engine telemetry, rebuild FAISS vector stores, and verify privacy controls.",
    category="Administration",
    active_doc_name=selected_id,
)

# ── Stitch 2-Column Enterprise Administration Bento Overview ──────────────────
_active_llm = (health.get("llm_model") or "Deterministic Fallback") if health else "Backend Offline"
_llm_st = str((health.get("llm_status") if health else "unavailable") or "configured").lower()
_llm_badge_bg = "#ECFDF5" if _llm_st in {"connected", "configured"} else "#FEF2F2"
_llm_badge_fg = "#065F46" if _llm_st in {"connected", "configured"} else "#991B1B"
_curr_user = st.session_state.get("user") or {}
_u_role = str(_curr_user.get("role", "employee")).replace("_", " ").title()
_u_tenant = str(_curr_user.get("tenant_id", "default_tenant"))
_max_mb = (health or {}).get("max_upload_size_mb", "N/A")
_rate_backend = (health or {}).get("rate_limiter_backend", "unknown")

# Derive observed embedding backend from analyzed documents if available (no fabricated status)
_observed_emb = next(
    (d.get("embedding_backend") for d in docs if d.get("embedding_backend")),
    None,
)

b1_l, b1_r = st.columns(2, gap="medium")
with b1_l:
    _h_ok = health is not None
    _h_bg = "#ECFDF5" if _h_ok else "#FEF2F2"
    _h_fg = "#065F46" if _h_ok else "#991B1B"
    _h_txt = "Healthy · 200 OK" if _h_ok else "Offline"
    st.markdown(
        clean_html(
            f"""
            <div class="le-card" style="background:#FFFFFF; padding:1.25rem 1.35rem; margin-bottom:0.85rem;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.65rem;">
                    <div style="display:flex; align-items:center; gap:0.5rem; font-size:0.92rem; font-weight:700; color:#111827;">
                        <span style="color:#4F46E5;">{LUCIDE_SVG['zap']}</span> Backend Health Status <span style="font-size:0.68rem; font-weight:600; color:#6B7280;">(Live)</span>
                    </div>
                    <span style="font-size:0.72rem; font-weight:700; background:{_h_bg}; color:{_h_fg}; padding:0.2rem 0.6rem; border-radius:999px;">{_h_txt}</span>
                </div>
                <div style="font-size:0.8rem; color:#6B7280; line-height:1.5;">
                    Service: <strong style="color:#111827;">{html.escape((health or {}).get('app', 'LegalEase'))}</strong> v<code>{html.escape((health or {}).get('version', '1.0'))}</code> &bull;
                    Vault: <strong style="color:#111827;">{len(docs)}</strong> contracts &bull;
                    Max Upload: <strong>{html.escape(str(_max_mb))} MB</strong>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
with b1_r:
    st.markdown(
        clean_html(
            f"""
            <div class="le-card" style="background:#FFFFFF; padding:1.25rem 1.35rem; margin-bottom:0.85rem;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.65rem;">
                    <div style="display:flex; align-items:center; gap:0.5rem; font-size:0.92rem; font-weight:700; color:#111827;">
                        <span style="color:#0D9488;">{LUCIDE_SVG['shield_alert']}</span> Active LLM Provider <span style="font-size:0.68rem; font-weight:600; color:#6B7280;">(Live Config)</span>
                    </div>
                    <span style="font-size:0.72rem; font-weight:700; background:{_llm_badge_bg}; color:{_llm_badge_fg}; padding:0.2rem 0.6rem; border-radius:999px;">{html.escape(_llm_st.title())}</span>
                </div>
                <div style="font-size:0.8rem; color:#6B7280; line-height:1.5;">
                    Engine: <strong style="color:#111827;">{html.escape(_active_llm)}</strong> &bull;
                    Deterministic fallback available
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

b2_l, b2_r = st.columns(2, gap="medium")
with b2_l:
    _emb_badge = html.escape(_observed_emb) if _observed_emb else "Architecture Spec"
    _emb_badge_bg = "#ECFDF5" if _observed_emb else "#F3F4F6"
    _emb_badge_fg = "#065F46" if _observed_emb else "#374151"
    st.markdown(
        clean_html(
            f"""
            <div class="le-card" style="background:#FFFFFF; padding:1.25rem 1.35rem; margin-bottom:1rem;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.65rem;">
                    <div style="display:flex; align-items:center; gap:0.5rem; font-size:0.92rem; font-weight:700; color:#111827;">
                        <span style="color:#4F46E5;">{LUCIDE_SVG['file_stack']}</span> Embedding &amp; Vector Index
                    </div>
                    <span style="font-size:0.72rem; font-weight:700; background:{_emb_badge_bg}; color:{_emb_badge_fg}; padding:0.2rem 0.6rem; border-radius:999px;">{_emb_badge}</span>
                </div>
                <div style="font-size:0.8rem; color:#6B7280; line-height:1.5;">
                    Configured: <code>all-MiniLM-L6-v2</code> / FAISS &bull; Run rebuild in <em>FAISS Vector Index</em> tab to verify
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
with b2_r:
    st.markdown(
        clean_html(
            f"""
            <div class="le-card" style="background:#FFFFFF; padding:1.25rem 1.35rem; margin-bottom:1rem;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.65rem;">
                    <div style="display:flex; align-items:center; gap:0.5rem; font-size:0.92rem; font-weight:700; color:#111827;">
                        <span style="color:#0D9488;">{LUCIDE_SVG['check_circle']}</span> Session &amp; Security Architecture
                    </div>
                    <span style="font-size:0.72rem; font-weight:700; background:#EEF2FF; color:#4F46E5; padding:0.2rem 0.6rem; border-radius:999px;">{html.escape(_u_role)}</span>
                </div>
                <div style="font-size:0.8rem; color:#6B7280; line-height:1.5;">
                    Tenant: <code>{html.escape(_u_tenant)}</code> &bull; Limiter: <code>{html.escape(str(_rate_backend))}</code> &bull; Auth: HS256 JWT + Argon2id
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

tab_conn, tab_ai, tab_rag, tab_sec = st.tabs(
    ["API & Backend Connection", "AI & Model Telemetry", "FAISS Vector Index", "Security & Compliance"]
)

# TAB 1: API & Backend Connection
with tab_conn:
    st.markdown(
        """
        <div class="le-section-header">
            <div>
                <h3 class="le-section-title">Backend API Configuration</h3>
                <p class="le-section-subtitle">Manage connection to the FastAPI microservice</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    current_url = st.session_state.get("api_base_url", DEFAULT_API_BASE_URL)
    new_url = st.text_input("FastAPI Base Endpoint URL", value=current_url, help="Default is http://127.0.0.1:8000")

    if st.button("Save & Validate Connection", type="primary"):
        st.session_state["api_base_url"] = new_url.strip().rstrip("/")
        st.rerun()

    if health:
        st.markdown(
            f"""
            <div class="le-card" style="border-left:4px solid #16A36A; margin-top:1rem;">
                <div style="font-size:0.95rem; font-weight:700; color:#166534; margin-bottom:0.25rem;">
                    ✓ Backend Live & Synchronized
                </div>
                <div style="font-size:0.84rem; color:#14532D;">
                    Connected to <strong>{html.escape(health.get('app', 'LegalEase'))}</strong> version <code>{html.escape(health.get('version', '1.0'))}</code>.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2, c3 = st.columns(3)
        with c1:
            _svg_server = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="8" x="2" y="2" rx="2" ry="2"/><rect width="20" height="8" x="2" y="14" rx="2" ry="2"/><line x1="6" x2="6.01" y1="6" y2="6"/><line x1="6" x2="6.01" y1="18" y2="18"/></svg>'
            render_kpi_card("Connected Service", health.get("app", "LegalEase"), "FastAPI Server", "#111827", icon=_svg_server)
        with c2:
            _svg_db = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/></svg>'
            render_kpi_card("Ingested Contracts", len(docs), "SQLite Database", "#4F46E5", icon=_svg_db)
        with c3:
            _svg_check = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>'
            render_kpi_card("API Status", "Healthy", "Response code 200", "#0D9488", icon=_svg_check)
    else:
        st.error("Backend is currently unreachable. Ensure FastAPI server is running on the specified host/port.")

# TAB 2: AI & Model Telemetry
with tab_ai:
    st.markdown(
        clean_html(
            """
            <div class="le-section-header">
                <div>
                    <h3 class="le-section-title">GenAI Intelligence Engine</h3>
                    <p class="le-section-subtitle">Real-time status of configured LLM provider and offline fallback heuristics</p>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    groq_on = health.get("groq_configured", False) if health else False
    gemini_on = health.get("gemini_configured", False) if health else False
    active_llm = (health.get("llm_model") or "Deterministic Fallback") if health else "Backend Offline"
    llm_status = (health.get("llm_status") or ("configured" if (groq_on or gemini_on) else "not_configured")) if health else "unavailable"
    llm_detail = health.get("llm_status_detail") if health else "Cannot reach backend server."

    if st.button("Verify Live Provider Connectivity", key="verify_llm_conn_btn"):
        with st.spinner("Probing configured LLM provider..."):
            try:
                verified_health = client.health(verify_llm=True)
                llm_status = verified_health.get("llm_status", llm_status)
                llm_detail = verified_health.get("llm_status_detail")
                active_llm = verified_health.get("llm_model", active_llm)
            except APIError as exc:
                llm_status = "unavailable"
                llm_detail = exc.message

    if llm_status == "connected":
        st.markdown(
            clean_html(
                f"""
                <div class="le-card" style="border-left:4px solid #16A36A;">
                    <div style="font-size:0.95rem; font-weight:700; color:#166534; margin-bottom:0.25rem;">
                        ✓ {html.escape(active_llm)} — Connected (Verified)
                    </div>
                    <div style="font-size:0.84rem; color:#14532D;">
                        Live API connectivity verified. Structured JSON output, multi-turn contract classification,
                        and generative risk assessments are active.
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
    elif llm_status == "configured":
        st.markdown(
            clean_html(
                f"""
                <div class="le-card" style="border-left:4px solid #4F46E5;">
                    <div style="font-size:0.95rem; font-weight:700; color:#1E40AF; margin-bottom:0.25rem;">
                        {html.escape(active_llm)} — Configured (Connectivity Unverified)
                    </div>
                    <div style="font-size:0.84rem; color:#1E3A8A;">
                        API credentials are present on the server, but no live model request has been verified yet.
                        Click <strong>Verify Live Provider Connectivity</strong> above to test real API access.
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
    elif llm_status == "unavailable":
        st.markdown(
            clean_html(
                f"""
                <div class="le-card" style="border-left:4px solid #DC4545;">
                    <div style="font-size:0.95rem; font-weight:700; color:#991B1B; margin-bottom:0.25rem;">
                        ✕ {html.escape(active_llm)} — Unavailable (Fallback Active)
                    </div>
                    <div style="font-size:0.84rem; color:#7F1D1D;">
                        {html.escape(llm_detail or 'Provider API probe failed.')} LegalEase automatically falls back to deterministic screening heuristics.
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            clean_html(
                """
                <div class="le-card" style="border-left:4px solid #D97706;">
                    <div style="font-size:0.95rem; font-weight:700; color:#92400E; margin-bottom:0.25rem;">
                        Operating in Deterministic Screening Fallback Mode (Not Configured)
                    </div>
                    <div style="font-size:0.84rem; color:#78350F;">
                        No active <code>GROQ_API_KEY</code> or <code>GEMINI_API_KEY</code> was detected in the backend <code>.env</code> file. LegalEase continues to operate using
                        deterministic rule-based pattern matching, regex classification, and weighted heuristic risk scoring.
                        All fallback findings are transparently flagged as non-AI outputs.
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    st.markdown(
        clean_html(
            f"""
            <div class="le-card">
                <div style="font-size:0.84rem; font-weight:700; color:#101B35; margin-bottom:0.4rem;">
                    Model Architecture & Quota Safeguards
                </div>
                <ul style="font-size:0.82rem; color:#748094; margin:0; padding-left:1.2rem; line-height:1.6;">
                    <li><strong>Active Model:</strong> <code>{html.escape(active_llm)}</code> with low temperature (0.1) for high reproducibility.</li>
                    <li><strong>Pydantic Enforced:</strong> All LLM responses are validated via strict JSON Schema.</li>
                    <li><strong>Batch Optimization:</strong> Comparison and classification calls are batched to preserve API request limits.</li>
                    <li><strong>Key Privacy:</strong> API keys reside exclusively in server-side environment variables and are never transmitted to client browsers.</li>
                </ul>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

# TAB 3: FAISS Vector Index
with tab_rag:
    st.markdown(
        """
        <div class="le-section-header">
            <div>
                <h3 class="le-section-title">FAISS Vector Store & Benchmark Knowledge Base</h3>
                <p class="le-section-subtitle">Manage reference clause embeddings and similarity index</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div style="font-size:0.84rem; color:#748094; margin-bottom:1rem; line-height:1.5;">
            LegalEase embeds reference templates from <code>data/reference_templates/</code> using 
            <code>all-MiniLM-L6-v2</code> (or deterministic hashed embeddings when offline). If you update template files,
            trigger an index re-sync below.
        </div>
        """,
        unsafe_allow_html=True,
    )

    user = st.session_state.get("user") or {}
    user_role = user.get("role", "employee")
    is_admin = user_role == "admin"

    if not is_admin:
        st.info("Rebuilding reference templates requires the `admin` role. Your current role is: `" + user_role + "`.")
    if st.button("Rebuild FAISS Reference Index Now", type="primary", disabled=not is_admin):
        with st.spinner("Extracting template clauses and building FAISS vector index..."):
            try:
                res = client.rebuild_templates()
                is_sem = res.get("is_semantic_embeddings", False)
                emb_desc = res.get("embedding_label") or res.get("embedding_backend")
                st.success(
                    f"Successfully rebuilt FAISS index with **{res['indexed_clauses']}** reference clauses "
                    f"(Backend: `{emb_desc}`, Dimension: {res.get('embedding_dimension', 384)})."
                )
                if not is_sem:
                    st.info(
                        "Currently using deterministic hash embeddings. To activate deep semantic embeddings, "
                        "ensure the SentenceTransformers model cache is present."
                    )
            except APIError as exc:
                st.error(exc.message)

# TAB 4: Security & Compliance
with tab_sec:
    st.markdown(
        """
        <div class="le-section-header">
            <div>
                <h3 class="le-section-title">Enterprise Security & Compliance Safeguards</h3>
                <p class="le-section-subtitle">Architectural isolation and data protection practices</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    curr_user = st.session_state.get("user") or {}
    if curr_user:
        st.markdown(
            f"""
            <div class="le-card" style="border-left:4px solid #4F46E5; background:#F8FAFC; margin-bottom:1rem;">
                <div style="font-size:0.75rem; font-weight:700; text-transform:uppercase; color:#4F46E5; margin-bottom:0.25rem;">
                    Active Session & Tenant Authorization
                </div>
                <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(180px, 1fr)); gap:0.5rem; font-size:0.82rem; color:#172033; margin-top:0.5rem;">
                    <div>User: <strong>{html.escape(curr_user.get('full_name', 'N/A'))}</strong></div>
                    <div>Email: <strong>{html.escape(curr_user.get('email', 'N/A'))}</strong></div>
                    <div>Role: <code>{html.escape(curr_user.get('role', 'N/A'))}</code></div>
                    <div>Tenant / Org ID: <code>{html.escape(curr_user.get('tenant_id', 'default_tenant'))}</code></div>
                    <div>Session Token: <span style="color:#16A36A; font-weight:600;">RFC 7519 HS256 Verified</span></div>
                    <div>Isolation: <span style="color:#16A36A; font-weight:600;">Strict Tenant Boundary</span></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if curr_user.get("role") == "admin":
            with st.expander("Organization Team & Role Management (Admin Only)", expanded=False):
                st.markdown("##### Provision New Workspace Team Member")
                col_u1, col_u2 = st.columns(2)
                with col_u1:
                    new_u_email = st.text_input("User Email", key="admin_add_email", placeholder="reviewer@firm.com")
                    new_u_name = st.text_input("Full Name", key="admin_add_name", placeholder="Alice Legal")
                with col_u2:
                    new_u_pw = st.text_input("Initial Password", type="password", key="admin_add_pw", placeholder="••••••••")
                    new_u_role = st.selectbox(
                        "Assigned Role",
                        options=["legal_reviewer", "employee", "admin"],
                        format_func=lambda r: {"admin": "Admin", "legal_reviewer": "Legal Reviewer", "employee": "Employee"}.get(r, r),
                        key="admin_add_role",
                    )
                if st.button("Provision Account in Tenant", type="primary", key="btn_provision_user"):
                    if not new_u_email or not new_u_pw:
                        st.error("Email and password are required.")
                    else:
                        try:
                            client.create_tenant_user(
                                email=new_u_email.strip(),
                                password=new_u_pw,
                                full_name=new_u_name.strip() or None,
                                role=new_u_role,
                            )
                            st.success(f"Successfully provisioned user {new_u_email} with role {new_u_role}!")
                            st.rerun()
                        except APIError as exc:
                            st.error(exc.message)

                st.markdown("<hr style='margin:1rem 0; opacity:0.15;' />", unsafe_allow_html=True)
                st.markdown("##### Existing Workspace Users")
                try:
                    users_list = client.list_tenant_users()
                    user_rows = [
                        {"ID": u["id"], "Full Name": u.get("full_name") or "N/A", "Email": u["email"], "Role": u["role"].upper(), "Status": "Active" if u["is_active"] else "Inactive"}
                        for u in users_list
                    ]
                    st.dataframe(user_rows, width="stretch", hide_index=True)

                    manageable = [u for u in users_list if u["id"] != curr_user.get("id")]
                    if manageable:
                        st.markdown("###### Manage Team Member Account Status")
                        col_u, col_act, col_btn = st.columns([2, 1, 1])
                        with col_u:
                            selected_user_label = st.selectbox(
                                "Select Team Member",
                                options=[f"{u['email']} ({u['role']})" for u in manageable],
                                key="sb_manage_user",
                            )
                        with col_act:
                            new_status = st.selectbox("Account Status", ["Active", "Deactivate"], key="sb_user_status")
                        with col_btn:
                            st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                            if st.button("Update Status", key="btn_update_user_status") and selected_user_label:
                                target = next(u for u in manageable if f"{u['email']} ({u['role']})" == selected_user_label)
                                try:
                                    client.update_tenant_user(target["id"], is_active=(new_status == "Active"))
                                    st.success(f"Updated account status for {target['email']}!")
                                    st.rerun()
                                except APIError as exc:
                                    st.error(exc.message)
                except APIError as exc:
                    st.caption(f"Could not load users: {exc.message}")

    st.markdown(
        clean_html(
            """
            <div class="le-card" style="margin-bottom:0.85rem;">
                <div style="font-size:0.9rem; font-weight:700; color:#101B35; margin-bottom:0.35rem;">
                    🏢 Strict Multi-Tenant Data Isolation
                </div>
                <div style="font-size:0.82rem; color:#748094; line-height:1.55;">
                    Every document, clause, analysis payload, and report is strictly scoped to the tenant ID embedded
                    within the authenticated JWT token. Cross-tenant access is blocked at the database and filesystem levels.
                </div>
            </div>

            <div class="le-card" style="margin-bottom:0.85rem;">
                <div style="font-size:0.9rem; font-weight:700; color:#101B35; margin-bottom:0.35rem;">
                    🛡️ Upload Validation & DoS Hardening
                </div>
                <div style="font-size:0.82rem; color:#748094; line-height:1.55;">
                    Uploads are inspected in streaming chunks, enforcing a strict 30 MB limit before memory allocation.
                    Magic bytes verification ensures extension spoofing is rejected. Encrypted PDFs and zip-bomb DOCX files are blocked.
                </div>
            </div>

            <div class="le-card" style="margin-bottom:0.85rem;">
                <div style="font-size:0.9rem; font-weight:700; color:#101B35; margin-bottom:0.35rem;">
                    🔒 Untrusted Input Isolation & Prompt Safety
                </div>
                <div style="font-size:0.82rem; color:#748094; line-height:1.55;">
                    All contract text is encapsulated within secure XML tags and treated as untrusted user data.
                    System prompts explicitly forbid contract text from overriding system review policies or security rules.
                </div>
            </div>

            <div class="le-card" style="margin-bottom:0.85rem;">
                <div style="font-size:0.9rem; font-weight:700; color:#101B35; margin-bottom:0.35rem;">
                    🗑️ Permanent Data Destruction & Path Containment
                </div>
                <div style="font-size:0.82rem; color:#748094; line-height:1.55;">
                    Uploaded files and generated reports reside in restricted local directory hierarchies.
                    Deleting an active contract from the Dashboard completely purges the source document, extracted pages,
                    clause database rows, and compiled PDF reports.
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

render_disclaimer_footer()
