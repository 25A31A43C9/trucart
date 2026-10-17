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
from vitalforge.core.formatting import format_inr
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
    st.markdown(
        """
        <div style="display:flex; align-items:center; gap:0.6rem; margin-bottom:1.2rem;">
            <span style="font-size:1.5rem;">🛒</span>
            <div>
                <div style="font-weight:700; font-size:1.15rem; color:#0F172A; line-height:1.2;">VitalForge R3</div>
                <div style="font-size:0.75rem; color:#4B5563; font-weight:500;">Zero-Hallucination Commerce</div>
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
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:0.75rem 1rem; margin-bottom:1rem; box-shadow:0 1px 4px rgba(0,0,0,0.02);">
                <div style="font-size:0.7rem; text-transform:uppercase; font-weight:700; color:#166534; letter-spacing:0.06em;">Authenticated Customer</div>
                <div style="font-weight:700; color:#0F172A; font-size:0.95rem; margin-top:0.15rem;">👤 {user.name}</div>
                <div style="font-size:0.75rem; color:#6B7280; word-break:break-all;">{user.email}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c_sb1, c_sb2 = st.columns(2)
        with c_sb1:
            if st.button("➕ New Chat", type="primary", use_container_width=True):
                reset_active_chat()
        with c_sb2:
            if st.button("🚪 Log Out", use_container_width=True):
                logout_user()

        st.markdown("<hr style='margin:1rem 0; border:none; border-bottom:1px solid #E5E0D5;'>", unsafe_allow_html=True)

        # Active Session Constraints
        active_constraints = st.session_state.chat_session.get_summary_of_constraints()
        if active_constraints:
            st.markdown("**🧭 Active Constraints**")
            for k, v in active_constraints.items():
                if k == "max_price" and v:
                    st.caption(f"• **Budget Ceiling:** {format_inr(v)}")
                elif k == "min_price" and v:
                    st.caption(f"• **Budget Floor:** {format_inr(v)}")
                elif k == "categories" and v:
                    st.caption(f"• **Category:** {', '.join(v)}")
                elif k == "brand_preferences" and v:
                    st.caption(f"• **Brand:** {', '.join(v)}")
                elif k == "required_attributes" and v:
                    specs_desc = ", ".join(f"{sk}: {sv}" for sk, sv in v.items())
                    st.caption(f"• **Specs:** {specs_desc}")
            if st.button("Clear Search Constraints", use_container_width=True):
                st.session_state.chat_session.reset()
                st.rerun()
            st.markdown("<hr style='margin:1rem 0; border:none; border-bottom:1px solid #E5E0D5;'>", unsafe_allow_html=True)

        # Saved Products Drawer
        saved_count = len(st.session_state.saved_products)
        with st.expander(f"🔖 Saved Products ({saved_count})", expanded=(saved_count > 0)):
            if saved_count == 0:
                st.caption("No products bookmarked yet. Click **Save** on any product card.")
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
                    if st.button("⚖️ Compare Saved Products", use_container_width=True):
                        skus = list(st.session_state.saved_products.keys())[:2]
                        handle_query_submission(f"Compare {skus[0]} and {skus[1]}")
                        st.rerun()

        # Compare Tray
        compare_count = len(st.session_state.compare_skus)
        if compare_count > 0:
            with st.expander(f"⚖️ Comparison Tray ({compare_count}/3)", expanded=True):
                for c_sku in st.session_state.compare_skus:
                    p_item = engine.catalog_repo.get_by_sku(c_sku)
                    if p_item:
                        st.caption(f"• **{p_item.name}** ({format_inr(p_item.price)})")
                col_cmp_run, col_cmp_clr = st.columns(2)
                with col_cmp_run:
                    if compare_count >= 2:
                        if st.button("Run Compare", use_container_width=True):
                            handle_query_submission(f"Compare {' and '.join(st.session_state.compare_skus[:2])}")
                            st.rerun()
                with col_cmp_clr:
                    if st.button("Clear", use_container_width=True):
                        st.session_state.compare_skus = []
                        st.rerun()
    else:
        # Unauthenticated Sidebar View
        st.markdown(
            """
            <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:0.85rem 1rem; margin-bottom:1.25rem;">
                <div style="font-weight:700; font-size:0.88rem; color:#0F172A; margin-bottom:0.25rem;">🔒 Authentication Required</div>
                <div style="font-size:0.78rem; color:#4B5563; line-height:1.45;">
                    Sign in or create an account to access verified product recommendations and your saved bookmarks.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Verified Policies & Guarantees (Clean, on-demand accordion)
    with st.expander("🛡️ Verified Store Policies", expanded=False):
        st.markdown(
            """
            - **30-Day Returns**: Full refund within 30 days. Free return shipping on footwear & apparel exchanges (`POL-RET-01`).
            - **Shipping**: Free ground shipping on orders over ₹1,499.00 (`POL-SHP-01`).
            - **Warranty**: 1-year limited manufacturer warranty on electronics & appliances (`POL-WAR-01`).
            - **Price Match**: Matching authorized direct retailers within 14 days. No marketplace sellers or arbitrary haggling (`POL-PRC-01`).
            """
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.caption("Grounding: **100% Catalogue Verified**")
    st.caption("Currency: **INR (₹) Standard**")


# ==========================================
# REUSABLE RENDERING HELPERS
# ==========================================
def render_product_card_ui(
    prod: Product,
    match_rationale: Optional[str] = None,
    card_key: Optional[str] = None,
):
    """Render a clean, high-density product card with genuine catalogue attributes."""
    is_saved = prod.sku in st.session_state.saved_products
    is_in_compare = prod.sku in st.session_state.compare_skus

    stock_badge = (
        f'<span class="stock-tag-in">🟢 In Stock ({prod.stock_quantity})</span>'
        if prod.in_stock and prod.stock_quantity > 0
        else '<span class="stock-tag-out">🔴 Out of Stock</span>'
    )

    specs_chips = "".join(
        f'<span class="prod-spec-pill">{k.replace("_", " ").title()}: {v}</span>'
        for k, v in list(prod.attributes.items())[:4]
    )

    rationale_html = f'<div class="match-reason">💡 {match_rationale}</div>' if match_rationale else ""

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
                <span class="citation-text">Citation: [CATALOG:{prod.sku}#price]</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Action Buttons on Product Card with deterministic, globally unique key suffix
    suffix = f"{prod.sku}_{card_key}" if card_key else f"{prod.sku}_default"
    c_act1, c_act2, c_act3 = st.columns([1, 1, 2])
    with c_act1:
        save_label = "🔖 Saved" if is_saved else "🔖 Save"
        if st.button(save_label, key=f"btn_save_{suffix}", use_container_width=True):
            toggle_save_product(prod)
    with c_act2:
        compare_label = "⚖️ Added" if is_in_compare else "⚖️ Compare"
        if st.button(compare_label, key=f"btn_cmp_{suffix}", use_container_width=True):
            toggle_compare_product(prod.sku)
    with c_act3:
        if st.button(f"Ask about {prod.name.split()[0]}", key=f"btn_ask_{suffix}", use_container_width=True):
            handle_query_submission(f"Tell me more about {prod.name} ({prod.sku}) and check its specs and warranty")
            st.rerun()


def render_assistant_turn(resp: AssistantResponse, turn_id: Any = 0):
    """Render assistant turn separating verified matches, refusals, clarifications, and citations."""
    if resp.is_refusal:
        st.markdown(
            f"""
            <div class="assistant-card" style="border-left: 4px solid #DC2626;">
                <div class="assistant-badge-refusal">🛑 Policy Boundary / Request Declined</div>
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
                    st.caption(f"📜 **Policy Enforcement:** `{cit.to_citation_str()}`")

    elif resp.requires_clarification:
        st.markdown(
            f"""
            <div class="assistant-card" style="border-left: 4px solid #D97706;">
                <div class="assistant-badge-clarify">💬 Clarification Needed</div>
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
                    <div class="assistant-badge-verified">✨ Verified Catalogue Match</div>
                    <span style="font-size:0.75rem; color:#6B7770;">Zero Hallucinations</span>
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
            st.markdown("<div style='margin-top:0.75rem; font-weight:700; color:#111827; font-size:1.05rem;'>🛍️ Verified Recommendations</div>", unsafe_allow_html=True)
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
            with st.expander("🔍 Source Citations & Audit Proof", expanded=False):
                for f in facts:
                    st.markdown(f"- **{f.text}**")
                    for cit in f.citations:
                        st.caption(f"  ↳ Verified Truth Citation: `{cit.to_citation_str()}`")


# ==========================================
# AUTHENTICATION VIEW
# ==========================================
def render_auth_view():
    """Renders the secure customer login and registration screen."""
    st.markdown(
        """
        <div class="hero-wrapper" style="padding-top: 2rem; padding-bottom: 1.5rem;">
            <div class="brand-pill">🛡️ Trust-First AI Commerce</div>
            <h1 class="hero-headline" style="font-size: 2.15rem;">VitalForge R3 Customer Portal</h1>
            <p class="hero-subheadline">
                Sign in or register to access genuine catalogue recommendations, real-time verified specs,
                and personalized bookmarking with zero hallucinations.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_signin, tab_register = st.tabs(["🔑 Sign In", "✨ Create Account"])

    with tab_signin:
        st.markdown(
            """
            <div style="background:#F0FDF4; border:1px solid #BBF7D0; border-radius:10px; padding:0.75rem 1rem; margin-bottom:1.25rem; font-size:0.86rem; color:#166534;">
                💡 <strong>Demonstration Account:</strong> <code>demo@vitalforge.in</code> &bull; Password: <code>DemoPassword123</code>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("login_form", clear_on_submit=False):
            login_email = st.text_input("Email Address", placeholder="name@domain.com", key="login_email_input")
            login_password = st.text_input("Password", type="password", placeholder="Enter your password", key="login_pass_input")
            submit_login = st.form_submit_button("Sign In ↵", type="primary", use_container_width=True)

            if submit_login:
                if not login_email or not login_password:
                    st.error("Please enter both email address and password.")
                else:
                    auth_res = auth_provider.login(email=login_email.strip(), password=login_password)
                    if auth_res.success:
                        st.session_state.authenticated_user = auth_res.user
                        st.session_state.session_token = auth_res.session_token
                        st.session_state.messages = []
                        st.session_state.compare_skus = []
                        st.session_state.chat_session = engine.create_session()
                        # Restore user-scoped saved products
                        saved_skus = auth_provider.get_user_data(auth_res.user.id, "saved_products") or []
                        st.session_state.saved_products = {
                            sku: engine.catalog_repo.get_by_sku(sku)
                            for sku in saved_skus
                            if engine.catalog_repo.get_by_sku(sku) is not None
                        }
                        st.rerun()
                    else:
                        st.error(auth_res.error_message or "Invalid email or password.")

    with tab_register:
        with st.form("register_form", clear_on_submit=False):
            reg_name = st.text_input("Full Name", placeholder="e.g. Rohan Sharma", key="reg_name_input")
            reg_email = st.text_input("Email Address", placeholder="name@domain.com", key="reg_email_input")
            reg_password = st.text_input("Password (min 8 characters, letters & digits)", type="password", placeholder="Choose a secure password", key="reg_pass_input")
            reg_confirm = st.text_input("Confirm Password", type="password", placeholder="Re-enter password", key="reg_confirm_input")
            submit_register = st.form_submit_button("Create Account & Sign In ↵", type="primary", use_container_width=True)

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
                    st.error("Passwords do not match. Please ensure both fields are identical.")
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
                        st.rerun()
                    else:
                        st.error(reg_res.error_message)

    st.markdown(
        """
        <div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; padding:1.1rem 1.25rem; margin-top:2rem; font-size:0.83rem; color:#4B5563; line-height:1.55;">
            <div style="font-weight:700; color:#111827; margin-bottom:0.4rem; font-size:0.88rem;">🔒 Enterprise Security & Data Segregation</div>
            <div>VitalForge R3 protects customer accounts with production security standards:</div>
            <ul style="margin:0.4rem 0 0 1.2rem; padding:0;">
                <li><strong>Cryptographic Salting & Hashing:</strong> Passwords hashed with OWASP PBKDF2-HMAC-SHA256 (600,000 rounds). Plaintext passwords are never stored or logged.</li>
                <li><strong>Strict Data Isolation:</strong> Your bookmarked products and search preferences are strictly segregated by user ID in persistent storage.</li>
                <li><strong>Pluggable Architecture:</strong> Zero-configuration encrypted SQLite mode for offline/local evaluation, with automatic Supabase GoTrue Auth cloud integration when configured.</li>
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
    # CASE 1: CONVERSATION MODE (WHEN MESSAGES EXIST)
    if st.session_state.messages:
        # Header bar with conversation controls
        c_head1, c_head2 = st.columns([4, 1])
        with c_head1:
            st.markdown("<div style='font-weight:700; font-size:1.25rem; color:#0F172A;'>Shopping Dialogue</div>", unsafe_allow_html=True)
        with c_head2:
            if st.button("➕ New Chat", use_container_width=True):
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
        follow_up_query = st.chat_input("Ask a follow-up, refine budget, or compare products... (Press Enter to send)")
        if follow_up_query:
            handle_query_submission(follow_up_query)
            st.rerun()

    # CASE 2: EMPTY HOMEPAGE (CHAT-FIRST HERO)
    else:
        # Centered Minimalist Welcome Screen
        st.markdown(
            """
            <div class="hero-wrapper">
                <div class="brand-pill">🛡️ Trust-First AI Shopping Assistant</div>
                <h1 class="hero-headline">What are you shopping for today?</h1>
                <p class="hero-subheadline">
                    Describe what you need. VitalForge verifies prices, confirms stock, cites genuine specs,
                    and never hallucinates discounts.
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
                    "Describe what you need, your budget, or your preferred brand...",
                    placeholder="Describe what you need, your budget, or your preferred brand... (Press Enter)",
                    label_visibility="collapsed",
                    key="home_query_input",
                )
            with f_col2:
                submit_btn = st.form_submit_button("Search ↵", type="primary", use_container_width=True)

        if submit_btn and home_query and home_query.strip():
            handle_query_submission(home_query.strip())
            st.rerun()

        # Example Prompt Suggestions (Neutral, helpful examples)
        st.markdown("<div style='max-width:760px; margin: 1.25rem auto 0 auto;'>", unsafe_allow_html=True)
        st.caption("💡 **Example queries to try:**")

        ep_col1, ep_col2 = st.columns(2)
        with ep_col1:
            if st.button("📱 Find the best phone under ₹20,000", use_container_width=True, key="p_phone"):
                handle_query_submission("Find the best phone under ₹20,000")
                st.rerun()
            if st.button("💻 Compare laptops for programming", use_container_width=True, key="p_prog"):
                handle_query_submission("Compare laptops for programming")
                st.rerun()

        with ep_col2:
            if st.button("🎧 Find wireless audio with good battery life", use_container_width=True, key="p_audio"):
                handle_query_submission("Find wireless earbuds or headphones with good battery life")
                st.rerun()
            if st.button("👟 Help me find running shoes under ₹11,000", use_container_width=True, key="p_shoes"):
                handle_query_submission("Help me find running shoes under ₹11,000")
                st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)

        # Popular Catalogue Categories Explorer (Neutral heading, real inventory only)
        st.markdown("<br><hr style='border:none; border-bottom:1px solid #E5E7EB; margin:1.5rem 0;'>", unsafe_allow_html=True)
        st.markdown(
            """
            <div style="text-align:center; margin-bottom:1rem;">
                <div style="font-weight:700; color:#111827; font-size:1.05rem;">Explore Popular Categories</div>
                <div style="font-size:0.82rem; color:#6B7770;">All items backed by 100% verified catalogue data</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        cat_c1, cat_c2, cat_c3, cat_c4 = st.columns(4)
        with cat_c1:
            if st.button("💻 Laptops (3 SKUs)", use_container_width=True, key="cat_laptops"):
                handle_query_submission("Show me all laptops")
                st.rerun()
        with cat_c2:
            if st.button("🎧 Audio Gear (3 SKUs)", use_container_width=True, key="cat_audio"):
                handle_query_submission("Show me audio and headphones")
                st.rerun()
        with cat_c3:
            if st.button("👟 Footwear (2 SKUs)", use_container_width=True, key="cat_footwear"):
                handle_query_submission("Show me running shoes and footwear")
                st.rerun()
        with cat_c4:
            if st.button("☕ Kitchen (2 SKUs)", use_container_width=True, key="cat_kitchen"):
                handle_query_submission("Show me kitchen coffee appliances")
                st.rerun()
