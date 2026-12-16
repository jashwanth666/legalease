# Main Streamlit application entrypoint registering all 8 LegalEase SaaS pages.

from pathlib import Path
import sys

import streamlit as st


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from frontend.components.risk_cards import clean_html
from frontend.components.sidebar import CUSTOM_CSS, get_api_client
from frontend.utils.api_client import APIError, LegalEaseAPIClient


# --- Session persistence across browser reloads -------------------------------------------
# A page reload starts a new Streamlit session with empty session_state. The JWT is therefore
# mirrored into a first-party browser cookie and restored on the next session. The backend
# still validates it on every request (/api/auth/me below), and sign-out revokes it server-side.
SESSION_COOKIE = "le_session"
SESSION_COOKIE_MAX_AGE = 24 * 60 * 60  # matches the backend's default 24 h token lifetime


def _restore_session_from_cookie() -> None:
    if st.session_state.get("auth_token") or st.session_state.get("signed_out"):
        return
    try:
        saved = st.context.cookies.get(SESSION_COOKIE)
    except Exception:
        saved = None
    if saved:
        st.session_state["auth_token"] = saved


def _sync_session_cookie() -> None:
    """Write or delete the browser cookie so it mirrors the current auth state."""
    token = st.session_state.get("auth_token")
    if token:
        if st.session_state.get("_cookie_token") == token:
            return
        st.session_state["_cookie_token"] = token
        js = (
            f"const secure = location.protocol === 'https:' ? '; Secure' : '';"
            f"document.cookie = '{SESSION_COOKIE}=' + encodeURIComponent({token!r}) + "
            f"'; Path=/; Max-Age={SESSION_COOKIE_MAX_AGE}; SameSite=Strict' + secure;"
        )
    else:
        if not st.session_state.pop("_cookie_token", None) and not st.context.cookies.get(SESSION_COOKIE):
            return
        js = f"document.cookie = '{SESSION_COOKIE}=; Path=/; Max-Age=0; SameSite=Strict';"
    st.html(f"<script>{js}</script>", unsafe_allow_javascript=True, width="content")


_restore_session_from_cookie()

is_authenticated = bool(st.session_state.get("auth_token"))
st.set_page_config(
    page_title="LegalEase | Enterprise Legal AI",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded" if is_authenticated else "collapsed",
)


