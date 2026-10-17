"""
VitalForge R3 — Chat-First AI Shopping Assistant.
The Conversational Shopping Assistant That Doesn't Lie.
Production-grade, evidence-grounded conversational commerce interface.
"""

from __future__ import annotations
import json
import streamlit as st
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
    page_title="VitalForge R3 — AI Shopping Assistant",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Styling: Minimalist, Trustworthy, Warm Palette
DESIGN_SYSTEM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

html, body, [data-testid="stAppViewContainer"] {
    background-color: #FAF9F6 !important;
    color: #111827 !important;
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
}

/* Constrain main conversation area to a comfortable editorial reading width */
.main .block-container {
    max-width: 860px !important;
    padding-top: 1.5rem !important;
    padding-bottom: 5rem !important;
}

[data-testid="stHeader"] {
    background-color: rgba(250, 249, 246, 0.96) !important;
    backdrop-filter: blur(8px);
}

/* Sidebar Styling */
[data-testid="stSidebar"] {
    background-color: #F4F1EA !important;
    border-right: 1px solid #E5E0D5 !important;
}

/* Centered Homepage Hero */
.hero-wrapper {
    text-align: center;
    padding: 3.5rem 1rem 1.5rem 1rem;
    max-width: 680px;
    margin: 0 auto;
}

.brand-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #166534;
    background: #DCFCE7;
    padding: 0.25rem 0.75rem;
    border-radius: 9999px;
    border: 1px solid #BBF7D0;
    margin-bottom: 1.25rem;
}

.hero-headline {
    font-size: 2.35rem;
    font-weight: 700;
    line-height: 1.2;
    color: #0F172A;
    margin-bottom: 0.75rem;
    letter-spacing: -0.025em;
}

.hero-subheadline {
    font-size: 1.05rem;
    color: #4B5563;
    line-height: 1.5;
    margin-bottom: 1.75rem;
}

/* Chat Input Bar Styling */
.stTextInput > div > div > input {
    border-radius: 14px !important;
    border: 1.5px solid #D1D5DB !important;
    padding: 0.75rem 1rem !important;
    font-size: 1rem !important;
    background-color: #FFFFFF !important;
    box-shadow: 0 2px 6px rgba(0,0,0,0.03) !important;
    transition: all 0.2s ease !important;
}

.stTextInput > div > div > input:focus {
    border-color: #166534 !important;
    box-shadow: 0 0 0 3px rgba(22, 101, 52, 0.12) !important;
}

/* Conversation Turn Elements */
.chat-turn-user {
    display: flex;
    justify-content: flex-end;
    margin-bottom: 1.25rem;
}

.chat-bubble-user {
    background-color: #14532D;
    color: #FFFFFF;
    padding: 0.85rem 1.25rem;
    border-radius: 16px 16px 4px 16px;
    max-width: 82%;
    font-size: 0.98rem;
    line-height: 1.45;
    box-shadow: 0 2px 8px rgba(20, 83, 45, 0.15);
}

.chat-turn-assistant {
    margin-bottom: 1.75rem;
}

.assistant-card {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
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
    color: #166534;
    background: #F0FDF4;
    border: 1px solid #BBF7D0;
    padding: 0.2rem 0.6rem;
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
    padding: 0.2rem 0.6rem;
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
    padding: 0.2rem 0.6rem;
    border-radius: 9999px;
    margin-bottom: 0.6rem;
}

/* Product Recommendation Card */
.prod-card {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 14px;
    padding: 1.15rem;
    margin-top: 0.75rem;
    margin-bottom: 0.75rem;
    transition: all 0.15s ease-in-out;
}

.prod-card:hover {
    border-color: #86EFAC;
    box-shadow: 0 4px 16px rgba(0,0,0,0.06);
}

.prod-brand-cat {
    font-size: 0.72rem;
    text-transform: uppercase;
    font-weight: 700;
    letter-spacing: 0.05em;
    color: #166534;
    margin-bottom: 0.25rem;
}

