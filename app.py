"""
VitalForge R3 — Chat-First AI Shopping Assistant.
The Conversational Shopping Assistant That Doesn't Lie.
Production-grade, evidence-grounded conversational commerce interface.
"""

from __future__ import annotations
import json
import streamlit as st
import streamlit.components.v1 as components
from typing import Any, Dict, List, Optional

from vitalforge.engine import VitalForgeEngine
from vitalforge.core import (
    format_inr,
    t,
    get_supported_languages,
    get_language_code,
    get_language_display_name,
    DEFAULT_LANGUAGE,
    SUPPORTED_LANGUAGES,
)
from vitalforge.core.schema import ClaimType, AssistantResponse, Product
from vitalforge.auth import (
    get_auth_provider,
    validate_email,
    validate_password,
    validate_name,
    seed_demo_user_if_needed,
)

# Page Configuration
st.set_page_config(
    page_title="TruCart — Premium AI Commerce Platform",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Styling: TruCart Modern Minimalist Design System
# Warm off-white surfaces, deep charcoal/ink typography, restrained electric lime accents (#84CC16 / #4D7C0F / #A3E635)
DESIGN_SYSTEM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

/* Color Variables & Base Surfaces */
:root {
    --tc-bg-canvas: #FAFAF8;
    --tc-surface-card: #FFFFFF;
    --tc-sidebar-bg: #F4F4F1;
    --tc-border-subtle: #E5E6E3;
    --tc-border-strong: #D1D3CD;
    --tc-text-primary: #121316;
    --tc-text-secondary: #4B4E54;
    --tc-text-muted: #737780;
    --tc-accent-lime: #84CC16;
    --tc-accent-lime-light: #F7FEE7;
    --tc-accent-lime-border: #D9F99D;
    --tc-accent-lime-dark: #3F6212;
    --tc-ink-dark: #1E2024;
}

html, body, [data-testid="stAppViewContainer"] {
    background-color: #FAFAF8 !important;
    color: #121316 !important;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
}

/* Constrain main conversation area to a comfortable editorial reading width */
.main .block-container {
    max-width: 900px !important;
    padding-top: 1rem !important;
    padding-bottom: 5rem !important;
}

[data-testid="stHeader"] {
    background-color: rgba(250, 250, 248, 0.95) !important;
    backdrop-filter: blur(10px);
    border-bottom: 1px solid #E5E6E3;
}

/* Top Navigation Bar */
.trucart-top-nav {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.65rem 0 1rem 0;
    margin-bottom: 1rem;
    border-bottom: 1px solid #E5E6E3;
}

.trucart-wordmark {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-weight: 800;
    font-size: 1.45rem;
    color: #121316;
    letter-spacing: -0.035em;
    text-decoration: none;
}

.trucart-logo-dot {
    width: 10px;
    height: 10px;
    background: #84CC16;
    border-radius: 50%;
    display: inline-block;
    box-shadow: 0 0 8px rgba(132, 204, 22, 0.6);
}

/* Sidebar Styling */
[data-testid="stSidebar"] {
    background-color: #F4F4F1 !important;
    border-right: 1px solid #E5E6E3 !important;
}

/* Centered Homepage Hero */
.hero-wrapper {
    text-align: center;
    padding: 3rem 1rem 1.25rem 1rem;
    max-width: 720px;
    margin: 0 auto;
}

.brand-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.76rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #3F6212;
    background: #F7FEE7;
    padding: 0.25rem 0.85rem;
    border-radius: 9999px;
    border: 1px solid #D9F99D;
    margin-bottom: 1.25rem;
}

.hero-headline {
    font-size: 2.5rem;
    font-weight: 800;
    line-height: 1.18;
    color: #121316;
    margin-bottom: 0.75rem;
    letter-spacing: -0.03em;
}

.hero-subheadline {
    font-size: 1.05rem;
    color: #4B4E54;
    line-height: 1.55;
    margin-bottom: 1.75rem;
}

/* Filter Pills Ribbon */
.filter-pill-container {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    justify-content: center;
    margin: 0.75rem 0 1.5rem 0;
}

/* Chat Input Bar Styling */
.stTextInput > div > div > input {
    border-radius: 14px !important;
    border: 1.5px solid #D1D3CD !important;
    padding: 0.8rem 1.1rem !important;
    font-size: 1rem !important;
    background-color: #FFFFFF !important;
    color: #121316 !important;
    box-shadow: 0 2px 8px rgba(0,0,0,0.02) !important;
    transition: all 0.2s ease !important;
}

.stTextInput > div > div > input:focus {
    border-color: #84CC16 !important;
    box-shadow: 0 0 0 3px rgba(132, 204, 22, 0.25) !important;
}

/* Conversation Turn Elements */
.chat-turn-user {
    display: flex;
    justify-content: flex-end;
    margin-bottom: 1.25rem;
}

.chat-bubble-user {
    background-color: #1E2024;
    color: #FAFAF8;
    padding: 0.85rem 1.35rem;
    border-radius: 18px 18px 4px 18px;
    max-width: 82%;
    font-size: 0.98rem;
    line-height: 1.5;
    box-shadow: 0 3px 10px rgba(0, 0, 0, 0.12);
    border: 1px solid #2B2D31;
}

.chat-turn-assistant {
    margin-bottom: 1.75rem;
}

.assistant-card {
    background: #FFFFFF;
    border: 1px solid #E5E6E3;
    border-radius: 16px;
    padding: 1.35rem 1.5rem;
    box-shadow: 0 2px 12px rgba(0,0,0,0.03);
}

.assistant-badge-verified {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.75rem;
    font-weight: 700;
    color: #3F6212;
    background: #F7FEE7;
    border: 1px solid #D9F99D;
    padding: 0.2rem 0.65rem;
    border-radius: 9999px;
    margin-bottom: 0.6rem;
}

.assistant-badge-refusal {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.75rem;
    font-weight: 700;
    color: #991B1B;
    background: #FEF2F2;
    border: 1px solid #FECACA;
    padding: 0.2rem 0.65rem;
    border-radius: 9999px;
    margin-bottom: 0.6rem;
}

.assistant-badge-clarify {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.75rem;
    font-weight: 700;
    color: #92400E;
    background: #FFFBEB;
    border: 1px solid #FDE68A;
    padding: 0.2rem 0.65rem;
    border-radius: 9999px;
    margin-bottom: 0.6rem;
}

/* Product Recommendation Card */
.prod-card {
    background: #FFFFFF;
    border: 1px solid #E5E6E3;
    border-radius: 16px;
    padding: 1.25rem;
    margin-top: 0.85rem;
    margin-bottom: 0.85rem;
    transition: all 0.2s ease-in-out;
    box-shadow: 0 1px 3px rgba(0,0,0,0.02);
}

.prod-card:hover {
    border-color: #84CC16;
    box-shadow: 0 6px 20px rgba(0,0,0,0.06);
    transform: translateY(-1px);
}

.prod-brand-cat {
    font-size: 0.72rem;
    text-transform: uppercase;
    font-weight: 700;
    letter-spacing: 0.06em;
    color: #4B4E54;
    margin-bottom: 0.25rem;
}

