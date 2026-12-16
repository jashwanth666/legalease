"""Shared enterprise SaaS styling, navigation layout, sidebar branding, and active document selector."""

from typing import Any
import html
import streamlit as st

from frontend.utils.api_client import APIError, LegalEaseAPIClient


CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

:root {
    --le-navy: #111827;
    --le-navy-dark: #0B0F19;
    --le-navy-light: #1F2937;
    --le-blue: #4F46E5;
    --le-blue-hover: #4338CA;
    --le-blue-subtle: #EEF2FF;
    --le-teal: #0D9488;
    --le-bg: #F7F8FA;
    --le-card: #FFFFFF;
    --le-text-primary: #111827;
    --le-text-secondary: #6B7280;
    --le-text-muted: #9CA3AF;
    --le-border: #E5E7EB;
    --le-border-light: #F3F4F6;
    --le-success: #16A34A;
    --le-success-bg: #ECFDF5;
    --le-warning: #D97706;
    --le-warning-bg: #FFFBEB;
    --le-high: #EA580C;
    --le-high-bg: #FFF7ED;
    --le-critical: #DC2626;
    --le-critical-bg: #FEF2F2;
    --le-purple: #6366F1;
    --le-purple-bg: #EEF2FF;
    --le-radius-sm: 8px;
    --le-radius-md: 12px;
    --le-radius-lg: 16px;
    --le-shadow-xs: 0 1px 2px rgba(17, 24, 39, 0.04);
    --le-shadow-sm: 0 2px 8px rgba(17, 24, 39, 0.05);
    --le-shadow-md: 0 4px 16px rgba(17, 24, 39, 0.08);
}

/* Global Font & App Reset */
html, body, .stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

.stMarkdown, p, label, input, select {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

/* Explicitly preserve Streamlit & Material Symbols ligature icon fonts */
[data-testid*="Icon"], 
[class*="material-symbols"], 
[class*="material-icons"], 
[data-testid="stIconMaterial"],
[data-testid="stSidebarCollapseButton"] span,
summary span,
details summary > span:first-child {
    font-family: 'Material Symbols Rounded', 'Material Symbols Outlined', 'Material Icons', sans-serif !important;
}

.stApp {
    background-color: var(--le-bg);
    color: var(--le-text-primary);
}

/* Global Browser Autofill & Form Reset */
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

[data-testid="stSidebar"] iframe {
    display: none !important;
    height: 0 !important;
}

/* Modal dialogs: centre vertically (Streamlit pins them to the top) with a soft blurred backdrop */
div[data-testid="stDialog"] {
    align-items: center !important;
    padding-top: 1rem !important;
    padding-bottom: 1rem !important;
    background: rgba(15, 23, 42, 0.45) !important;
    backdrop-filter: blur(3px);
}
div[data-testid="stDialog"] div[role="dialog"] {
    margin: auto !important;
    border-radius: 18px !important;
    border: 1px solid #E5E7EB !important;
    box-shadow: 0 24px 60px rgba(15, 23, 42, 0.22), 0 2px 6px rgba(15, 23, 42, 0.06) !important;
    animation: le-dialog-in 0.18s ease-out;
}
@keyframes le-dialog-in {
    from { opacity: 0; transform: translateY(8px) scale(0.98); }
    to   { opacity: 1; transform: translateY(0) scale(1); }
}

/* Hide Streamlit Chrome for Clean SaaS Look */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"] {
    background: transparent;
    z-index: 1;
}
.stDeployButton { display: none; }

/* Sidebar Premium Dark Slate Styling */
[data-testid="stSidebar"] {
    background-color: #111827 !important;
    border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
    box-shadow: 2px 0 12px rgba(17, 24, 39, 0.14);
    width: 278px !important;
    min-width: 278px !important;
    transition: width 0.2s ease, min-width 0.2s ease !important;
}

/* Mobile responsiveness: allow sidebar to collapse cleanly without squeezing 390px viewports */
@media (max-width: 768px) {
    [data-testid="stSidebar"][aria-expanded="false"] {
        width: 0px !important;
        min-width: 0px !important;
        border-right: none !important;
        box-shadow: none !important;
        overflow: hidden !important;
    }
    [data-testid="stSidebar"][aria-expanded="true"] {
        width: 260px !important;
        min-width: 260px !important;
        z-index: 999 !important;
    }
    .main .block-container {
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        padding-top: 2.75rem !important;
    }
}

[data-testid="stSidebar"] * {
    color: #F8FAFC;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #FFFFFF !important;
    font-weight: 700;
}