.prod-title {
    font-size: 1.15rem;
    font-weight: 700;
    color: #111827;
    margin-bottom: 0.35rem;
}

.prod-price {
    font-size: 1.35rem;
    font-weight: 700;
    color: #14532D;
    margin-bottom: 0.45rem;
}

.prod-spec-pill {
    display: inline-block;
    background: #F3F4F6;
    color: #374151;
    font-size: 0.74rem;
    font-weight: 500;
    padding: 0.2rem 0.5rem;
    border-radius: 6px;
    margin: 0.15rem 0.25rem 0.15rem 0;
    border: 1px solid #E5E7EB;
}

.stock-tag-in {
    font-size: 0.75rem;
    font-weight: 600;
    color: #166534;
    background: #DCFCE7;
    padding: 0.2rem 0.5rem;
    border-radius: 9999px;
}

.stock-tag-out {
    font-size: 0.75rem;
    font-weight: 600;
    color: #991B1B;
    background: #FEE2E2;
    padding: 0.2rem 0.5rem;
    border-radius: 9999px;
}

.match-reason {
    font-size: 0.82rem;
    color: #4B5563;
    background: #F9FAFB;
    padding: 0.45rem 0.75rem;
    border-radius: 8px;
    border-left: 3px solid #166534;
    margin: 0.6rem 0;
}

.citation-text {
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 0.72rem;
    color: #4B5563;
    background: #F3F4F6;
    padding: 0.15rem 0.4rem;
    border-radius: 4px;
}

/* Example Prompts */
.prompt-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 0.75rem;
    margin: 1.5rem 0;
}

/* Buttons */
div.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    font-size: 0.88rem;
    transition: all 0.15s ease;
}

div.stButton > button:hover {
    border-color: #14532D;
    color: #14532D;
}

div.stButton > button[kind="primary"] {
    background-color: #14532D !important;
    border-color: #14532D !important;
    color: #FFFFFF !important;
}