LOGIN_CSS = """
<style>
[data-testid="stSidebar"],
[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"],
header[data-testid="stHeader"] {
    display: none !important;
}

.stApp {
    background-color: #F5F7FB !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

[data-testid="stMainBlockContainer"],
.block-container {
    max-width: 1120px !important;
    padding: 2.25rem 1.5rem !important;
    margin: 0 auto !important;
}

/* Left Branding Panel */
.le-brand-panel {
    position: relative;
    overflow: hidden;
    background: linear-gradient(155deg, #0B0F19 0%, #111827 58%, #1E1B4B 100%);
    border-radius: 16px;
    padding: 2.6rem 2.4rem;
    color: #F8FAFC;
    min-height: 600px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    box-shadow: 0 20px 45px rgba(16, 27, 53, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.08);
}

.le-brand-glow {
    position: absolute;
    top: -90px;
    right: -90px;
    width: 300px;
    height: 300px;
    background: radial-gradient(circle, rgba(53, 106, 230, 0.28) 0%, rgba(53, 106, 230, 0) 70%);
    pointer-events: none;
}

.le-brand-geo {
    position: absolute;
    bottom: -20px;
    right: -20px;
    opacity: 0.12;
    pointer-events: none;
}

.le-brand-logo {
    display: inline-flex;
    align-items: center;
    gap: 0.65rem;
    margin-bottom: 2rem;
}

.le-brand-icon {
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: rgba(53, 106, 230, 0.22);
    border: 1px solid rgba(147, 197, 253, 0.28);
    display: flex;
    align-items: center;
    justify-content: center;
}

.le-brand-name {
    font-size: 1.15rem;
    font-weight: 700;
    color: #FFFFFF;
    letter-spacing: -0.01em;
}

.le-brand-headline {
    font-size: 2rem;
    font-weight: 800;
    line-height: 1.2;
    letter-spacing: -0.025em;
    color: #FFFFFF;
    margin: 0 0 0.85rem 0;
}

.le-brand-desc {
    font-size: 0.94rem;
    line-height: 1.6;
    color: #CBD5E1;
    margin: 0 0 2rem 0;
    max-width: 440px;
}

.le-feature-list {
    display: flex;
    flex-direction: column;
    gap: 0.9rem;
}

.le-feature-item {
    display: flex;
    align-items: flex-start;
    gap: 0.85rem;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 0.85rem 1rem;
}

.le-feature-icon {
    width: 32px;
    height: 32px;
    border-radius: 8px;
    background: rgba(53, 106, 230, 0.2);
    color: #93C5FD;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}

.le-feature-title {
    font-size: 0.88rem;
    font-weight: 600;
    color: #FFFFFF;
    margin-bottom: 0.15rem;
}

.le-feature-sub {
    font-size: 0.78rem;
    color: #94A3B8;
    line-height: 1.4;
}

.le-brand-footer {
    margin-top: 2rem;
    padding-top: 1.1rem;
    border-top: 1px solid rgba(255, 255, 255, 0.1);
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 0.78rem;
    color: #94A3B8;
}

/* Right Authentication Card */
div[data-testid="column"]:nth-of-type(2) > div[data-testid="stVerticalBlock"] {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 14px;
    padding: 2.25rem 2.2rem;
    box-shadow: 0 12px 32px rgba(16, 27, 53, 0.06);
}

.le-auth-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.78rem;
    font-weight: 700;
    color: #101B35;
    background: #F1F5F9;
    padding: 0.3rem 0.75rem;
    border-radius: 999px;
    margin-bottom: 1rem;
}

.le-auth-heading {
    font-size: 1.65rem;
    font-weight: 800;
    color: #101B35;
    letter-spacing: -0.02em;
    margin: 0 0 0.3rem 0;
}

.le-auth-sub {
    font-size: 0.88rem;
    color: #64748B;
    margin: 0 0 1.45rem 0;
}

.le-input-label {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.8rem;
    font-weight: 600;
    color: #1E293B;
    margin-bottom: 0.3rem;
}

div[data-baseweb="input"] {
    background: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 10px !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}

div[data-baseweb="input"]:focus-within {
    border-color: #4F46E5 !important;
    box-shadow: 0 0 0 3px rgba(53, 106, 230, 0.14) !important;
}

div[data-baseweb="input"] input {
    color: #111827 !important;
    font-size: 0.9rem !important;
}

div[data-baseweb="input"] input:-webkit-autofill,
div[data-baseweb="input"] input:-webkit-autofill:hover,
div[data-baseweb="input"] input:-webkit-autofill:focus,
div[data-baseweb="input"] input:-webkit-autofill:active {
    -webkit-box-shadow: 0 0 0 1000px #FFFFFF inset !important;
    -webkit-text-fill-color: #111827 !important;
    caret-color: #111827 !important;
    transition: background-color 5000s ease-in-out 0s;
}

[data-testid="stForm"] {
    border: none !important;
    padding: 0 !important;
}

.stButton button[kind="primary"] {
    background-color: #4F46E5 !important;
    border: 1px solid #4F46E5 !important;
    border-radius: 10px !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    font-size: 0.92rem !important;
    padding: 0.6rem 1.25rem !important;
    transition: background-color 0.2s ease, box-shadow 0.2s ease !important;
}

.stButton button[kind="primary"]:hover {
    background-color: #2655C4 !important;
    border-color: #2655C4 !important;
    box-shadow: 0 6px 16px rgba(53, 106, 230, 0.25) !important;
}

.stButton button[kind="secondary"] {
    background: transparent !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 10px !important;
    color: #101B35 !important;
    font-weight: 600 !important;
    font-size: 0.86rem !important;
    padding: 0.5rem 1rem !important;
}

.stButton button[kind="secondary"]:hover {
    background: #F8FAFC !important;
    border-color: #CBD5E1 !important;
    color: #356AE6 !important;
}

.le-or-divider {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin: 1rem 0;
    color: #94A3B8;
    font-size: 0.75rem;
    font-weight: 600;
    letter-spacing: 0.06em;
}

.le-or-divider::before,
.le-or-divider::after {
    content: "";
    flex: 1;
    height: 1px;
    background: #E2E8F0;
}

.le-security-note {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.45rem;
    margin-top: 1.15rem;
    padding-top: 0.95rem;
    border-top: 1px solid #F1F5F9;
    font-size: 0.76rem;
    color: #64748B;
}

@media (max-width: 900px) {
    .le-brand-panel {
        min-height: auto;
        padding: 1.75rem 1.5rem;
    }
    .le-brand-headline {
        font-size: 1.5rem;
    }
    div[data-testid="column"]:nth-of-type(2) > div[data-testid="stVerticalBlock"] {
        padding: 1.65rem 1.35rem;
    }
}
</style>
"""