[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.08) !important;
}

/* Collapse / Expand Controls (PanelLeftClose / PanelLeftOpen) */
[data-testid="stSidebarCollapseButton"] button,
[data-testid="collapsedControl"] button,
[data-testid="stSidebarCollapsedControl"] button {
    border-radius: 8px !important;
    color: #A5B1C5 !important;
    transition: background-color 0.15s ease, color 0.15s ease !important;
}

[data-testid="stSidebarCollapseButton"] button:hover {
    background-color: rgba(255, 255, 255, 0.08) !important;
    color: #FFFFFF !important;
}

/* Sidebar Active Contract Selectbox */
.le-contract-label {
    display: flex;
    align-items: center;
    gap: 0.45rem;
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #94A3B8;
    margin: 1.25rem 0 0.45rem 0;
    padding-top: 1rem;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
}

[data-testid="stSidebar"] .stSelectbox label {
    color: #A5B1C5 !important;
    font-size: 0.72rem !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}

[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"],
[data-testid="stSidebar"] [data-testid="stSelectbox"] .react-aria-ComboBox > div,
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"],
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] div {
    background-color: #1F2937 !important;
    border-color: rgba(255, 255, 255, 0.16) !important;
    border-radius: 10px !important;
    color: #F8FAFC !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease !important;
}