.prod-title {
    font-size: 1.18rem;
    font-weight: 700;
    color: #121316;
    margin-bottom: 0.35rem;
    letter-spacing: -0.015em;
}

.prod-price {
    font-size: 1.4rem;
    font-weight: 800;
    color: #121316;
    margin-bottom: 0.45rem;
}

.prod-spec-pill {
    display: inline-block;
    background: #F4F4F1;
    color: #2B2D31;
    font-size: 0.74rem;
    font-weight: 600;
    padding: 0.2rem 0.55rem;
    border-radius: 6px;
    margin: 0.15rem 0.25rem 0.15rem 0;
    border: 1px solid #E5E6E3;
}

.stock-tag-in {
    font-size: 0.74rem;
    font-weight: 700;
    color: #3F6212;
    background: #F7FEE7;
    padding: 0.2rem 0.6rem;
    border-radius: 9999px;
    border: 1px solid #D9F99D;
}

.stock-tag-out {
    font-size: 0.74rem;
    font-weight: 700;
    color: #991B1B;
    background: #FEE2E2;
    padding: 0.2rem 0.6rem;
    border-radius: 9999px;
    border: 1px solid #FECACA;
}

.match-reason {
    font-size: 0.83rem;
    color: #2B2D31;
    background: #F9FAF7;
    padding: 0.55rem 0.85rem;
    border-radius: 8px;
    border-left: 3px solid #84CC16;
    margin: 0.65rem 0;
}

.citation-text {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.72rem;
    color: #4B4E54;
    background: #F4F4F1;
    padding: 0.15rem 0.45rem;
    border-radius: 4px;
}

/* Buttons */
div.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    font-size: 0.88rem;
    transition: all 0.15s ease;
    border: 1px solid #D1D3CD;
    background: #FFFFFF;
    color: #121316;
}

div.stButton > button:hover {
    border-color: #84CC16;
    color: #121316;
    box-shadow: 0 2px 8px rgba(132, 204, 22, 0.15);
}

div.stButton > button[kind="primary"] {
    background-color: #1E2024 !important;
    border-color: #1E2024 !important;
    color: #FFFFFF !important;
}

div.stButton > button[kind="primary"]:hover {
    background-color: #121316 !important;
    border-color: #84CC16 !important;
    box-shadow: 0 0 0 2px rgba(132, 204, 22, 0.3) !important;
}

#MainMenu, footer {visibility: hidden;}
</style>
"""

st.markdown(DESIGN_SYSTEM_CSS, unsafe_allow_html=True)


@st.cache_resource
def get_engine() -> VitalForgeEngine:
    """Initialize and cache the deterministic VitalForge shopping engine."""
    return VitalForgeEngine()


@st.cache_resource
def get_auth():
    """Initialize authentication provider and pre-seed demo account if needed."""
    provider = get_auth_provider()
    seed_demo_user_if_needed(provider)
    return provider


engine = get_engine()
auth_provider = get_auth()

# Initialize Session State
if "authenticated_user" not in st.session_state:
    st.session_state.authenticated_user = None

if "session_token" not in st.session_state:
    st.session_state.session_token = None

if "chat_session" not in st.session_state:
    st.session_state.chat_session = engine.create_session()

if "messages" not in st.session_state:
    st.session_state.messages = []

if "saved_products" not in st.session_state:
    st.session_state.saved_products = {}  # sku -> Product

if "compare_skus" not in st.session_state:
    st.session_state.compare_skus = []

if "active_tab" not in st.session_state:
    st.session_state.active_tab = "chat"

if "selected_language" not in st.session_state:
    st.session_state.selected_language = DEFAULT_LANGUAGE

if "transcribed_query" not in st.session_state:
    st.session_state.transcribed_query = ""

if "last_submitted_query" not in st.session_state:
    st.session_state.last_submitted_query = ""

if "last_search_results" not in st.session_state:
    st.session_state.last_search_results = None

# Auto-restore session from URL token parameter if user is not in session_state
if st.session_state.authenticated_user is None:
    token_param = st.query_params.get("st")
    if token_param:
        tok = token_param[0] if isinstance(token_param, list) else str(token_param)
        restored_u = auth_provider.get_user_by_token(tok)
        if restored_u:
            st.session_state.authenticated_user = restored_u
            st.session_state.session_token = tok
            # Restore user language preference
            saved_lang = auth_provider.get_user_data(restored_u.id, "language")
            if saved_lang in SUPPORTED_LANGUAGES:
                st.session_state.selected_language = saved_lang
            # Restore saved products
            saved_skus = auth_provider.get_user_data(restored_u.id, "saved_products") or []
            st.session_state.saved_products = {
                sku: engine.catalog_repo.get_by_sku(sku)
                for sku in saved_skus
                if engine.catalog_repo.get_by_sku(sku) is not None
            }


def get_current_lang() -> str:
    """Retrieve the currently active language code."""
    return st.session_state.get("selected_language", DEFAULT_LANGUAGE)


def handle_query_submission(query_text: str):
    """Processes query cleanly, preventing duplicate submissions or empty queries."""
    clean_text = query_text.strip() if query_text else ""
    if not clean_text:
        return
    st.session_state.last_submitted_query = clean_text
    st.session_state.transcribed_query = clean_text
    st.session_state.messages.append({"role": "user", "content": clean_text})
    response = engine.process_query(st.session_state.chat_session, clean_text)
    st.session_state.last_search_results = response
    st.session_state.messages.append({"role": "assistant", "response": response})


def reset_active_chat():
    """Starts a new chat session while keeping saved products intact."""
    st.session_state.chat_session = engine.create_session()
    st.session_state.messages = []
    st.session_state.transcribed_query = ""
    st.session_state.last_submitted_query = ""
    st.session_state.last_search_results = None
    st.rerun()


def toggle_save_product(prod: Product):
    """Save or unsave a product from the customer's bookmarks with user-level isolation."""
    if prod.sku in st.session_state.saved_products:
        del st.session_state.saved_products[prod.sku]
    else:
        st.session_state.saved_products[prod.sku] = prod

    # Persist in user-isolated storage
    user = st.session_state.get("authenticated_user")
    if user and hasattr(user, "id"):
        try:
            skus = list(st.session_state.saved_products.keys())
            auth_provider.set_user_data(user.id, "saved_products", skus)
        except Exception:
            pass

    st.rerun()


def toggle_compare_product(sku: str):
    """Add or remove SKU from comparison list."""
    if sku in st.session_state.compare_skus:
        st.session_state.compare_skus.remove(sku)
    else:
        if len(st.session_state.compare_skus) < 3:
            st.session_state.compare_skus.append(sku)
    st.rerun()


def logout_user():
    """Revoke session token, clear user session state, and return to authentication view."""
    token = st.session_state.get("session_token")
    if token:
        try:
            auth_provider.logout(token)
        except Exception:
            pass
    if "st" in st.query_params:
        del st.query_params["st"]
    if "vq" in st.query_params:
        del st.query_params["vq"]
    st.session_state.authenticated_user = None
    st.session_state.session_token = None
    st.session_state.messages = []
    st.session_state.saved_products = {}
    st.session_state.compare_skus = []
    st.session_state.transcribed_query = ""
    st.session_state.last_submitted_query = ""
    st.session_state.last_search_results = None
    st.session_state.chat_session = engine.create_session()
    st.rerun()