# Inline Lucide SVG icons for crisp, dependency-free rendering
_SVG_SCALE = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#93C5FD" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg>'
_SVG_FILE_TEXT = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/></svg>'
_SVG_SHIELD_ALERT = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="M12 8v4"/><path d="M12 16h.01"/></svg>'
_SVG_FILE_CHECK = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="m9 15 2 2 4-4"/></svg>'
_SVG_SHIELD_CHECK = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="#60A5FA" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/></svg>'
_SVG_MAIL = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/></svg>'
_SVG_LOCK = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#64748B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>'
_SVG_GEO = '<svg width="210" height="210" viewBox="0 0 200 200" fill="none"><rect x="35" y="25" width="110" height="140" rx="14" stroke="#93C5FD" stroke-width="2"/><path d="M55 60h70M55 82h50M55 104h65M55 126h40" stroke="#93C5FD" stroke-width="2" stroke-linecap="round"/><circle cx="145" cy="145" r="34" stroke="#60A5FA" stroke-width="2"/><path d="m133 145 8 8 16-16" stroke="#60A5FA" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def _complete_login(client: LegalEaseAPIClient, token: str) -> None:
    st.session_state["auth_token"] = token
    client.set_token(token)
    me = client.get_me()
    st.session_state["user"] = me
    st.rerun()