[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"]:hover,
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"]:hover,
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div:hover {
    border-color: rgba(79, 70, 229, 0.7) !important;
}

[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"]:focus-within,
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"]:focus-within,
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div:focus-within {
    border-color: #4F46E5 !important;
    box-shadow: 0 0 0 2px rgba(79, 70, 229, 0.25) !important;
}

[data-testid="stSidebar"] [data-testid="stSelectbox"] input,
[data-testid="stSidebar"] [data-testid="stSelectbox"] input[role="combobox"] {
    background-color: transparent !important;
    color: #F8FAFC !important;
    -webkit-text-fill-color: #F8FAFC !important;
    font-size: 0.84rem !important;
}

[data-testid="stSidebar"] [data-testid="stSelectbox"] button {
    background-color: transparent !important;
    color: #A5B1C5 !important;
}

[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] * {
    color: #F8FAFC !important;
    text-overflow: ellipsis !important;
    overflow: hidden !important;
    white-space: nowrap !important;
}

[data-testid="stSidebar"] [data-testid="stSelectbox"] svg,
[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] svg {
    fill: #A5B1C5 !important;
    color: #A5B1C5 !important;
}

/* Sidebar Action Buttons (Sign Out) */
[data-testid="stSidebar"] .stButton button {
    background-color: rgba(239, 68, 68, 0.1) !important;
    border: 1px solid rgba(239, 68, 68, 0.32) !important;
    color: #FCA5A5 !important;
    font-weight: 600 !important;
    font-size: 0.84rem !important;
    border-radius: 10px !important;
    padding: 0.45rem 1rem !important;
    transition: all 0.18s ease !important;
}

[data-testid="stSidebar"] .stButton button:hover {
    background-color: rgba(239, 68, 68, 0.24) !important;
    border-color: rgba(239, 68, 68, 0.65) !important;
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] .stButton button p,
[data-testid="stSidebar"] .stButton button span {
    color: inherit !important;
}

/* Sidebar Navigation Items (48px height, 10px radius, Lucide SVG outline icons) */
[data-testid="stSidebarNav"] {
    padding-top: 0.25rem !important;
    padding-bottom: 0.5rem !important;
}

[data-testid="stSidebarNav"] li a {
    height: 46px !important;
    min-height: 46px !important;
    border-radius: 10px !important;
    padding: 0 12px !important;
    margin: 3px 8px !important;
    display: flex !important;
    align-items: center !important;
    gap: 10px !important;
    color: #A5B1C5 !important;
    font-weight: 500 !important;
    font-size: 0.85rem !important;
    border-left: 3px solid transparent !important;
    transition: background-color 0.18s ease, color 0.18s ease, border-color 0.18s ease !important;
    position: relative !important;
    text-decoration: none !important;
}

[data-testid="stSidebarNav"] li a p,
[data-testid="stSidebarNav"] li a span {
    color: inherit !important;
    font-weight: inherit !important;
    margin: 0 !important;
    white-space: nowrap !important;
}

[data-testid="stSidebarNav"] li a::before {
    content: "";
    display: inline-block;
    width: 20px;
    height: 20px;
    flex-shrink: 0;
    background-color: #A5B1C5;
    mask-size: contain;
    mask-repeat: no-repeat;
    mask-position: center;
    -webkit-mask-size: contain;
    -webkit-mask-repeat: no-repeat;
    -webkit-mask-position: center;
    transition: background-color 0.18s ease;
}

[data-testid="stSidebarNav"] li a:hover {
    background-color: rgba(255, 255, 255, 0.06) !important;
    color: #FFFFFF !important;
}

[data-testid="stSidebarNav"] li a:hover::before {
    background-color: #FFFFFF !important;
}

[data-testid="stSidebarNav"] li a[aria-current="page"] {
    background-color: #4F46E5 !important;
    border-left: 3px solid #6366F1 !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 8px rgba(79, 70, 229, 0.32);
}

[data-testid="stSidebarNav"] li a[aria-current="page"]::before {
    background-color: #FFFFFF !important;
}

/* Lucide Monochrome Outline Icons per Route */
[data-testid="stSidebarNav"] ul li:first-child a::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect width='7' height='9' x='3' y='3' rx='1'/%3E%3Crect width='7' height='5' x='14' y='3' rx='1'/%3E%3Crect width='7' height='9' x='14' y='12' rx='1'/%3E%3Crect width='7' height='5' x='3' y='16' rx='1'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect width='7' height='9' x='3' y='3' rx='1'/%3E%3Crect width='7' height='5' x='14' y='3' rx='1'/%3E%3Crect width='7' height='9' x='14' y='12' rx='1'/%3E%3Crect width='7' height='5' x='3' y='16' rx='1'/%3E%3C/svg%3E");
}
[data-testid="stSidebarNav"] li a[href*="Upload_Contract"]::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z'/%3E%3Cpath d='M14 2v4a2 2 0 0 0 2 2h4'/%3E%3Cpath d='M12 12v6'/%3E%3Cpath d='m15 15-3-3-3 3'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z'/%3E%3Cpath d='M14 2v4a2 2 0 0 0 2 2h4'/%3E%3Cpath d='M12 12v6'/%3E%3Cpath d='m15 15-3-3-3 3'/%3E%3C/svg%3E");
}
[data-testid="stSidebarNav"] li a[href*="Document_Analysis"]::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 2v4a2 2 0 0 0 2 2h4'/%3E%3Cpath d='M4.268 21a2 2 0 0 0 1.727 1H18a2 2 0 0 0 2-2V7l-5-5H6a2 2 0 0 0-2 2v3'/%3E%3Cpath d='m9 18-1.5-1.5'/%3E%3Ccircle cx='5' cy='14' r='3'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 2v4a2 2 0 0 0 2 2h4'/%3E%3Cpath d='M4.268 21a2 2 0 0 0 1.727 1H18a2 2 0 0 0 2-2V7l-5-5H6a2 2 0 0 0-2 2v3'/%3E%3Cpath d='m9 18-1.5-1.5'/%3E%3Ccircle cx='5' cy='14' r='3'/%3E%3C/svg%3E");
}
[data-testid="stSidebarNav"] li a[href*="Risk_Analysis"]::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z'/%3E%3Cpath d='m9 12 2 2 4-4'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z'/%3E%3Cpath d='m9 12 2 2 4-4'/%3E%3C/svg%3E");
}
[data-testid="stSidebarNav"] li a[href*="Clause_Comparison"]::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z'/%3E%3Cpath d='m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z'/%3E%3Cpath d='M7 21h10'/%3E%3Cpath d='M12 3v18'/%3E%3Cpath d='M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z'/%3E%3Cpath d='m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z'/%3E%3Cpath d='M7 21h10'/%3E%3Cpath d='M12 3v18'/%3E%3Cpath d='M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2'/%3E%3C/svg%3E");
}
[data-testid="stSidebarNav"] li a[href*="Missing_Clauses"]::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M19.439 7.85c-.049.322.059.648.289.878l1.568 1.568c.47.47.706 1.087.706 1.704s-.235 1.233-.706 1.704l-1.611 1.611a.98.98 0 0 1-.837.276c-.47-.07-.802-.48-.968-.925a2.501 2.501 0 1 0-3.214 3.214c.446.166.855.497.925.968a.979.979 0 0 1-.276.837l-1.61 1.61a2.404 2.404 0 0 1-1.705.707 2.402 2.402 0 0 1-1.704-.706l-1.568-1.568a1.026 1.026 0 0 0-.877-.29c-.493.074-.84.504-1.02.968a2.5 2.5 0 1 1-3.237-3.237c.464-.18.894-.527.967-1.02a1.026 1.026 0 0 0-.289-.877l-1.568-1.568A2.402 2.402 0 0 1 1.998 12c0-.617.236-1.234.706-1.704L4.315 8.685a.98.98 0 0 1 .837-.276c.47.07.802.48.968.925a2.501 2.501 0 1 0 3.214-3.214c-.446-.166-.855-.497-.925-.968a.979.979 0 0 1 .276-.837l1.61-1.61a2.404 2.404 0 0 1 1.704-.707c.617 0 1.234.236 1.704.706l1.568 1.568c.23.23.556.338.877.29.493-.074.84-.504 1.02-.968a2.5 2.5 0 1 1 3.237 3.237c-.464.18-.894.527-.967 1.02Z'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M19.439 7.85c-.049.322.059.648.289.878l1.568 1.568c.47.47.706 1.087.706 1.704s-.235 1.233-.706 1.704l-1.611 1.611a.98.98 0 0 1-.837.276c-.47-.07-.802-.48-.968-.925a2.501 2.501 0 1 0-3.214 3.214c.446.166.855.497.925.968a.979.979 0 0 1-.276.837l-1.61 1.61a2.404 2.404 0 0 1-1.705.707 2.402 2.402 0 0 1-1.704-.706l-1.568-1.568a1.026 1.026 0 0 0-.877-.29c-.493.074-.84.504-1.02.968a2.5 2.5 0 1 1-3.237-3.237c.464-.18.894-.527.967-1.02a1.026 1.026 0 0 0-.289-.877l-1.568-1.568A2.402 2.402 0 0 1 1.998 12c0-.617.236-1.234.706-1.704L4.315 8.685a.98.98 0 0 1 .837-.276c.47.07.802.48.968.925a2.501 2.501 0 1 0 3.214-3.214c-.446-.166-.855-.497-.925-.968a.979.979 0 0 1 .276-.837l1.61-1.61a2.404 2.404 0 0 1 1.704-.707c.617 0 1.234.236 1.704.706l1.568 1.568c.23.23.556.338.877.29.493-.074.84-.504 1.02-.968a2.5 2.5 0 1 1 3.237 3.237c-.464.18-.894.527-.967 1.02Z'/%3E%3C/svg%3E");
}
[data-testid="stSidebarNav"] li a[href*="Reports"]::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M20 7h-3a2 2 0 0 1-2-2V2'/%3E%3Cpath d='M9 18a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h7l4 4v10a2 2 0 0 1-2 2Z'/%3E%3Cpath d='M3 7.6v12.8A1.6 1.6 0 0 0 4.6 22h9.8'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M20 7h-3a2 2 0 0 1-2-2V2'/%3E%3Cpath d='M9 18a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h7l4 4v10a2 2 0 0 1-2 2Z'/%3E%3Cpath d='M3 7.6v12.8A1.6 1.6 0 0 0 4.6 22h9.8'/%3E%3C/svg%3E");
}
[data-testid="stSidebarNav"] li a[href*="Settings"]::before {
    -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z'/%3E%3Ccircle cx='12' cy='12' r='3'/%3E%3C/svg%3E");
    mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z'/%3E%3Ccircle cx='12' cy='12' r='3'/%3E%3C/svg%3E");
}

