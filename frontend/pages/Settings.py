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

# ── Stitch Header: Enterprise Administration / Settings ───────────────────────
_verified_health = st.session_state.get("settings_verified_health")
_eff_health = _verified_health if _verified_health is not None else health

h_col_l, h_col_pill, h_col_btn = st.columns([3.2, 1.1, 1.35])
with h_col_l:
    st.markdown(
        clean_html(
            """
            <div style="padding-bottom:0.25rem;">
                <div style="font-size:0.72rem; font-weight:700; letter-spacing:0.08em; text-transform:uppercase; color:#4F46E5; margin-bottom:0.2rem;">
                    ENTERPRISE ADMINISTRATION &nbsp;/&nbsp; <span style="color:#4F46E5;">SETTINGS</span>
                </div>
                <h1 style="margin:0; font-size:1.65rem; font-weight:800; color:#111827; letter-spacing:-0.025em; line-height:1.15;">
                    Settings &amp; System Administration
                </h1>
                <p style="margin:0.25rem 0 0 0; font-size:0.84rem; color:#6B7280;">
                    Manage backend connectivity, AI provider routing, vector indexing, security posture, and workspace access.
                </p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
with h_col_pill:
    _h_live = _eff_health is not None
    _dot_c = "#16A34A" if _h_live else "#DC2626"
    _pill_txt = "Backend Live" if _h_live else "Offline"
    st.markdown(
        clean_html(
            f"""
            <div style="display:flex; justify-content:flex-end; align-items:center; padding-top:1.1rem;">
                <span style="display:inline-flex; align-items:center; gap:0.4rem; background:#FFFFFF; border:1px solid #E5E7EB; border-radius:999px; padding:0.35rem 0.8rem; font-size:0.75rem; font-weight:600; color:#111827; box-shadow:0 1px 2px rgba(17,24,39,0.03);">
                    <span style="width:7px; height:7px; border-radius:50%; background:{_dot_c}; display:inline-block;"></span>
                    {_pill_txt}
                </span>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
with h_col_btn:
    st.markdown("<div style='height:0.95rem;'></div>", unsafe_allow_html=True)
    if st.button("Verify Live Connectivity", type="primary", width="stretch", key="hdr_verify_conn_btn"):
        with st.spinner("Probing backend & LLM provider..."):
            try:
                st.session_state["settings_verified_health"] = client.health(verify_llm=True)
                st.rerun()
            except APIError as exc:
                st.error(f"Connectivity check failed: {exc.message}")

st.markdown("<div style='border-bottom:1px solid #E5E7EB; margin:0.65rem 0 1.1rem 0;'></div>", unsafe_allow_html=True)

# ── Stitch 2x2 Enterprise Administration Bento Grid ───────────────────────────
_active_llm = (_eff_health.get("llm_model") or "Deterministic Fallback") if _eff_health else "Backend Offline"
_llm_st = str((_eff_health.get("llm_status") if _eff_health else "unavailable") or "configured").lower()
_groq_on = bool(_eff_health.get("groq_configured")) if _eff_health else False
_gemini_on = bool(_eff_health.get("gemini_configured")) if _eff_health else False
_curr_user = st.session_state.get("user") or {}
_u_role = str(_curr_user.get("role", "employee")).replace("_", " ").title()
_u_email = str(_curr_user.get("email", "N/A"))
_u_tenant = str(_curr_user.get("tenant_id", "default_tenant"))
_max_mb = (_eff_health or {}).get("max_upload_size_mb", 30)
_rate_backend = (_eff_health or {}).get("rate_limiter_backend", "inmemory")
_api_url = st.session_state.get("api_base_url", DEFAULT_API_BASE_URL)
_analyzed_cnt = sum(1 for d in docs if d.get("processing_status") == "analyzed")
_queue_cnt = sum(1 for d in docs if d.get("processing_status") in {"queued", "processing"})
_observed_emb = next((d.get("embedding_backend") for d in docs if d.get("embedding_backend")), None)

b1_l, b1_r = st.columns(2, gap="medium")
with b1_l:
    _h_ok = _eff_health is not None
    _h_bg = "#ECFDF5" if _h_ok else "#FEF2F2"
    _h_fg = "#065F46" if _h_ok else "#991B1B"
    _h_txt = "All Systems Operational" if _h_ok else "Backend Offline"
    _gw_status = str((_eff_health or {}).get("status", "offline")).upper()
    _app_ver = (_eff_health or {}).get("version", "0.1.0")
    st.markdown(
        clean_html(
            f"""
            <div class="le-card" style="background:#FFFFFF; padding:1.35rem; margin-bottom:0.9rem; border-radius:14px;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:1rem;">
                    <div>
                        <div style="font-size:1rem; font-weight:700; color:#111827;">Backend Health Status</div>
                        <div style="font-size:0.78rem; color:#6B7280; margin-top:0.15rem;">Real-time core infrastructure &amp; worker telemetry</div>
                    </div>
                    <span style="font-size:0.72rem; font-weight:700; background:{_h_bg}; color:{_h_fg}; padding:0.25rem 0.65rem; border-radius:999px;">&#8226; {_h_txt}</span>
                </div>
                <div style="display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:0.75rem; margin-bottom:0.9rem;">
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.85rem;">
                        <div style="font-size:0.74rem; font-weight:600; color:#6B7280; margin-bottom:0.35rem;">API Gateway</div>
                        <div style="font-size:1.15rem; font-weight:800; color:#111827;">{html.escape(_gw_status)}</div>
                        <div style="font-size:0.72rem; color:#16A34A; font-weight:600; margin-top:0.2rem;">FastAPI v{html.escape(str(_app_ver))}</div>
                    </div>
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.85rem;">
                        <div style="font-size:0.74rem; font-weight:600; color:#6B7280; margin-bottom:0.35rem;">Document Vault</div>
                        <div style="font-size:1.15rem; font-weight:800; color:#111827;">{len(docs)} docs</div>
                        <div style="font-size:0.72rem; color:#6B7280; margin-top:0.2rem;">{_analyzed_cnt} analyzed · {_queue_cnt} active</div>
                    </div>
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.85rem;">
                        <div style="font-size:0.74rem; font-weight:600; color:#6B7280; margin-bottom:0.35rem;">Rate Limiter</div>
                        <div style="font-size:1.15rem; font-weight:800; color:#111827;">{html.escape(str(_rate_backend))}</div>
                        <div style="font-size:0.72rem; color:#0D9488; font-weight:600; margin-top:0.2rem;">Max upload {_max_mb} MB</div>
                    </div>
                </div>
                <div style="background:#F8FAFC; border-radius:8px; padding:0.55rem 0.8rem; display:flex; justify-content:space-between; font-size:0.75rem; color:#6B7280;">
                    <span>Endpoint: <code>{html.escape(_api_url)}</code></span>
                    <span>Status: <strong>{html.escape(_gw_status)}</strong></span>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

with b1_r:
    _groq_badge = ("Connected" if _llm_st == "connected" and "groq" in _active_llm.lower() else ("Configured" if _groq_on else "Not Configured"))
    _groq_bg = "#ECFDF5" if _groq_on else "#F3F4F6"
    _groq_fg = "#065F46" if _groq_on else "#6B7280"
    _gem_badge = ("Configured" if _gemini_on else "Not Configured")
    _gem_bg = "#EEF2FF" if _gemini_on else "#F3F4F6"
    _gem_fg = "#4F46E5" if _gemini_on else "#6B7280"
    st.markdown(
        clean_html(
            f"""
            <div class="le-card" style="background:#FFFFFF; padding:1.35rem; margin-bottom:0.9rem; border-radius:14px;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:1rem;">
                    <div>
                        <div style="font-size:1rem; font-weight:700; color:#111827;">Active LLM Provider</div>
                        <div style="font-size:0.78rem; color:#6B7280; margin-top:0.15rem;">Primary inference routing &amp; deterministic fallback</div>
                    </div>
                    <span style="font-size:0.72rem; font-weight:700; background:#EEF2FF; color:#4F46E5; padding:0.25rem 0.65rem; border-radius:999px;">{html.escape(_llm_st.title())}</span>
                </div>
                <div style="display:flex; flex-direction:column; gap:0.6rem;">
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.7rem 0.85rem; display:flex; justify-content:space-between; align-items:center;">
                        <div style="display:flex; align-items:center; gap:0.65rem;">
                            <div style="width:32px; height:32px; border-radius:8px; background:#EEF2FF; color:#4F46E5; font-size:0.72rem; font-weight:800; display:flex; align-items:center; justify-content:center;">GQ</div>
                            <div>
                                <div style="font-size:0.84rem; font-weight:700; color:#111827;">Groq (Primary)</div>
                                <div style="font-size:0.72rem; color:#6B7280;"><code>{html.escape(_active_llm if 'groq' in _active_llm.lower() else 'Groq API')}</code></div>
                            </div>
                        </div>
                        <span style="font-size:0.72rem; font-weight:700; background:{_groq_bg}; color:{_groq_fg}; padding:0.2rem 0.6rem; border-radius:999px;">{_groq_badge}</span>
                    </div>
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.7rem 0.85rem; display:flex; justify-content:space-between; align-items:center;">
                        <div style="display:flex; align-items:center; gap:0.65rem;">
                            <div style="width:32px; height:32px; border-radius:8px; background:#CCFBF1; color:#0D9488; font-size:0.72rem; font-weight:800; display:flex; align-items:center; justify-content:center;">GM</div>
                            <div>
                                <div style="font-size:0.84rem; font-weight:700; color:#111827;">Google Gemini (Secondary)</div>
                                <div style="font-size:0.72rem; color:#6B7280;"><code>{html.escape(_active_llm if 'gemini' in _active_llm.lower() else 'Gemini API')}</code></div>
                            </div>
                        </div>
                        <span style="font-size:0.72rem; font-weight:700; background:{_gem_bg}; color:{_gem_fg}; padding:0.2rem 0.6rem; border-radius:999px;">{_gem_badge}</span>
                    </div>
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.7rem 0.85rem; display:flex; justify-content:space-between; align-items:center;">
                        <div style="display:flex; align-items:center; gap:0.65rem;">
                            <div style="width:32px; height:32px; border-radius:8px; background:#F3F4F6; color:#374151; font-size:0.72rem; font-weight:800; display:flex; align-items:center; justify-content:center;">DF</div>
                            <div>
                                <div style="font-size:0.84rem; font-weight:700; color:#111827;">Deterministic Fallback</div>
                                <div style="font-size:0.72rem; color:#6B7280;">Rule-based regex &amp; weighted scoring</div>
                            </div>
                        </div>
                        <span style="font-size:0.72rem; font-weight:700; background:#ECFDF5; color:#065F46; padding:0.2rem 0.6rem; border-radius:999px;">Standby Ready</span>
                    </div>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

b2_l, b2_r = st.columns(2, gap="medium")
with b2_l:
    _emb_badge = html.escape(_observed_emb) if _observed_emb else "Architecture Spec"
    _emb_bg = "#ECFDF5" if _observed_emb else "#F3F4F6"
    _emb_fg = "#065F46" if _observed_emb else "#374151"
    st.markdown(
        clean_html(
            f"""
            <div class="le-card" style="background:#FFFFFF; padding:1.35rem; margin-bottom:1rem; border-radius:14px;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:1rem;">
                    <div>
                        <div style="font-size:1rem; font-weight:700; color:#111827;">Embedding Model &amp; Vector Index Status</div>
                        <div style="font-size:0.78rem; color:#6B7280; margin-top:0.15rem;">FAISS semantic retrieval &amp; clause indexing</div>
                    </div>
                    <span style="font-size:0.72rem; font-weight:700; background:{_emb_bg}; color:{_emb_fg}; padding:0.25rem 0.65rem; border-radius:999px;">{_emb_badge}</span>
                </div>
                <div style="display:flex; align-items:center; gap:1rem; margin-bottom:0.85rem;">
                    <div style="flex-shrink:0;">
                        <svg width="96" height="96" viewBox="0 0 100 100">
                            <circle cx="50" cy="50" r="38" fill="none" stroke="#EEF2FF" stroke-width="10"/>
                            <circle cx="50" cy="50" r="38" fill="none" stroke="#4F46E5" stroke-width="10" stroke-dasharray="195 240" stroke-linecap="round" transform="rotate(-90 50 50)"/>
                            <text x="50" y="48" text-anchor="middle" font-size="16" font-weight="800" fill="#111827">384d</text>
                            <text x="50" y="63" text-anchor="middle" font-size="9" font-weight="600" fill="#6B7280">FAISS</text>
                        </svg>
                    </div>
                    <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.6rem; flex:1;">
                        <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.65rem;">
                            <div style="font-size:0.66rem; font-weight:700; text-transform:uppercase; color:#6B7280;">Embedding Model</div>
                            <div style="font-size:0.8rem; font-weight:700; color:#111827; margin-top:0.15rem;"><code>all-MiniLM-L6-v2</code></div>
                        </div>
                        <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.65rem;">
                            <div style="font-size:0.66rem; font-weight:700; text-transform:uppercase; color:#6B7280;">Observed Backend</div>
                            <div style="font-size:0.8rem; font-weight:700; color:#111827; margin-top:0.15rem;">{html.escape(_observed_emb or 'Not probed yet')}</div>
                        </div>
                        <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.65rem;">
                            <div style="font-size:0.66rem; font-weight:700; text-transform:uppercase; color:#6B7280;">Index Engine</div>
                            <div style="font-size:0.8rem; font-weight:700; color:#111827; margin-top:0.15rem;">FAISS Flat / L2</div>
                        </div>
                        <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.65rem;">
                            <div style="font-size:0.66rem; font-weight:700; text-transform:uppercase; color:#6B7280;">Template Source</div>
                            <div style="font-size:0.8rem; font-weight:700; color:#111827; margin-top:0.15rem;"><code>reference_templates/</code></div>
                        </div>
                    </div>
                </div>
                <div style="font-size:0.74rem; color:#6B7280; border-top:1px solid #F3F4F6; padding-top:0.55rem;">
                    Use the <em>FAISS Vector Index</em> tab below to rebuild and verify live vector counts.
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
            <div class="le-card" style="background:#FFFFFF; padding:1.35rem; margin-bottom:1rem; border-radius:14px;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:1rem;">
                    <div>
                        <div style="font-size:1rem; font-weight:700; color:#111827;">Security Posture Summary</div>
                        <div style="font-size:0.78rem; color:#6B7280; margin-top:0.15rem;">Authentication, tenant isolation &amp; data governance</div>
                    </div>
                    <span style="font-size:0.72rem; font-weight:700; background:#ECFDF5; color:#065F46; padding:0.25rem 0.65rem; border-radius:999px;">{html.escape(_u_role)}</span>
                </div>
                <div style="display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:0.6rem;">
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.7rem;">
                        <div style="font-size:0.76rem; font-weight:700; color:#111827;">JWT Auth</div>
                        <div style="font-size:0.72rem; color:#0D9488; font-weight:600; margin-top:0.2rem;">HS256 Active</div>
                    </div>
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.7rem;">
                        <div style="font-size:0.76rem; font-weight:700; color:#111827;">Password Hash</div>
                        <div style="font-size:0.72rem; color:#0D9488; font-weight:600; margin-top:0.2rem;">Argon2id</div>
                    </div>
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.7rem;">
                        <div style="font-size:0.76rem; font-weight:700; color:#111827;">Tenant Scope</div>
                        <div style="font-size:0.72rem; color:#4F46E5; font-weight:600; margin-top:0.2rem;">Strict Isolation</div>
                    </div>
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.7rem;">
                        <div style="font-size:0.76rem; font-weight:700; color:#111827;">Rate Limiter</div>
                        <div style="font-size:0.72rem; color:#6B7280; font-weight:600; margin-top:0.2rem;">{html.escape(str(_rate_backend))}</div>
                    </div>
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.7rem;">
                        <div style="font-size:0.76rem; font-weight:700; color:#111827;">RBAC Role</div>
                        <div style="font-size:0.72rem; color:#6B7280; font-weight:600; margin-top:0.2rem;">{html.escape(_u_role)}</div>
                    </div>
                    <div style="background:#F8FAFC; border:1px solid #F1F5F9; border-radius:10px; padding:0.7rem;">
                        <div style="font-size:0.76rem; font-weight:700; color:#111827;">Session User</div>
                        <div style="font-size:0.72rem; color:#6B7280; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; margin-top:0.2rem;">{html.escape(_u_email)}</div>
                    </div>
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
    _conn_is_admin = (_curr_user.get("role") == "admin")
    new_url = st.text_input(
        "FastAPI Base Endpoint URL",
        value=current_url,
        help="Default is http://127.0.0.1:8000 (Admin role required to override)",
        disabled=not _conn_is_admin,
        autocomplete="url",
    )

    if _conn_is_admin:
        if st.button("Save & Validate Connection", type="primary"):
            st.session_state["api_base_url"] = new_url.strip().rstrip("/")
            st.rerun()
    else:
        st.caption("Backend endpoint configuration is managed by your workspace administrator.")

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
                    <div>User: <strong>{html.escape(curr_user.get('full_name') or 'N/A')}</strong></div>
                    <div>Email: <strong>{html.escape(curr_user.get('email') or 'N/A')}</strong></div>
                    <div>Role: <code>{html.escape(curr_user.get('role') or 'N/A')}</code></div>
                    <div>Tenant / Org ID: <code>{html.escape(curr_user.get('tenant_id') or 'default_tenant')}</code></div>
                    <div>Session Token: <span style="color:#16A36A; font-weight:600;">RFC 7519 HS256 Verified</span></div>
                    <div>Isolation: <span style="color:#16A36A; font-weight:600;">Strict Tenant Boundary</span></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if curr_user:
            with st.expander("Account Password Rotation", expanded=False):
                if st.toggle("Open password rotation form", key="toggle_cp_form"):
                    with st.form("settings_change_pw_form", clear_on_submit=True):
                        cp_cur = st.text_input("Current Password", type="password", placeholder="Enter current password", autocomplete="current-password")
                        cp_new = st.text_input("New Password (minimum 8 characters)", type="password", placeholder="At least 8 characters", autocomplete="new-password")
                        cp_conf = st.text_input("Confirm New Password", type="password", placeholder="Re-enter new password", autocomplete="new-password")
                        if st.form_submit_button("Update Password", type="primary"):
                            if not cp_cur or not cp_new:
                                st.error("All password fields are required.")
                            elif cp_new != cp_conf:
                                st.error("New password and confirmation do not match.")
                            elif len(cp_new) < 8:
                                st.error("New password must be at least 8 characters long.")
                            else:
                                try:
                                    cp_res = client.change_password(cp_cur, cp_new)
                                    if cp_res.get("access_token"):
                                        st.session_state["auth_token"] = cp_res["access_token"]
                                        client.set_token(cp_res["access_token"])
                                    st.success("Password updated and prior session tokens revoked.")
                                except APIError as exc:
                                    st.error(exc.message)

        if curr_user.get("role") == "admin":
            with st.expander("Organization Team & Role Management (Admin Only)", expanded=False):
                if st.toggle("Provision new workspace team member", key="toggle_add_user_form"):
                    st.markdown("##### Provision New Workspace Team Member")
                    with st.form("admin_provision_user_form", clear_on_submit=True):
                        col_u1, col_u2 = st.columns(2)
                        with col_u1:
                            new_u_email = st.text_input("User Email", key="admin_add_email", placeholder="reviewer@firm.com", autocomplete="off")
                            new_u_name = st.text_input("Full Name", key="admin_add_name", placeholder="Alice Legal", autocomplete="off")
                        with col_u2:
                            new_u_pw = st.text_input("Initial Password", type="password", key="admin_add_pw", placeholder="••••••••", autocomplete="new-password")
                            new_u_role = st.selectbox(
                                "Assigned Role",
                                options=["legal_reviewer", "employee", "admin"],
                                format_func=lambda r: {"admin": "Admin", "legal_reviewer": "Legal Reviewer", "employee": "Employee"}.get(r, r),
                                key="admin_add_role",
                            )
                        if st.form_submit_button("Provision Account in Tenant", type="primary"):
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
                <div style="font-size:0.9rem; font-weight:700; color:#111827; margin-bottom:0.35rem;">
                    Strict Multi-Tenant Data Isolation
                </div>
                <div style="font-size:0.82rem; color:#6B7280; line-height:1.55;">
                    Every document, clause, analysis payload, and report is strictly scoped to the tenant ID embedded
                    within the authenticated JWT token. Cross-tenant access is blocked at the database and filesystem levels.
                </div>
            </div>

            <div class="le-card" style="margin-bottom:0.85rem;">
                <div style="font-size:0.9rem; font-weight:700; color:#111827; margin-bottom:0.35rem;">
                    Upload Validation &amp; DoS Hardening
                </div>
                <div style="font-size:0.82rem; color:#6B7280; line-height:1.55;">
                    Uploads are inspected in streaming chunks, enforcing a strict 30 MB limit before memory allocation.
                    Magic bytes verification ensures extension spoofing is rejected. Encrypted PDFs and zip-bomb DOCX files are blocked.
                </div>
            </div>

            <div class="le-card" style="margin-bottom:0.85rem;">
                <div style="font-size:0.9rem; font-weight:700; color:#111827; margin-bottom:0.35rem;">
                    Untrusted Input Isolation &amp; Prompt Safety
                </div>
                <div style="font-size:0.82rem; color:#6B7280; line-height:1.55;">
                    All contract text is encapsulated within secure XML tags and treated as untrusted user data.
                    System prompts explicitly forbid contract text from overriding system review policies or security rules.
                </div>
            </div>

            <div class="le-card" style="margin-bottom:0.85rem;">
                <div style="font-size:0.9rem; font-weight:700; color:#111827; margin-bottom:0.35rem;">
                    Permanent Data Destruction &amp; Path Containment
                </div>
                <div style="font-size:0.82rem; color:#6B7280; line-height:1.55;">
                    Uploaded files and generated reports reside in restricted local directory hierarchies.
                    Deleting an active contract from the Dashboard completely purges the source document, extracted pages,
                    clause database rows, and compiled PDF reports.
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

# ── Stitch Bottom Section: User Roles & Account Management ───────────────────
st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
_curr_u = st.session_state.get("user") or {}
_is_admin_view = _curr_u.get("role") == "admin"

if _is_admin_view:
    try:
        _team = client.list_tenant_users()
    except APIError:
        _team = [_curr_u] if _curr_u else []
else:
    _team = [_curr_u] if _curr_u else []

_role_rows_html = []
for _m in _team[:10]:
    _m_name = str(_m.get("full_name") or _m.get("email") or "User")
    _m_email = str(_m.get("email") or "N/A")
    _m_role = str(_m.get("role") or "employee").replace("_", " ").title()
    _m_active = bool(_m.get("is_active", True))
    _parts = [p for p in _m_name.split() if p]
    _ini = "".join(p[0].upper() for p in _parts[:2]) if _parts else "U"
    _st_bg = "#ECFDF5" if _m_active else "#FEF2F2"
    _st_fg = "#065F46" if _m_active else "#991B1B"
    _st_lbl = "Active" if _m_active else "Inactive"
    _role_rows_html.append(
        f"""
        <tr style="border-bottom:1px solid #F3F4F6;">
            <td style="padding:0.7rem 0.5rem;">
                <div style="display:flex; align-items:center; gap:0.65rem;">
                    <div style="width:30px; height:30px; border-radius:50%; background:#EEF2FF; color:#4F46E5; font-size:0.72rem; font-weight:700; display:flex; align-items:center; justify-content:center; flex-shrink:0;">{html.escape(_ini)}</div>
                    <div>
                        <div style="font-size:0.84rem; font-weight:700; color:#111827;">{html.escape(_m_name)}</div>
                        <div style="font-size:0.72rem; color:#6B7280;">{html.escape(_m_email)}</div>
                    </div>
                </div>
            </td>
            <td style="padding:0.7rem 0.5rem;"><span style="background:#EEF2FF; color:#4F46E5; font-size:0.72rem; font-weight:700; padding:0.18rem 0.55rem; border-radius:6px;">{html.escape(_m_role)}</span></td>
            <td style="padding:0.7rem 0.5rem; font-size:0.78rem; color:#6B7280;"><code>{html.escape(str(_m.get('tenant_id') or _u_tenant))}</code></td>
            <td style="padding:0.7rem 0.5rem;"><span style="background:{_st_bg}; color:{_st_fg}; font-size:0.72rem; font-weight:700; padding:0.18rem 0.55rem; border-radius:999px;">&#8226; {_st_lbl}</span></td>
        </tr>
        """
    )

st.markdown(
    clean_html(
        f"""
        <div class="le-card" style="background:#FFFFFF; padding:1.35rem; border-radius:14px; margin-bottom:1rem;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.85rem;">
                <div>
                    <div style="font-size:1rem; font-weight:700; color:#111827;">User Roles &amp; Account Management</div>
                    <div style="font-size:0.78rem; color:#6B7280; margin-top:0.15rem;">
                        {'Live workspace directory for tenant administrators (manage members in Security &amp; Compliance tab)' if _is_admin_view else 'Your active workspace role and tenant scope'}
                    </div>
                </div>
                <span style="font-size:0.72rem; font-weight:700; background:#F3F4F6; color:#374151; padding:0.25rem 0.65rem; border-radius:999px;">{len(_team)} Member(s)</span>
            </div>
            <div style="overflow-x:auto;">
                <table style="width:100%; border-collapse:collapse; text-align:left;">
                    <thead>
                        <tr style="border-bottom:1px solid #E5E7EB; font-size:0.68rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#6B7280;">
                            <th style="padding:0.5rem;">User</th>
                            <th style="padding:0.5rem;">Role</th>
                            <th style="padding:0.5rem;">Tenant Scope</th>
                            <th style="padding:0.5rem;">Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(_role_rows_html)}
                    </tbody>
                </table>
            </div>
        </div>
        """
    ),
    unsafe_allow_html=True,
)

render_disclaimer_footer()