def render_auth_view(client: LegalEaseAPIClient) -> None:
    """Render split-screen enterprise authentication experience."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    st.markdown(LOGIN_CSS, unsafe_allow_html=True)

    try:
        bs_info = client.get_bootstrap_status()
        is_bootstrapped = bool(bs_info.get("bootstrapped", True))
    except Exception:
        is_bootstrapped = True

    mode = st.session_state.get("auth_mode", "login")
    if mode == "bootstrap" and is_bootstrapped:
        mode = "login"
        st.session_state["auth_mode"] = "login"

    left_col, right_col = st.columns([1.08, 1], gap="large", vertical_alignment="center")

    with left_col:
        brand_html = f"""
        <div class="le-brand-panel">
            <div class="le-brand-glow"></div>
            <div class="le-brand-geo">{_SVG_GEO}</div>
            <div>
                <div class="le-brand-logo">
                    <div class="le-brand-icon">{_SVG_SCALE}</div>
                    <span class="le-brand-name">LegalEase</span>
                </div>
                <h2 class="le-brand-headline">Understand Every Clause. Protect Every Decision.</h2>
                <p class="le-brand-desc">
                    AI-powered contract intelligence built for legal and commercial teams to review agreements faster, surface hidden risk, and standardize compliance.
                </p>
                <div class="le-feature-list">
                    <div class="le-feature-item">
                        <div class="le-feature-icon">{_SVG_FILE_TEXT}</div>
                        <div>
                            <div class="le-feature-title">AI-Powered Contract Analysis</div>
                            <div class="le-feature-sub">Automated clause extraction, metadata grounding, and semantic benchmarking.</div>
                        </div>
                    </div>
                    <div class="le-feature-item">
                        <div class="le-feature-icon">{_SVG_SHIELD_ALERT}</div>
                        <div>
                            <div class="le-feature-title">Intelligent Risk Detection</div>
                            <div class="le-feature-sub">Clause-level exposure scoring with verified verbatim evidentiary citations.</div>
                        </div>
                    </div>
                    <div class="le-feature-item">
                        <div class="le-feature-icon">{_SVG_FILE_CHECK}</div>
                        <div>
                            <div class="le-feature-title">Automated Legal Reporting</div>
                            <div class="le-feature-sub">Executive-ready PDF audit dossiers and missing-clause gap checklists.</div>
                        </div>
                    </div>
                </div>
            </div>
            <div class="le-brand-footer">
                {_SVG_SHIELD_CHECK}
                <span>Tenant-isolated workspaces &bull; Scoped document vault</span>
            </div>
        </div>
        """
        st.markdown(clean_html(brand_html), unsafe_allow_html=True)

    with right_col:
        if mode == "login":
            st.markdown(
                clean_html(
                    f"""
                    <div class="le-auth-pill" style="display:inline-flex;align-items:center;gap:0.4rem;">
                        <span style="display:inline-flex;color:#4F46E5;">{_SVG_SCALE}</span>
                        <span>LegalEase</span>
                    </div>
                    <h1 class="le-auth-heading">Welcome Back</h1>
                    <p class="le-auth-sub">Sign in to access your legal intelligence workspace.</p>
                    """
                ),
                unsafe_allow_html=True,
            )

            with st.form("login_form", clear_on_submit=False):
                st.markdown(clean_html(f'<div class="le-input-label">{_SVG_MAIL}<span>Work Email</span></div>'), unsafe_allow_html=True)
                login_email = st.text_input(
                    "Work Email",
                    key="login_email_input",
                    placeholder="counsel@enterprise.com",
                    autocomplete="email",
                    label_visibility="collapsed",
                )

                st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                st.markdown(clean_html(f'<div class="le-input-label">{_SVG_LOCK}<span>Password</span></div>'), unsafe_allow_html=True)
                login_password = st.text_input(
                    "Password",
                    type="password",
                    key="login_pw_input",
                    placeholder="Enter your password",
                    autocomplete="current-password",
                    label_visibility="collapsed",
                )

                st.markdown("<div style='height:4px;'></div>", unsafe_allow_html=True)
                submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)
                if submitted:
                    if not login_email.strip() or not login_password:
                        st.error("Please enter both your work email and password.")
                    else:
                        with st.spinner("Authenticating workspace..."):
                            try:
                                res = client.login(login_email.strip(), login_password)
                                _complete_login(client, res.get("access_token"))
                            except APIError as exc:
                                st.error(exc.message)

            if st.button("Forgot password?", type="secondary", use_container_width=True, key="forgot_pw_btn"):
                st.info("Contact your workspace administrator to reset your account credentials.")

            st.markdown('<div class="le-or-divider">OR</div>', unsafe_allow_html=True)

            if st.button("Create Account", type="secondary", use_container_width=True, key="switch_to_register"):
                st.session_state["auth_mode"] = "register"
                st.rerun()

            if not is_bootstrapped:
                st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
                if st.button("System Admin Setup", type="secondary", use_container_width=True, key="switch_to_bootstrap"):
                    st.session_state["auth_mode"] = "bootstrap"
                    st.rerun()

        elif mode == "register":
            st.markdown(
                clean_html(
                    f"""
                    <div class="le-auth-pill" style="display:inline-flex;align-items:center;gap:0.4rem;">
                        <span style="display:inline-flex;color:#4F46E5;">{_SVG_SCALE}</span>
                        <span>LegalEase</span>
                    </div>
                    <h1 class="le-auth-heading">Create Account</h1>
                    <p class="le-auth-sub">Provision a private workspace for contract review.</p>
                    """
                ),
                unsafe_allow_html=True,
            )

            with st.form("register_form", clear_on_submit=False):
                reg_name = st.text_input("Full Name", key="reg_name_input", placeholder="Jashwanth R", autocomplete="name")
                reg_email = st.text_input("Work Email", key="reg_email_input", placeholder="counsel@enterprise.com", autocomplete="email")
                reg_password = st.text_input(
                    "Password (minimum 8 characters)",
                    type="password",
                    key="reg_pw_input",
                    placeholder="At least 8 characters",
                    autocomplete="new-password",
                )

                if st.form_submit_button("Create Account", type="primary", use_container_width=True):
                    if not reg_name.strip() or not reg_email.strip() or not reg_password:
                        st.error("All fields are required.")
                    elif len(reg_password) < 8:
                        st.error("Password must be at least 8 characters long.")
                    else:
                        with st.spinner("Creating workspace account..."):
                            try:
                                client.register(
                                    email=reg_email.strip(),
                                    password=reg_password,
                                    full_name=reg_name.strip(),
                                )
                                res = client.login(reg_email.strip(), reg_password)
                                _complete_login(client, res.get("access_token"))
                            except APIError as exc:
                                st.error(exc.message)

            st.markdown('<div class="le-or-divider">OR</div>', unsafe_allow_html=True)

            if st.button("Back to Sign In", type="secondary", use_container_width=True, key="switch_to_login"):
                st.session_state["auth_mode"] = "login"
                st.rerun()

        elif mode == "bootstrap":
            st.markdown(
                clean_html(
                    f"""
                    <div class="le-auth-pill" style="display:inline-flex;align-items:center;gap:0.4rem;">
                        <span style="display:inline-flex;color:#4F46E5;">{_SVG_SCALE}</span>
                        <span>LegalEase</span>
                    </div>
                    <h1 class="le-auth-heading">System Admin Setup</h1>
                    <p class="le-auth-sub">Initialize the primary administrator account for this server.</p>
                    """
                ),
                unsafe_allow_html=True,
            )

            with st.form("bootstrap_form", clear_on_submit=False):
                boot_name = st.text_input("Administrator Full Name", key="boot_name_input", placeholder="System Admin", autocomplete="name")
                boot_email = st.text_input("Administrator Email", key="boot_email_input", placeholder="admin@enterprise.com", autocomplete="email")
                boot_pw = st.text_input("Password (minimum 8 characters)", type="password", key="boot_pw_input", placeholder="At least 8 characters", autocomplete="new-password")
                boot_secret = st.text_input("Bootstrap Secret Key", type="password", key="boot_secret_input", placeholder="Enter ADMIN_BOOTSTRAP_SECRET", autocomplete="off")
                boot_tenant = st.text_input("Organization Workspace", value="tenant_admin", key="boot_tenant_input", autocomplete="organization")

                if st.form_submit_button("Initialize Administrator", type="primary", use_container_width=True):
                    if not boot_email or not boot_pw or not boot_secret:
                        st.error("Email, password, and bootstrap secret are required.")
                    elif len(boot_pw) < 8:
                        st.error("Password must be at least 8 characters long.")
                    else:
                        with st.spinner("Initializing system administrator..."):
                            try:
                                client.bootstrap_admin(
                                    email=boot_email.strip(),
                                    password=boot_pw,
                                    full_name=boot_name.strip() or "Administrator",
                                    bootstrap_secret=boot_secret.strip(),
                                    tenant_id=boot_tenant.strip() or "tenant_admin",
                                )
                                res = client.login(boot_email.strip(), boot_pw)
                                _complete_login(client, res.get("access_token"))
                            except APIError as exc:
                                st.error(exc.message)

            st.markdown('<div class="le-or-divider">OR</div>', unsafe_allow_html=True)

            if st.button("Back to Sign In", type="secondary", use_container_width=True, key="switch_back_login"):
                st.session_state["auth_mode"] = "login"
                st.rerun()

        st.markdown(
            clean_html(
                f"""
                <div class="le-security-note">
                    {_SVG_LOCK}
                    <span>Your workspace is protected with enterprise-grade security.</span>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )


# Verify Authentication
client = get_api_client()
token = st.session_state.get("auth_token")

if not token:
    _sync_session_cookie()
    render_auth_view(client)
    st.stop()

# Ensure token and authenticated user account still exist in backend
client.set_token(token)
try:
    st.session_state["user"] = client.get_me()
except APIError:
    st.session_state.pop("auth_token", None)
    st.session_state.pop("user", None)
    st.session_state.pop("selected_document_id", None)
    client.set_token(None)
    _sync_session_cookie()
    render_auth_view(client)
    st.stop()

_sync_session_cookie()

pages = [
    st.Page("pages/1_Dashboard.py", title="Dashboard", default=True),
    st.Page("pages/2_Upload_Contract.py", title="Upload Contract"),
    st.Page("pages/Document_Analysis.py", title="Document Analysis"),
    st.Page("pages/3_Risk_Analysis.py", title="Risk Assessment"),
    st.Page("pages/4_Clause_Comparison.py", title="Clause Comparison"),
    st.Page("pages/Missing_Clauses.py", title="Missing Clauses"),
    st.Page("pages/5_Reports.py", title="Reports"),
    st.Page("pages/Settings.py", title="Settings"),
]

nav = st.navigation(pages)
nav.run()