/* Collapsed Sidebar (72px Icon-Only Rail + Hover Tooltips) */
[data-testid="stSidebar"][aria-expanded="false"] {
    width: 72px !important;
    min-width: 72px !important;
    max-width: 72px !important;
    transform: none !important;
    margin-left: 0 !important;
    visibility: visible !important;
    overflow: visible !important;
}

[data-testid="stSidebar"][aria-expanded="false"] > div:first-child {
    width: 72px !important;
    overflow: visible !important;
}

[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] {
    overflow: visible !important;
}

[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] li a {
    justify-content: center !important;
    padding: 0 !important;
    margin: 4px 10px !important;
    gap: 0 !important;
}

[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] li a p,
[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] li a span {
    display: none !important;
}

[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] li a:hover::after {
    position: absolute;
    left: 62px;
    top: 50%;
    transform: translateY(-50%);
    background: #0B1325;
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.14);
    padding: 5px 10px;
    border-radius: 6px;
    font-size: 0.78rem;
    font-weight: 600;
    white-space: nowrap;
    z-index: 9999;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
    pointer-events: none;
}

[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] ul li:first-child a:hover::after { content: "Dashboard"; }
[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] li a[href*="Upload_Contract"]:hover::after { content: "Upload Contract"; }
[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] li a[href*="Document_Analysis"]:hover::after { content: "Document Analysis"; }
[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] li a[href*="Risk_Analysis"]:hover::after { content: "Risk Assessment"; }
[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] li a[href*="Clause_Comparison"]:hover::after { content: "Clause Comparison"; }
[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] li a[href*="Missing_Clauses"]:hover::after { content: "Missing Clauses"; }
[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] li a[href*="Reports"]:hover::after { content: "Reports"; }
[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarNav"] li a[href*="Settings"]:hover::after { content: "Settings"; }

[data-testid="stSidebar"][aria-expanded="false"] .le-sidebar-brand-text,
[data-testid="stSidebar"][aria-expanded="false"] .le-contract-label,
[data-testid="stSidebar"][aria-expanded="false"] .stSelectbox,
[data-testid="stSidebar"][aria-expanded="false"] .le-user-info,
[data-testid="stSidebar"][aria-expanded="false"] .stButton {
    display: none !important;
}

[data-testid="stSidebar"][aria-expanded="false"] .le-sidebar-brand,
[data-testid="stSidebar"][aria-expanded="false"] .le-sidebar-user {
    justify-content: center !important;
    padding-left: 0 !important;
    padding-right: 0 !important;
}

/* Premium Page Header Banner */
.le-page-header {
    background: #FFFFFF;
    border: 1px solid var(--le-border);
    border-radius: var(--le-radius-md);
    padding: 1.25rem 1.75rem;
    margin-bottom: 1.5rem;
    box-shadow: var(--le-shadow-xs);
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 1rem;
}

.le-header-content {
    flex: 1;
    min-width: 280px;
}

.le-breadcrumbs {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--le-text-secondary);
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 0.35rem;
}