# ==========================================
# SIDEBAR NAVIGATION & UTILITIES
# ==========================================
with st.sidebar:
    lang = get_current_lang()

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:0.6rem; margin-bottom:1.1rem;">
            <span class="trucart-logo-dot"></span>
            <div>
                <div style="font-weight:800; font-size:1.25rem; color:#121316; line-height:1.2; letter-spacing:-0.025em;">{t("app_title", lang)}</div>
                <div style="font-size:0.75rem; color:#4B4E54; font-weight:600;">{t("tagline", lang)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    user = st.session_state.get("authenticated_user")
    if user:
        # Authenticated Customer Badge
        st.markdown(
            f"""
            <div style="background:#FFFFFF; border:1px solid #E5E6E3; border-radius:12px; padding:0.75rem 1rem; margin-bottom:1rem; box-shadow:0 1px 4px rgba(0,0,0,0.02);">
                <div style="font-size:0.7rem; text-transform:uppercase; font-weight:700; color:#3F6212; letter-spacing:0.06em;">{t("auth_customer_badge", lang)}</div>
                <div style="font-weight:700; color:#121316; font-size:0.95rem; margin-top:0.15rem;">👤 {user.name}</div>
                <div style="font-size:0.75rem; color:#737780; word-break:break-all;">{user.email}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c_sb1, c_sb2 = st.columns(2)
        with c_sb1:
            if st.button(t("new_chat_button", lang), type="primary", use_container_width=True):
                reset_active_chat()
        with c_sb2:
            if st.button(t("logout_button", lang), use_container_width=True):
                logout_user()

        st.markdown("<hr style='margin:1rem 0; border:none; border-bottom:1px solid #E5E6E3;'>", unsafe_allow_html=True)

        # Active Session Constraints
        active_constraints = st.session_state.chat_session.get_summary_of_constraints()
        if active_constraints:
            st.markdown(f"**{t('active_constraints_header', lang)}**")
            for k, v in active_constraints.items():
                if k == "max_price" and v:
                    st.caption(f"• **{t('budget_ceiling', lang)}:** {format_inr(v)}")
                elif k == "min_price" and v:
                    st.caption(f"• **{t('budget_floor', lang)}:** {format_inr(v)}")
                elif k == "categories" and v:
                    st.caption(f"• **{t('category', lang)}:** {', '.join(v)}")
                elif k == "brand_preferences" and v:
                    st.caption(f"• **{t('brand', lang)}:** {', '.join(v)}")
                elif k == "required_attributes" and v:
                    specs_desc = ", ".join(f"{sk}: {sv}" for sk, sv in v.items())
                    st.caption(f"• **{t('specs', lang)}:** {specs_desc}")
            if st.button(t("clear_constraints_button", lang), use_container_width=True):
                st.session_state.chat_session.reset()
                st.rerun()
            st.markdown("<hr style='margin:1rem 0; border:none; border-bottom:1px solid #E5E0D5;'>", unsafe_allow_html=True)

        # Saved Products Drawer
        saved_count = len(st.session_state.saved_products)
        with st.expander(t("saved_products_drawer", lang, count=saved_count), expanded=(saved_count > 0)):
            if saved_count == 0:
                st.caption(t("no_saved_products", lang))
            else:
                for s_sku, s_prod in list(st.session_state.saved_products.items()):
                    c_s1, c_s2 = st.columns([3, 1])
                    with c_s1:
                        st.markdown(f"**{s_prod.name}**")
                        st.caption(f"{format_inr(s_prod.price)} • `{s_prod.sku}`")
                    with c_s2:
                        if st.button("✕", key=f"del_saved_{s_sku}", help="Remove from saved"):
                            del st.session_state.saved_products[s_sku]
                            try:
                                auth_provider.set_user_data(user.id, "saved_products", list(st.session_state.saved_products.keys()))
                            except Exception:
                                pass
                            st.rerun()

                if saved_count >= 2:
                    if st.button(t("compare_saved_button", lang), use_container_width=True):
                        skus = list(st.session_state.saved_products.keys())[:2]
                        handle_query_submission(f"Compare {skus[0]} and {skus[1]}")
                        st.rerun()

        # Compare Tray
        compare_count = len(st.session_state.compare_skus)
        if compare_count > 0:
            with st.expander(t("comparison_tray_header", lang, count=compare_count), expanded=True):
                for c_sku in st.session_state.compare_skus:
                    p_item = engine.catalog_repo.get_by_sku(c_sku)
                    if p_item:
                        st.caption(f"• **{p_item.name}** ({format_inr(p_item.price)})")
                col_cmp_run, col_cmp_clr = st.columns(2)
                with col_cmp_run:
                    if compare_count >= 2:
                        if st.button(t("run_compare_button", lang), use_container_width=True):
                            handle_query_submission(f"Compare {' and '.join(st.session_state.compare_skus[:2])}")
                            st.rerun()
                with col_cmp_clr:
                    if st.button(t("clear_button", lang), use_container_width=True):
                        st.session_state.compare_skus = []
                        st.rerun()
    else:
        # Unauthenticated Sidebar View
        st.markdown(
            f"""
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:0.85rem 1rem; margin-bottom:1.25rem;">
                <div style="font-weight:700; font-size:0.88rem; color:#0F172A; margin-bottom:0.25rem;">{t("auth_required_title", lang)}</div>
                <div style="font-size:0.78rem; color:#4B5563; line-height:1.45;">
                    {t("auth_required_desc", lang)}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Verified Policies & Guarantees (Clean, on-demand accordion)
    with st.expander(t("verified_policies_header", lang), expanded=False):
        st.markdown(
            f"""
            {t("policy_returns", lang)}
            {t("policy_shipping", lang)}
            {t("policy_warranty", lang)}
            {t("policy_price_match", lang)}
            """
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.caption(t("grounding_caption", lang))
    st.caption(t("currency_caption", lang))


# ==========================================
# REUSABLE RENDERING HELPERS
# ==========================================
def render_product_card_ui(
    prod: Product,
    match_rationale: Optional[str] = None,
    card_key: Optional[str] = None,
):
    """Render a clean, high-density product card with genuine catalogue attributes."""
    lang = get_current_lang()
    is_saved = prod.sku in st.session_state.saved_products
    is_in_compare = prod.sku in st.session_state.compare_skus

    stock_badge = (
        f'<span class="stock-tag-in">{t("badge_in_stock", lang, qty=prod.stock_quantity)}</span>'
        if prod.in_stock and prod.stock_quantity > 0
        else f'<span class="stock-tag-out">{t("badge_out_of_stock", lang)}</span>'
    )

    specs_chips = "".join(
        f'<span class="prod-spec-pill">{k.replace("_", " ").title()}: {v}</span>'
        for k, v in list(prod.attributes.items())[:4]
    )

    rationale_html = f'<div class="match-reason">💡 {match_rationale}</div>' if match_rationale else ""
    citation_text = f"{t('citation_label', lang)} [CATALOG:{prod.sku}#price]"

    st.markdown(
        f"""
        <div class="prod-card">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.25rem;">
                <div class="prod-brand-cat">{prod.brand} • {prod.category}</div>
                <div>{stock_badge}</div>
            </div>
            <div class="prod-title">{prod.name}</div>
            <div class="prod-price">{format_inr(prod.price)}</div>
            <div style="color:#4B5563; font-size:0.86rem; margin-bottom:0.55rem; line-height:1.4;">
                {prod.description}
            </div>
            <div style="margin-bottom:0.4rem;">
                {specs_chips}
            </div>
            {rationale_html}
            <div style="display:flex; justify-content:space-between; align-items:center; margin-top:0.6rem; padding-top:0.5rem; border-top:1px solid #F3F4F6;">
                <span class="citation-text">{citation_text}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Action Buttons on Product Card with deterministic, globally unique key suffix
    suffix = f"{prod.sku}_{card_key}" if card_key else f"{prod.sku}_default"
    c_act1, c_act2, c_act3 = st.columns([1, 1, 2])
    with c_act1:
        save_label = t("btn_saved", lang) if is_saved else t("btn_save", lang)
        if st.button(save_label, key=f"btn_save_{suffix}", use_container_width=True):
            toggle_save_product(prod)
    with c_act2:
        compare_label = t("btn_compared", lang) if is_in_compare else t("btn_compare", lang)
        if st.button(compare_label, key=f"btn_cmp_{suffix}", use_container_width=True):
            toggle_compare_product(prod.sku)
    with c_act3:
        ask_label = t("btn_ask_about", lang, name=prod.name.split()[0])
        if st.button(ask_label, key=f"btn_ask_{suffix}", use_container_width=True):
            handle_query_submission(f"Tell me more about {prod.name} ({prod.sku}) and check its specs and warranty")
            st.rerun()


def render_assistant_turn(resp: AssistantResponse, turn_id: Any = 0):
    """Render assistant turn separating verified matches, empty-result department guidance, policy refusals, and clarifications."""
    lang = get_current_lang()

    # Differentiate missing product / zero-match queries from policy boundary refusals
    has_policy_citations = any(c.claim_type == ClaimType.REFUSAL and c.citations for c in resp.claims)
    is_empty_catalog_match = resp.is_refusal and not has_policy_citations

    if is_empty_catalog_match:
        # Reassuring, helpful empty state card with department guidance
        st.markdown(
            f"""
            <div class="assistant-card" style="border-left: 4px solid #84CC16; background: #FFFFFF;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                    <div style="display:inline-flex; align-items:center; gap:0.35rem; font-size:0.75rem; font-weight:700; color:#3F6212; background:#F7FEE7; border:1px solid #D9F99D; padding:0.2rem 0.65rem; border-radius:9999px;">
                        {t("badge_no_matches", lang)}
                    </div>
                    <span style="font-size:0.75rem; font-weight:600; color:#737780;">{t("zero_hallucinations", lang)}</span>
                </div>
                <div style="font-size:1.05rem; font-weight:700; color:#121316; margin-bottom:0.35rem;">
                    {t("empty_state_title", lang)}
                </div>
                <div style="font-size:0.95rem; color:#121316; line-height:1.55; margin-bottom:0.6rem;">
                    {resp.summary}
                </div>
                <div style="font-size:0.83rem; color:#4B4E54; line-height:1.45;">
                    {t("empty_state_desc", lang)}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Actionable department exploration pills
        st.markdown(
            f"<div style='font-size:0.83rem; font-weight:700; color:#121316; margin-top:0.65rem; margin-bottom:0.35rem;'>{t('explore_categories_label', lang)}</div>",
            unsafe_allow_html=True,
        )
        c_em1, c_em2, c_em3, c_em4 = st.columns(4)
        with c_em1:
            if st.button(t("cat_laptops", lang), key=f"btn_em_lap_{turn_id}", use_container_width=True):
                handle_query_submission("Show me all laptops")
                st.rerun()
        with c_em2:
            if st.button(t("cat_audio", lang), key=f"btn_em_aud_{turn_id}", use_container_width=True):
                handle_query_submission("Show me audio and headphones")
                st.rerun()
        with c_em3:
            if st.button(t("cat_footwear", lang), key=f"btn_em_ftw_{turn_id}", use_container_width=True):
                handle_query_submission("Show me running shoes and footwear")
                st.rerun()
        with c_em4:
            if st.button(t("cat_kitchen", lang), key=f"btn_em_ktc_{turn_id}", use_container_width=True):
                handle_query_submission("Show me kitchen coffee appliances")
                st.rerun()

    elif resp.is_refusal:
        st.markdown(
            f"""
            <div class="assistant-card" style="border-left: 4px solid #DC2626;">
                <div class="assistant-badge-refusal">{t("badge_policy_refusal", lang)}</div>
                <div style="font-size: 0.98rem; color: #1F2937; line-height: 1.5; margin-bottom: 0.5rem;">
                    {resp.summary}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        # Policy Citation rule details
        for claim in resp.claims:
            if claim.claim_type == ClaimType.REFUSAL:
                for cit in claim.citations:
                    st.caption(t("policy_enforcement", lang, citation=cit.to_citation_str()))

    elif resp.requires_clarification:
        st.markdown(
            f"""
            <div class="assistant-card" style="border-left: 4px solid #D97706;">
                <div class="assistant-badge-clarify">{t("badge_clarification", lang)}</div>
                <div style="font-size: 0.98rem; color: #1F2937; line-height: 1.5;">
                    {resp.summary}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    else:
        st.markdown(
            f"""
            <div class="assistant-card" style="border-left: 4px solid #84CC16;">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <div class="assistant-badge-verified">{t("badge_verified_match", lang)}</div>
                    <span style="font-size:0.75rem; font-weight:600; color:#737780;">{t("zero_hallucinations", lang)}</span>
                </div>
                <div style="font-size: 0.98rem; color: #121316; line-height: 1.55; margin-top:0.35rem; margin-bottom: 0.5rem;">
                    {resp.summary}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Render Recommended Product Cards with distinct turn and index keys
        if resp.recommended_products:
            st.markdown(f"<div style='margin-top:0.75rem; font-weight:700; color:#111827; font-size:1.05rem;'>{t('verified_recommendations_header', lang)}</div>", unsafe_allow_html=True)
            for prod_idx, prod in enumerate(resp.recommended_products):
                # Find matching rationale claim for this product
                rationale = None
                for c in resp.claims:
                    if c.claim_type == ClaimType.RECOMMENDATION and (prod.category.lower() in c.text.lower() or prod.name.lower() in c.text.lower()):
                        rationale = c.text
                        break
                card_key = f"t{turn_id}_p{prod_idx}"
                render_product_card_ui(prod, match_rationale=rationale, card_key=card_key)

        # Expandable Verified Facts & Source Citations
        facts = [c for c in resp.claims if c.claim_type == ClaimType.VERIFIED_FACT]
        if facts:
            with st.expander(t("citations_audit_proof", lang), expanded=False):
                for f in facts:
                    st.markdown(f"- **{f.text}**")
                    for cit in f.citations:
                        st.caption(f"  {t('verified_truth_citation', lang, citation=cit.to_citation_str())}")

    # Browser-native Text-To-Speech (TTS) Voice Controls (Explicit playback only, never autoplays)
    # Available for all responses so users can listen to explanations, refusals, and product matches!
    clean_speech_text = resp.summary.replace('"', '\\"').replace("'", "\\'").replace("\n", " ")
    render_voice_response_controls(clean_speech_text, turn_id=turn_id, lang=lang)


def render_voice_response_controls(text_to_speak: str, turn_id: Any = 0, lang: str = "en"):
    """
    Renders browser-supported Text-to-Speech (TTS) playback controls.
    Explicit play/stop controls with browser voice selection.
    Never autoplays audio. Gracefully degrades if Web Speech Synthesis is unavailable.
    """
    voice_locale = "en-IN" if lang == "en" else ("hi-IN" if lang == "hi" else "te-IN")
    play_label = t("voice_speak_response", lang)
    stop_label = t("voice_stop_speaking", lang)

    tts_html = f"""
    <div id="tts-container-{turn_id}" style="margin-top:0.6rem; padding:0.45rem 0.75rem; background:#FAFAF8; border:1px solid #E5E6E3; border-radius:10px; display:inline-flex; align-items:center; gap:0.6rem; font-family:'Plus Jakarta Sans',sans-serif; font-size:0.82rem;">
        <button id="tts-btn-play-{turn_id}" onclick="playTTS_{turn_id}()" style="background:#FFFFFF; border:1px solid #D1D3CD; color:#121316; padding:0.25rem 0.65rem; border-radius:6px; font-weight:600; cursor:pointer; font-size:0.8rem; display:inline-flex; align-items:center; gap:0.35rem;">
            {play_label}
        </button>
        <button id="tts-btn-stop-{turn_id}" onclick="stopTTS_{turn_id}()" style="background:#FFFFFF; border:1px solid #D1D3CD; color:#991B1B; padding:0.25rem 0.65rem; border-radius:6px; font-weight:600; cursor:pointer; font-size:0.8rem; display:inline-flex; align-items:center; gap:0.35rem;">
            {stop_label}
        </button>
        <select id="tts-voice-select-{turn_id}" onchange="changeVoice_{turn_id}()" style="border:1px solid #D1D3CD; border-radius:6px; padding:0.2rem 0.4rem; font-size:0.75rem; background:#FFFFFF; color:#4B4E54; max-width:180px;">
            <option value="">Browser Voice (Default)</option>
        </select>
        <span id="tts-status-{turn_id}" style="font-size:0.75rem; color:#737780;"></span>
    </div>

    <script>
    (function() {{
        var synth = window.speechSynthesis;
        var text = "{text_to_speak}";
        var locale = "{voice_locale}";
        var voices = [];
        var voiceSelect = document.getElementById("tts-voice-select-{turn_id}");
        var statusSpan = document.getElementById("tts-status-{turn_id}");

        function populateVoices() {{
            if (!synth) {{
                if (statusSpan) statusSpan.innerText = "Speech synthesis unsupported";
                return;
            }}
            voices = synth.getVoices();
            if (!voices || voices.length === 0) return;
            voiceSelect.innerHTML = "";
            
            // Add matched language voices first
            var matchFound = false;
            voices.forEach(function(voice, index) {{
                var opt = document.createElement("option");
                opt.value = index;
                opt.text = voice.name + " (" + voice.lang + ")";
                if (voice.lang && (voice.lang.startsWith("{lang}") || voice.lang.includes(locale))) {{
                    opt.selected = true;
                    matchFound = true;
                }}
                voiceSelect.appendChild(opt);
            }});
            if (!matchFound && voices.length > 0) {{
                voiceSelect.selectedIndex = 0;
            }}
        }}

        if (synth) {{
            populateVoices();
            if (synth.onvoiceschanged !== undefined) {{
                synth.onvoiceschanged = populateVoices;
            }}
        }}

        window.playTTS_{turn_id} = function() {{
            if (!synth) {{
                alert("Speech synthesis is not supported on this browser.");
                return;
            }}
            synth.cancel(); // Stop any previous speech
            var utter = new SpeechSynthesisUtterance(text);
            utter.lang = locale;
            utter.rate = 1.0;
            
            var selectedIdx = voiceSelect.value;
            if (voices[selectedIdx]) {{
                utter.voice = voices[selectedIdx];
            }}

            utter.onstart = function() {{
                if (statusSpan) statusSpan.innerText = "Speaking...";
            }};
            utter.onend = function() {{
                if (statusSpan) statusSpan.innerText = "";
            }};
            utter.onerror = function() {{
                if (statusSpan) statusSpan.innerText = "Speech playback error";
            }};
            synth.speak(utter);
        }};

        window.stopTTS_{turn_id} = function() {{
            if (synth) {{
                synth.cancel();
                if (statusSpan) statusSpan.innerText = "";
            }}
        }};

        window.changeVoice_{turn_id} = function() {{
            // Ready for next speech invocation
        }};
    }})();
    </script>
    """
    components.html(tts_html, height=48)


def render_voice_input_widget(lang: str = "en", widget_id: str = "hero"):
    """
    Renders browser-supported Web Speech Recognition microphone component.
    Fills transcript into search pipeline, shows clear UI states, and auto-submits.
    Gracefully notifies on permission denial, recognition error, or unsupported browser.
    """
    voice_locale = "en-IN" if lang == "en" else ("hi-IN" if lang == "hi" else "te-IN")
    listen_tooltip = t("voice_input_tooltip", lang)

    voice_html = f"""
    <div style="font-family:'Plus Jakarta Sans',sans-serif; margin: 0.25rem 0;">
        <div style="display:flex; align-items:center; gap:0.5rem; justify-content:center;">
            <button id="mic-btn-{widget_id}" onclick="toggleRecognition_{widget_id}()" title="{listen_tooltip}" style="background:#FFFFFF; border:1.5px solid #84CC16; color:#121316; border-radius:9999px; padding:0.35rem 0.95rem; font-size:0.83rem; font-weight:700; cursor:pointer; display:inline-flex; align-items:center; gap:0.45rem; box-shadow:0 1px 4px rgba(132,204,22,0.2); transition:all 0.15s ease;">
                <span id="mic-icon-{widget_id}">🎤</span>
                <span id="mic-text-{widget_id}">{listen_tooltip}</span>
            </button>
        </div>
        <div id="mic-status-{widget_id}" style="text-align:center; font-size:0.8rem; color:#4B4E54; margin-top:0.4rem; min-height:1.4rem;"></div>
    </div>

    <script>
    (function() {{
        var SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        var recognition = null;
        var isListening = false;
        var statusEl = document.getElementById("mic-status-{widget_id}");
        var btnEl = document.getElementById("mic-btn-{widget_id}");
        var iconEl = document.getElementById("mic-icon-{widget_id}");
        var textEl = document.getElementById("mic-text-{widget_id}");

        window.populateParentInput_{widget_id} = function(cleanQ) {{
            if (!cleanQ || !cleanQ.trim()) return;
            var text = cleanQ.trim();
            try {{
                var doc = window.parent.document;
                // Target hero text input or any active text input
                var input = doc.querySelector('input[data-testid="stTextInputRootElement"] input') || 
                            doc.querySelector('input[aria-label*="Describe"]') || 
                            doc.querySelector('[data-testid="stTextInput"] input') ||
                            doc.querySelector('input[type="text"]');
                if (input) {{
                    var nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                    nativeSetter.call(input, text);
                    input.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    input.dispatchEvent(new Event('change', {{ bubbles: true }}));
                    input.focus();
                }}
                // Target conversation follow-up chat input textarea
                var textarea = doc.querySelector('textarea[data-testid="stChatInputTextArea"]') ||
                               doc.querySelector('[data-testid="stChatInput"] textarea');
                if (textarea) {{
                    var nativeSetter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
                    nativeSetter.call(textarea, text);
                    textarea.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    textarea.dispatchEvent(new Event('change', {{ bubbles: true }}));
                    textarea.focus();
                }}
            }} catch(e) {{}}
        }};

        window.submitVoiceQuery_{widget_id} = function(encodedQuery) {{
            var queryText = decodeURIComponent(encodedQuery || "");
            if (!queryText || !queryText.trim()) return;
            var cleanText = queryText.trim();
            
            // 1. Ensure parent input is filled
            window.populateParentInput_{widget_id}(cleanText);

            // 2. Submit the active form or chat input without page reload
            try {{
                var doc = window.parent.document;

                // Priority A: In conversation mode with chat input
                var chatBtn = doc.querySelector('button[data-testid="stChatInputSubmitButton"]') ||
                              doc.querySelector('[data-testid="stChatInput"] button');
                if (chatBtn && !chatBtn.disabled) {{
                    chatBtn.click();
                    return;
                }}

                // Priority B: In hero mode with st.form
                var form = doc.querySelector('form[data-testid="stForm"]') || doc.querySelector('form');
                if (form) {{
                    var submitBtn = form.querySelector('button[type="submit"]') ||
                                    form.querySelector('button[data-testid="baseButton-primaryFormSubmit"]') ||
                                    form.querySelector('button[kind="primaryFormSubmit"]') ||
                                    form.querySelector('button[kind="primary"]');
                    if (submitBtn) {{
                        submitBtn.click();
                        return;
                    }}
                }}

                // Priority C: Trigger Enter key event on the active text input
                var activeInput = doc.querySelector('input[type="text"]') || doc.querySelector('textarea');
                if (activeInput) {{
                    activeInput.dispatchEvent(new KeyboardEvent('keydown', {{
                        key: 'Enter',
                        code: 'Enter',
                        keyCode: 13,
                        which: 13,
                        bubbles: true
                    }}));
                }}
            }} catch(err) {{
                console.error("TrueCart voice submit error:", err);
            }}
        }};

        if (!SpeechRec) {{
            if (btnEl) {{
                btnEl.onclick = function() {{
                    if (statusEl) statusEl.innerHTML = "<span style='color:#991B1B;'>⚠️ Browser speech recognition not supported. Please use the search bar.</span>";
                }};
            }}
            return;
        }}

        recognition = new SpeechRec();
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = "{voice_locale}";

        recognition.onstart = function() {{
            isListening = true;
            if (statusEl) statusEl.innerHTML = "<span style='color:#3F6212; font-weight:600;'>🟢 Listening in {voice_locale}... Speak your shopping query now.</span>";
            if (btnEl) {{
                btnEl.style.background = "#F7FEE7";
                btnEl.style.borderColor = "#65A30D";
            }}
            if (iconEl) iconEl.innerText = "🔴";
            if (textEl) textEl.innerText = "Listening...";
        }};

        recognition.onresult = function(event) {{
            var transcript = event.results[0][0].transcript;
            if (transcript && transcript.trim()) {{
                var cleanQ = transcript.trim();
                // Immediately populate search input so customer sees their spoken query
                window.populateParentInput_{widget_id}(cleanQ);

                if (statusEl) {{
                    var safeQ = cleanQ.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
                    statusEl.innerHTML = "<span style='color:#3F6212; font-weight:700;'>✅ Transcribed:</span> \\"" + safeQ + "\\" &nbsp;&bull;&nbsp; <button id='voice-search-btn-" + "{widget_id}" + "' onclick=\\"window.submitVoiceQuery_{widget_id}('" + encodeURIComponent(cleanQ) + "')\\" style='background:#121316; color:#FFFFFF; border:none; padding:4px 12px; border-radius:6px; font-size:0.8rem; font-weight:700; cursor:pointer;'>Search Now ↵</button>";
                }}
            }} else {{
                if (statusEl) statusEl.innerHTML = "<span style='color:#737780;'>Empty speech input received. Click mic to retry.</span>";
            }}
        }};

        recognition.onerror = function(event) {{
            isListening = false;
            resetBtn();
            if (event.error === 'not-allowed' || event.error === 'permission-denied') {{
                if (statusEl) statusEl.innerHTML = "<span style='color:#991B1B;'>🚫 Microphone access denied. Allow microphone permission in browser settings.</span>";
            }} else if (event.error === 'no-speech') {{
                if (statusEl) statusEl.innerHTML = "<span style='color:#737780;'>No speech detected. Click mic to retry.</span>";
            }} else {{
                if (statusEl) statusEl.innerHTML = "<span style='color:#991B1B;'>Speech error: " + event.error + "</span>";
            }}
        }};

        recognition.onend = function() {{
            isListening = false;
            resetBtn();
        }};

        function resetBtn() {{
            if (btnEl) {{
                btnEl.style.background = "#FFFFFF";
                btnEl.style.borderColor = "#84CC16";
            }}
            if (iconEl) iconEl.innerText = "🎤";
            if (textEl) textEl.innerText = "{listen_tooltip}";
        }}

        window.toggleRecognition_{widget_id} = function() {{
            if (isListening) {{
                recognition.stop();
            }} else {{
                try {{
                    recognition.start();
                }} catch(err) {{
                    if (statusEl) statusEl.innerHTML = "<span style='color:#991B1B;'>Microphone error: " + err.message + "</span>";
                }}
            }}
        }};
    }})();
    </script>
    """
    components.html(voice_html, height=72)


def render_top_navigation():
    """Renders the top navigation header with TruCart wordmark, language selector, and user status."""
    lang = get_current_lang()
    user = st.session_state.get("authenticated_user")

    nav_col1, nav_col2, nav_col3 = st.columns([5, 3, 2])
    with nav_col1:
        st.markdown(
            f"""
            <div class="trucart-wordmark">
                <span class="trucart-logo-dot"></span>
                <span>{t("app_title", lang)}</span>
                <span style="font-size:0.75rem; font-weight:600; color:#737780; margin-left:0.25rem;">PRO</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with nav_col2:
        lang_labels = ["English", "हिन्दी (Hindi)", "తెలుగు (Telugu)"]
        current_label = get_language_display_name(lang)
        lang_idx = lang_labels.index(current_label) if current_label in lang_labels else 0

        selected_display = st.selectbox(
            "🌐",
            options=lang_labels,
            index=lang_idx,
            key="ui_language_select_top_nav",
            label_visibility="collapsed",
        )
        new_lang_code = get_language_code(selected_display)
        if new_lang_code != lang:
            st.session_state.selected_language = new_lang_code
            if user and hasattr(user, "id"):
                try:
                    auth_provider.set_user_data(user.id, "language", new_lang_code)
                except Exception:
                    pass
            st.rerun()

    with nav_col3:
        if user:
            if st.button(t("logout_button", lang), key="top_nav_logout", use_container_width=True):
                logout_user()
        else:
            st.markdown(
                f"<div style='text-align:right; font-size:0.8rem; font-weight:600; color:#3F6212; padding-top:0.35rem;'>🛡️ {t('trust_badge', lang).split('•')[0].strip()}</div>",
                unsafe_allow_html=True,
            )

    st.markdown("<div style='border-bottom:1px solid #E5E6E3; margin-bottom:1.25rem;'></div>", unsafe_allow_html=True)


# ==========================================
# AUTHENTICATION VIEW
# ==========================================
def render_auth_view():
    """Renders the secure customer login and registration screen."""
    render_top_navigation()
    lang = get_current_lang()
    st.markdown(
        f"""
        <div class="hero-wrapper" style="padding-top: 2rem; padding-bottom: 1.5rem;">
            <div class="brand-pill">{t("trust_badge", lang)}</div>
            <h1 class="hero-headline" style="font-size: 2.15rem;">{t("auth_portal_title", lang)}</h1>
            <p class="hero-subheadline">
                {t("auth_portal_subheadline", lang)}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_signin, tab_register = st.tabs([t("tab_signin", lang), t("tab_register", lang)])

    with tab_signin:
        c_hint, c_quick = st.columns([3, 1])
        with c_hint:
            st.markdown(
                f"""
                <div style="background:#F0FDF4; border:1px solid #BBF7D0; border-radius:10px; padding:0.65rem 0.95rem; margin-bottom:0.75rem; font-size:0.86rem; color:#166534;">
                    {t("demo_account_hint", lang)}
                </div>
                """,
                unsafe_allow_html=True,
            )
        with c_quick:
            if st.button("🚀 Demo Login", key="btn_quick_demo_signin", use_container_width=True):
                auth_res = auth_provider.login(email="demo@vitalforge.in", password="DemoPassword123")
                if auth_res.success:
                    st.session_state.authenticated_user = auth_res.user
                    st.session_state.session_token = auth_res.session_token
                    st.query_params["st"] = auth_res.session_token
                    st.session_state.messages = []
                    st.session_state.compare_skus = []
                    st.session_state.chat_session = engine.create_session()
                    st.rerun()

        with st.form("login_form", clear_on_submit=False):
            login_email = st.text_input(t("email_label", lang), placeholder=t("email_placeholder", lang), key="login_email_input")
            login_password = st.text_input(t("password_label", lang), type="password", placeholder=t("password_placeholder", lang), key="login_pass_input")
            submit_login = st.form_submit_button(t("signin_button", lang), type="primary", use_container_width=True)

            if submit_login:
                if not login_email or not login_password:
                    st.error(t("err_enter_email_password", lang))
                else:
                    auth_res = auth_provider.login(email=login_email.strip(), password=login_password)
                    if auth_res.success:
                        st.session_state.authenticated_user = auth_res.user
                        st.session_state.session_token = auth_res.session_token
                        st.query_params["st"] = auth_res.session_token
                        st.session_state.messages = []
                        st.session_state.compare_skus = []
                        st.session_state.chat_session = engine.create_session()

                        # Restore user-scoped language preference if previously saved
                        saved_lang = auth_provider.get_user_data(auth_res.user.id, "language")
                        if saved_lang in SUPPORTED_LANGUAGES:
                            st.session_state.selected_language = saved_lang

                        # Restore user-scoped saved products
                        saved_skus = auth_provider.get_user_data(auth_res.user.id, "saved_products") or []
                        st.session_state.saved_products = {
                            sku: engine.catalog_repo.get_by_sku(sku)
                            for sku in saved_skus
                            if engine.catalog_repo.get_by_sku(sku) is not None
                        }
                        st.rerun()
                    else:
                        st.error(f"{t('auth_failed_prefix', lang)}: {auth_res.error_message}")

    with tab_register:
        with st.form("register_form", clear_on_submit=False):
            reg_name = st.text_input(t("fullname_label", lang), placeholder=t("fullname_placeholder", lang), key="reg_name_input")
            reg_email = st.text_input(t("email_label", lang), placeholder=t("email_placeholder", lang), key="reg_email_input")
            reg_password = st.text_input(t("reg_password_label", lang), type="password", placeholder=t("reg_password_placeholder", lang), key="reg_pass_input")
            reg_confirm = st.text_input(t("confirm_password_label", lang), type="password", placeholder=t("confirm_password_placeholder", lang), key="reg_confirm_input")
            submit_register = st.form_submit_button(t("create_account_button", lang), type="primary", use_container_width=True)

            if submit_register:
                valid_name, err_name = validate_name(reg_name)
                valid_email, err_email = validate_email(reg_email)
                valid_pwd, err_pwd = validate_password(reg_password)

                if not valid_name:
                    st.error(err_name)
                elif not valid_email:
                    st.error(err_email)
                elif not valid_pwd:
                    st.error(err_pwd)
                elif reg_password != reg_confirm:
                    st.error(t("err_passwords_mismatch", lang))
                else:
                    reg_res = auth_provider.register(
                        email=reg_email.strip(),
                        password=reg_password,
                        name=reg_name.strip(),
                    )
                    if reg_res.success:
                        st.session_state.authenticated_user = reg_res.user
                        st.session_state.session_token = reg_res.session_token
                        st.query_params["st"] = reg_res.session_token
                        st.session_state.messages = []
                        st.session_state.compare_skus = []
                        st.session_state.saved_products = {}
                        st.session_state.chat_session = engine.create_session()

                        # Persist initial language preference for new user
                        try:
                            auth_provider.set_user_data(reg_res.user.id, "language", lang)
                        except Exception:
                            pass

                        st.rerun()
                    else:
                        st.error(reg_res.error_message)

    st.markdown(
        f"""
        <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:1.1rem 1.25rem; margin-top:2rem; font-size:0.83rem; color:#4B5563; line-height:1.55;">
            <div style="font-weight:700; color:#111827; margin-bottom:0.4rem; font-size:0.88rem;">{t("security_card_title", lang)}</div>
            <div>{t("security_card_intro", lang)}</div>
            <ul style="margin:0.4rem 0 0 1.2rem; padding:0;">
                <li><strong>{t("security_bullet_1_title", lang)}</strong> {t("security_bullet_1_desc", lang)}</li>
                <li><strong>{t("security_bullet_2_title", lang)}</strong> {t("security_bullet_2_desc", lang)}</li>
                <li><strong>{t("security_bullet_3_title", lang)}</strong> {t("security_bullet_3_desc", lang)}</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==========================================
# MAIN INTERACTION FLOW
# ==========================================

if st.session_state.authenticated_user is None:
    render_auth_view()
else:
    # Intercept incoming voice query parameter and execute through standard search pipeline
    if "vq" in st.query_params and st.query_params["vq"]:
        vq_val = st.query_params["vq"]
        del st.query_params["vq"]
        vq_str = vq_val[0] if isinstance(vq_val, list) else str(vq_val)
        if vq_str.strip():
            handle_query_submission(vq_str.strip())
            st.rerun()

    render_top_navigation()
    lang = get_current_lang()

    # CASE 1: CONVERSATION MODE (WHEN MESSAGES EXIST)
    if st.session_state.messages:
        # Header bar with conversation controls
        c_head1, c_head2 = st.columns([4, 1])
        with c_head1:
            st.markdown(f"<div style='font-weight:700; font-size:1.25rem; color:#121316;'>{t('shopping_dialogue_header', lang)}</div>", unsafe_allow_html=True)
        with c_head2:
            if st.button(t("new_chat_button", lang), key="conv_new_chat", use_container_width=True):
                reset_active_chat()

        st.markdown("<hr style='margin:0.5rem 0 1.25rem 0; border:none; border-bottom:1px solid #E5E6E3;'>", unsafe_allow_html=True)

        # Render Dialogue History
        for turn_idx, msg in enumerate(st.session_state.messages):
            if msg["role"] == "user":
                st.markdown(
                    f"""
                    <div class="chat-turn-user">
                        <div class="chat-bubble-user">{msg["content"]}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                with st.container():
                    render_assistant_turn(msg["response"], turn_id=turn_idx)

        st.markdown("<br>", unsafe_allow_html=True)

        # Voice Input Component for Conversation Mode (Modular fallback, does not block typed input)
        render_voice_input_widget(lang=lang, widget_id="conv_followup")

        # Fixed bottom chat input for follow-ups (Submits on Enter natively)
        follow_up_query = st.chat_input(t("follow_up_input_placeholder", lang))
        if follow_up_query:
            handle_query_submission(follow_up_query)
            st.rerun()

    # CASE 2: EMPTY HOMEPAGE (CHAT-FIRST HERO)
    else:
        # Centered Minimalist Welcome Screen
        st.markdown(
            f"""
            <div class="hero-wrapper">
                <div class="brand-pill">{t("trust_badge", lang)}</div>
                <h1 class="hero-headline">{t("hero_headline", lang)}</h1>
                <p class="hero-subheadline">
                    {t("hero_subheadline", lang)}
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Browser Voice Input Control (Speak query naturally, fills input)
        render_voice_input_widget(lang=lang, widget_id="hero_search")

        # Primary Chat Input Form (Submits on Enter key & Send button without duplicate triggers)
        with st.form(key="hero_chat_form", clear_on_submit=False):
            f_col1, f_col2 = st.columns([6, 1])
            with f_col1:
                home_query = st.text_input(
                    t("hero_search_placeholder", lang),
                    placeholder=t("hero_search_placeholder", lang),
                    label_visibility="collapsed",
                    key="home_query_input",
                    value=st.session_state.get("transcribed_query", ""),
                )
            with f_col2:
                submit_btn = st.form_submit_button(t("hero_search_button", lang), type="primary", use_container_width=True)

        if submit_btn and home_query and home_query.strip():
            handle_query_submission(home_query.strip())
            st.rerun()

        # Quick Filter Pills Ribbon (Instant structured query triggers)
        st.markdown(
            """
            <div style="text-align:center; margin-top:0.65rem; margin-bottom:0.25rem;">
                <span style="font-size:0.75rem; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#737780;">Quick Filter Presets</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        pill_c1, pill_c2, pill_c3, pill_c4 = st.columns(4)
        with pill_c1:
            if st.button("💻 Under ₹40,000", key="pill_lap_budget", use_container_width=True):
                handle_query_submission("Show me laptops under ₹40,000")
                st.rerun()
        with pill_c2:
            if st.button("🎧 Noise Cancelling", key="pill_anc", use_container_width=True):
                handle_query_submission("Show me headphones with active noise cancellation")
                st.rerun()
        with pill_c3:
            if st.button("👟 Under ₹10,000", key="pill_shoe_budget", use_container_width=True):
                handle_query_submission("Show me running shoes under ₹10,000")
                st.rerun()
        with pill_c4:
            if st.button("☕ Kitchen Gear", key="pill_kitchen", use_container_width=True):
                handle_query_submission("Show me coffee appliances")
                st.rerun()

        # Example Prompt Suggestions (Neutral, helpful examples)
        st.markdown("<div style='max-width:760px; margin: 1.25rem auto 0 auto;'>", unsafe_allow_html=True)
        st.caption(t("example_queries_caption", lang))

        ep_col1, ep_col2 = st.columns(2)
        with ep_col1:
            if st.button(t("example_phone", lang), use_container_width=True, key="p_phone"):
                handle_query_submission("Find the best phone under ₹20,000")
                st.rerun()
            if st.button(t("example_programming", lang), use_container_width=True, key="p_prog"):
                handle_query_submission("Compare laptops for programming")
                st.rerun()

        with ep_col2:
            if st.button(t("example_audio", lang), use_container_width=True, key="p_audio"):
                handle_query_submission("Find wireless earbuds or headphones with good battery life")
                st.rerun()
            if st.button(t("example_shoes", lang), use_container_width=True, key="p_shoes"):
                handle_query_submission("Help me find running shoes under ₹11,000")
                st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)

        # Popular Catalogue Categories Explorer (Neutral heading, real inventory only)
        st.markdown("<br><hr style='border:none; border-bottom:1px solid #E5E7EB; margin:1.5rem 0;'>", unsafe_allow_html=True)
        st.markdown(
            f"""
            <div style="text-align:center; margin-bottom:1rem;">
                <div style="font-weight:700; color:#111827; font-size:1.05rem;">{t("cat_explorer_header", lang)}</div>
                <div style="font-size:0.82rem; color:#6B7770;">{t("cat_explorer_sub", lang)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        cat_c1, cat_c2, cat_c3, cat_c4 = st.columns(4)
        with cat_c1:
            if st.button(t("cat_laptops", lang), use_container_width=True, key="cat_laptops"):
                handle_query_submission("Show me all laptops")
                st.rerun()
        with cat_c2:
            if st.button(t("cat_audio", lang), use_container_width=True, key="cat_audio"):
                handle_query_submission("Show me audio and headphones")
                st.rerun()
        with cat_c3:
            if st.button(t("cat_footwear", lang), use_container_width=True, key="cat_footwear"):
                handle_query_submission("Show me running shoes and footwear")
                st.rerun()
        with cat_c4:
            if st.button(t("cat_kitchen", lang), use_container_width=True, key="cat_kitchen"):
                handle_query_submission("Show me kitchen coffee appliances")
                st.rerun()