div.stButton > button[kind="primary"]:hover {
    background-color: #166534 !important;
    border-color: #166534 !important;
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


def get_current_lang() -> str:
    """Retrieve the currently active language code."""
    return st.session_state.get("selected_language", DEFAULT_LANGUAGE)


def handle_query_submission(query_text: str):
    """Processes query cleanly, preventing duplicate submissions or empty queries."""
    clean_text = query_text.strip() if query_text else ""
    if not clean_text:
        return
    st.session_state.messages.append({"role": "user", "content": clean_text})
    response = engine.process_query(st.session_state.chat_session, clean_text)
    st.session_state.messages.append({"role": "assistant", "response": response})


def reset_active_chat():
    """Starts a new chat session while keeping saved products intact."""
    st.session_state.chat_session = engine.create_session()
    st.session_state.messages = []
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
    st.session_state.authenticated_user = None
    st.session_state.session_token = None
    st.session_state.messages = []
    st.session_state.saved_products = {}
    st.session_state.compare_skus = []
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
            <span style="font-size:1.5rem;">🛒</span>
            <div>
                <div style="font-weight:700; font-size:1.15rem; color:#0F172A; line-height:1.2;">{t("app_title", lang)}</div>
                <div style="font-size:0.75rem; color:#4B5563; font-weight:500;">{t("tagline", lang)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 1. Clear Language Selector (English, हिन्दी, తెలుగు)
    lang_labels = ["English", "हिन्दी (Hindi)", "తెలుగు (Telugu)"]
    current_label = get_language_display_name(lang)
    lang_idx = lang_labels.index(current_label) if current_label in lang_labels else 0

    selected_display = st.selectbox(
        t("language_selector_label", lang),
        options=lang_labels,
        index=lang_idx,
        key="ui_language_select_box",
    )
    new_lang_code = get_language_code(selected_display)
    if new_lang_code != lang:
        st.session_state.selected_language = new_lang_code
        # Save preference in authenticated user's profile if logged in
        user_obj = st.session_state.get("authenticated_user")
        if user_obj and hasattr(user_obj, "id"):
            try:
                auth_provider.set_user_data(user_obj.id, "language", new_lang_code)
            except Exception:
                pass
        st.rerun()

    st.markdown("<hr style='margin:0.75rem 0 1rem 0; border:none; border-bottom:1px solid #E5E0D5;'>", unsafe_allow_html=True)

    user = st.session_state.get("authenticated_user")
    if user:
        # Authenticated Customer Badge
        st.markdown(
            f"""
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:0.75rem 1rem; margin-bottom:1rem; box-shadow:0 1px 4px rgba(0,0,0,0.02);">
                <div style="font-size:0.7rem; text-transform:uppercase; font-weight:700; color:#166534; letter-spacing:0.06em;">{t("auth_customer_badge", lang)}</div>
                <div style="font-weight:700; color:#0F172A; font-size:0.95rem; margin-top:0.15rem;">👤 {user.name}</div>
                <div style="font-size:0.75rem; color:#6B7280; word-break:break-all;">{user.email}</div>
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

        st.markdown("<hr style='margin:1rem 0; border:none; border-bottom:1px solid #E5E0D5;'>", unsafe_allow_html=True)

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
    """Render assistant turn separating verified matches, refusals, clarifications, and citations."""
    lang = get_current_lang()
    if resp.is_refusal:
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
            <div class="assistant-card" style="border-left: 4px solid #166534;">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <div class="assistant-badge-verified">{t("badge_verified_match", lang)}</div>
                    <span style="font-size:0.75rem; color:#6B7770;">{t("zero_hallucinations", lang)}</span>
                </div>
                <div style="font-size: 0.98rem; color: #1F2937; line-height: 1.55; margin-top:0.35rem; margin-bottom: 0.5rem;">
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


# ==========================================
# AUTHENTICATION VIEW
# ==========================================
def render_auth_view():
    """Renders the secure customer login and registration screen."""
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
        st.markdown(
            f"""
            <div style="background:#F0FDF4; border:1px solid #BBF7D0; border-radius:10px; padding:0.75rem 1rem; margin-bottom:1.25rem; font-size:0.86rem; color:#166534;">
                {t("demo_account_hint", lang)}
            </div>
            """,
            unsafe_allow_html=True,
        )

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
    lang = get_current_lang()

    # CASE 1: CONVERSATION MODE (WHEN MESSAGES EXIST)
    if st.session_state.messages:
        # Header bar with conversation controls
        c_head1, c_head2 = st.columns([4, 1])
        with c_head1:
            st.markdown(f"<div style='font-weight:700; font-size:1.25rem; color:#0F172A;'>{t('shopping_dialogue_header', lang)}</div>", unsafe_allow_html=True)
        with c_head2:
            if st.button(t("new_chat_button", lang), use_container_width=True):
                reset_active_chat()

        st.markdown("<hr style='margin:0.5rem 0 1.5rem 0; border:none; border-bottom:1px solid #E5E7EB;'>", unsafe_allow_html=True)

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

        st.markdown("<br><br>", unsafe_allow_html=True)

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

        # Primary Chat Input Form (Submits on Enter key & Send button without duplicate triggers)
        with st.form(key="hero_chat_form", clear_on_submit=True):
            f_col1, f_col2 = st.columns([6, 1])
            with f_col1:
                home_query = st.text_input(
                    t("hero_search_placeholder", lang),
                    placeholder=t("hero_search_placeholder", lang),
                    label_visibility="collapsed",
                    key="home_query_input",
                )
            with f_col2:
                submit_btn = st.form_submit_button(t("hero_search_button", lang), type="primary", use_container_width=True)

        if submit_btn and home_query and home_query.strip():
            handle_query_submission(home_query.strip())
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