.le-breadcrumbs span.active {
    color: var(--le-blue);
}

.le-page-title {
    margin: 0;
    font-size: 1.6rem;
    font-weight: 800;
    color: var(--le-navy);
    letter-spacing: -0.02em;
    line-height: 1.2;
}

.le-page-subtitle {
    margin: 0.35rem 0 0 0;
    font-size: 0.88rem;
    color: var(--le-text-secondary);
    line-height: 1.45;
}

/* Premium Card Styles */
.le-card {
    background: var(--le-card);
    border: 1px solid var(--le-border);
    border-radius: var(--le-radius-md);
    padding: 1.25rem 1.4rem;
    margin-bottom: 1rem;
    box-shadow: var(--le-shadow-xs);
    transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

.le-card:hover {
    box-shadow: var(--le-shadow-sm);
    border-color: #D3DBE6;
}

/* KPI Stat Cards */
.le-kpi-card {
    background: var(--le-card);
    border: 1px solid var(--le-border);
    border-radius: var(--le-radius-md);
    padding: 1.15rem 1.25rem;
    box-shadow: var(--le-shadow-xs);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
    height: 100%;
}

.le-kpi-card:hover {
    transform: translateY(-2px);
    box-shadow: var(--le-shadow-sm);
}

.le-kpi-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.5rem;
}

.le-kpi-label {
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--le-text-secondary);
}

.le-kpi-icon-wrap {
    width: 32px;
    height: 32px;
    border-radius: var(--le-radius-sm);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
}

.le-kpi-value {
    font-size: clamp(1.25rem, 1.65vw, 1.75rem);
    font-weight: 800;
    color: var(--le-text-primary);
    line-height: 1.15;
    letter-spacing: -0.03em;
    white-space: nowrap;
}

.le-kpi-subtitle {
    font-size: 0.8rem;
    color: var(--le-text-secondary);
    margin-top: 0.4rem;
    display: flex;
    align-items: center;
    gap: 0.35rem;
}

/* Badges */
.le-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.22rem 0.65rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    line-height: 1;
}

.le-badge-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
}

.le-badge-no_notable_risk, .le-badge-neutral {
    background: #F1F5F9;
    color: #475569;
    border: 1px solid #E2E8F0;
}
.le-badge-no_notable_risk .le-badge-dot { background: #64748B; }

.le-badge-low, .le-badge-success {
    background: var(--le-success-bg);
    color: #065F46;
    border: 1px solid #A7F3D0;
}
.le-badge-low .le-badge-dot { background: var(--le-success); }

.le-badge-medium, .le-badge-warning {
    background: var(--le-warning-bg);
    color: #92400E;
    border: 1px solid #FDE68A;
}
.le-badge-medium .le-badge-dot { background: var(--le-warning); }

.le-badge-high {
    background: var(--le-high-bg);
    color: #9A3412;
    border: 1px solid #FED7AA;
}
.le-badge-high .le-badge-dot { background: var(--le-high); }

.le-badge-critical {
    background: var(--le-critical-bg);
    color: #991B1B;
    border: 1px solid #FECACA;
}
.le-badge-critical .le-badge-dot { background: var(--le-critical); }

.le-badge-uncertain {
    background: var(--le-purple-bg);
    color: #5B21B6;
    border: 1px solid #DDD6FE;
}
.le-badge-uncertain .le-badge-dot { background: var(--le-purple); }

/* Sidebar Status Cards */
.le-sidebar-brand {
    padding: 0.75rem 0.25rem 1.25rem 0.25rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    margin-bottom: 1.25rem;
}

.le-sidebar-logo-icon {
    width: 38px;
    height: 38px;
    background: linear-gradient(135deg, #4F46E5 0%, #0D9488 100%);
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #FFFFFF;
    font-size: 1.25rem;
    box-shadow: 0 4px 10px rgba(79, 70, 229, 0.35);
}

.le-sidebar-title {
    font-size: 1.15rem;
    font-weight: 800;
    color: #FFFFFF;
    letter-spacing: -0.01em;
    line-height: 1.15;
}

.le-sidebar-subtitle {
    font-size: 0.68rem;
    font-weight: 700;
    color: #94A3B8;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

.le-sidebar-pill {
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: var(--le-radius-sm);
    padding: 0.65rem 0.85rem;
    margin-bottom: 1rem;
}

.le-sidebar-pill-title {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #94A3B8;
    margin-bottom: 0.35rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
}

.le-status-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    margin-right: 6px;
}

.le-status-dot.online {
    background: #10B981;
    box-shadow: 0 0 8px rgba(16, 185, 129, 0.6);
}

.le-status-dot.offline {
    background: #EF4444;
}

.le-sidebar-user {
    padding: 0.85rem 0.5rem;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    margin-top: 1.5rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
}

.le-user-avatar {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: linear-gradient(135deg, #356AE6, #6366F1);
    color: #FFFFFF;
    font-weight: 700;
    font-size: 0.85rem;
    display: flex;
    align-items: center;
    justify-content: center;
}

.le-user-info {
    flex: 1;
    overflow: hidden;
}

.le-user-name {
    font-size: 0.85rem;
    font-weight: 700;
    color: #FFFFFF;
    line-height: 1.2;
}

.le-user-role {
    font-size: 0.72rem;
    color: #94A3B8;
}

/* Universal Disclaimer Box */
.le-disclaimer-box {
    background: #FFFFFF;
    border: 1px solid var(--le-border);
    border-left: 4px solid var(--le-blue);
    border-radius: var(--le-radius-sm);
    padding: 0.85rem 1.15rem;
    margin-top: 2rem;
    font-size: 0.8rem;
    color: var(--le-text-secondary);
    display: flex;
    align-items: flex-start;
    gap: 0.75rem;
    box-shadow: var(--le-shadow-xs);
}

.le-disclaimer-box strong {
    color: var(--le-navy);
}

/* Streamlit Tabs Polish */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background-color: transparent;
    border-bottom: 2px solid var(--le-border);
    padding-bottom: 2px;
}

.stTabs [data-baseweb="tab-list"] {
    gap: 4px;
    background: #EEF2F6;
    padding: 5px 8px 0 8px;
    border-radius: 10px 10px 0 0;
    border-bottom: 1px solid var(--le-border);
}

.stTabs [data-baseweb="tab"] {
    border-radius: 8px 8px 0 0;
    padding: 8px 16px;
    font-weight: 600;
    font-size: 0.85rem;
    color: var(--le-text-secondary);
    transition: color 0.15s ease, background-color 0.15s ease;
}

.stTabs [aria-selected="true"] {
    background-color: #FFFFFF !important;
    color: var(--le-blue) !important;
    border-bottom: 2px solid var(--le-blue) !important;
    box-shadow: 0 -1px 3px rgba(15, 23, 42, 0.04);
}

/* Stitch Verification Banner */
.le-verification-banner {
    background: linear-gradient(90deg, rgba(53, 106, 230, 0.07) 0%, rgba(16, 185, 129, 0.08) 55%, rgba(53, 106, 230, 0.04) 100%);
    border: 1px solid #DDE5F2;
    border-radius: 12px;
    padding: 0.9rem 1.2rem;
    margin-bottom: 1rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}

/* Buttons */
.stButton button {
    border-radius: var(--le-radius-sm);
    font-weight: 600;
    font-size: 0.88rem;
    padding: 0.45rem 1.15rem;
    transition: all 0.2s ease;
}

.stButton button[kind="primary"] {
    background-color: var(--le-blue);
    border-color: var(--le-blue);
    color: #FFFFFF;
    box-shadow: 0 2px 6px rgba(53, 106, 230, 0.25);
}

.stButton button[kind="primary"]:hover {
    background-color: var(--le-blue-hover);
    border-color: var(--le-blue-hover);
    box-shadow: 0 4px 10px rgba(53, 106, 230, 0.35);
}

.stButton button[kind="secondary"] {
    background-color: #FFFFFF;
    border-color: var(--le-border);
    color: var(--le-text-primary);
}

.stButton button[kind="secondary"]:hover {
    background-color: var(--le-border-light);
    border-color: #CBD5E1;
}

/* Modern Tables */
.le-table-container {
    background: #FFFFFF;
    border: 1px solid var(--le-border);
    border-radius: var(--le-radius-md);
    overflow: hidden;
    box-shadow: var(--le-shadow-xs);
}

/* Section Dividers */
.le-section-header {
    margin: 1.75rem 0 0.85rem 0;
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
}

.le-section-title {
    font-size: 1.15rem;
    font-weight: 700;
    color: var(--le-navy);
    letter-spacing: -0.01em;
    margin: 0;
}

.le-section-subtitle {
    font-size: 0.82rem;
    color: var(--le-text-secondary);
    margin: 0.2rem 0 0 0;
}
</style>
"""


def inject_custom_css() -> None:
    """Inject global CSS variables, fonts, and enterprise styling tokens."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def get_api_client() -> LegalEaseAPIClient:
    """Return an API client instance initialized from session state or default."""
    base_url = st.session_state.get("api_base_url")
    token = st.session_state.get("auth_token")
    return LegalEaseAPIClient(base_url=base_url, token=token)


def render_page_header(
    title: str,
    subtitle: str,
    category: str = "Enterprise SaaS",
    active_doc_name: str | None = None,
) -> None:
    """Render a consistent, high-end SaaS breadcrumb banner across all pages."""
    inject_custom_css()

    active_pill = ""
    if active_doc_name:
        active_pill = f"""
        <div style="background:var(--le-blue-subtle); border:1px solid #D1E0FF; border-radius:999px; padding:0.35rem 0.85rem; font-size:0.78rem; font-weight:600; color:var(--le-blue); display:flex; align-items:center; gap:0.4rem;">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/></svg> {active_doc_name}
        </div>
        """

    st.markdown(
        f"""
        <div class="le-page-header">
            <div class="le-header-content">
                <div class="le-breadcrumbs">
                    <span>LegalEase</span>
                    <span>/</span>
                    <span>{category}</span>
                    <span>/</span>
                    <span class="active">{title}</span>
                </div>
                <h1 class="le-page-title">{title}</h1>
                <p class="le-page-subtitle">{subtitle}</p>
            </div>
            {active_pill}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_disclaimer_footer() -> None:
    """Render universal professional legal disclaimer banner."""
    st.markdown(
        """
        <div class="le-disclaimer-box">
            <span style="display:inline-flex; align-items:center; color:#4F46E5; flex-shrink:0; margin-top:1px;">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg>
            </span>
            <div>
                <strong>Legal Information Notice:</strong>
                LegalEase is an AI-assisted document review and risk screening intelligence tool. Its findings and
                comparisons are informational, probabilistic, and do not constitute legal advice. They do not replace
                review by a qualified attorney.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_context(client: LegalEaseAPIClient) -> tuple[dict | None, list[dict], str | None]:
    """Render complete enterprise sidebar: branding, live engine telemetry, document switcher, and user profile."""
    inject_custom_css()
    with st.sidebar:
        # 1. Clean LegalEase Brand Header (Zero emojis, monochrome SVG logo)
        _logo_svg = (
            '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" '
            'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>'
            '<path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>'
            '<path d="M7 21h10"/><path d="M12 3v18"/>'
            '<path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg>'
        )
        _file_svg = (
            '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#94A3B8" '
            'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
            '<path d="M14 2v4a2 2 0 0 0 2 2h4"/>'
            '<path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/></svg>'
        )
        st.markdown(
            f"""
            <div class="le-sidebar-brand">
                <div class="le-sidebar-logo-icon">{_logo_svg}</div>
                <div class="le-sidebar-brand-text">
                    <div class="le-sidebar-title">LegalEase</div>
                    <div class="le-sidebar-subtitle">CONTRACT INTELLIGENCE</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 2. Backend Health Check (no model name displayed)
        health_data = None
        try:
            health_data = client.health()
        except APIError as exc:
            st.markdown(
                f"""
                <div class="le-sidebar-pill" style="border-color:#EF4444;">
                    <div class="le-sidebar-pill-title">
                        <span>Backend Offline</span>
                        <span style="color:#EF4444;">DISCONNECTED</span>
                    </div>
                    <div style="font-size:0.78rem; color:#FCA5A5;">{html.escape(str(exc.message))}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            return None, [], None

        # 3. Active Contract Selector
        docs: list[dict] = []
        try:
            docs = client.list_documents()
        except APIError:
            docs = []

        selected_id = st.session_state.get("selected_document_id")

        st.markdown(
            f"""
            <div class="le-contract-label">
                {_file_svg}
                <span>Active Contract</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if docs:
            options: dict[str, str] = {}
            for d in docs:
                status_short = d.get("processing_status", "uploaded")
                score_str = f" • {d['overall_risk_score']}/100" if d.get("overall_risk_score") is not None else ""
                label = f"{d['filename']} ({status_short}{score_str})"
                options[label] = d["document_id"]

            labels = list(options.keys())
            default_idx = 0
            if selected_id:
                for idx, label in enumerate(labels):
                    if options[label] == selected_id:
                        default_idx = idx
                        break

            chosen_label = st.selectbox(
                "Select Contract",
                labels,
                index=default_idx,
                key="sidebar_active_contract",
                label_visibility="collapsed",
            )
            st.iframe(
                """
                <script>
                (function() {
                    const doc = window.parent.document;
                    const patchInputs = () => {
                        doc.querySelectorAll('[data-testid="stSelectbox"] input, [data-testid="stMultiSelect"] input').forEach(el => {
                            if (el.getAttribute('autocomplete') !== 'one-time-code') {
                                el.setAttribute('autocomplete', 'one-time-code');
                                el.setAttribute('data-lpignore', 'true');
                                el.setAttribute('data-1p-ignore', 'true');
                                el.setAttribute('data-bwignore', 'true');
                                el.setAttribute('data-form-type', 'other');
                            }
                            if (el.closest('[data-testid="stSidebar"]')) {
                                el.readOnly = true;
                            }
                        });
                    };
                    patchInputs();
                    if (!window.parent.__leSelectboxObserver) {
                        const obs = new MutationObserver(patchInputs);
                        obs.observe(doc.body, { childList: true, subtree: true });
                        window.parent.__leSelectboxObserver = obs;
                    }
                })();
                </script>
                """,
                height=1,
            )
            selected_id = options[chosen_label]
            st.session_state["selected_document_id"] = selected_id
        else:
            st.session_state["selected_document_id"] = None
            selected_id = None
            st.caption("No contracts uploaded yet. Visit Upload Contract to begin.")

        # 4. Enterprise User Profile Section at Bottom
        user = st.session_state.get("user") or {}
        user_name = user.get("full_name") or "Enterprise User"
        user_role = (user.get("role") or "Legal Counsel").replace("_", " ").title()
        user_tenant = user.get("tenant_id") or "Default Org"
        parts = [p for p in user_name.split() if p]
        initials = "".join(p[0].upper() for p in parts[:2]) if parts else "EU"

        st.markdown(
            f"""
            <div class="le-sidebar-user">
                <div class="le-user-avatar">{html.escape(initials)}</div>
                <div class="le-user-info">
                    <div class="le-user-name">{html.escape(user_name)}</div>
                    <div class="le-user-role">{html.escape(user_role)} • {html.escape(user_tenant)}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.get("auth_token"):
            if st.button("Sign Out", key="sidebar_logout_btn", width="stretch"):
                try:
                    client.logout()
                except APIError:
                    client.set_token(None)
                st.session_state.pop("auth_token", None)
                st.session_state.pop("user", None)
                st.session_state.pop("selected_document_id", None)
                # Tell app.py not to restore the old session cookie and to delete it in the browser
                st.session_state["signed_out"] = True
                st.rerun()

    return health_data, docs, selected_id
