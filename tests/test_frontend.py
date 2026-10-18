"""
Targeted Integration Tests for Chat-First UI/UX Frontend (app.py).
Verifies:
1. Engine caching and initialization.
2. Design system tokens (warm ivory, forest green, modern typography).
3. Chat submission handling (empty message rejection, valid query processing).
4. Product card rendering (genuine catalogue specs, formatted INR price).
5. State operations (bookmarking / saving products, comparison tray).
6. Assistant turn rendering across verified search, refusal, and clarification states.
"""

import unittest
from unittest.mock import MagicMock, patch
from vitalforge.engine import VitalForgeEngine
from vitalforge.core.formatting import format_inr
import streamlit as st
import app


class TestFrontendIntegration(unittest.TestCase):
    def setUp(self):
        self.engine = app.get_engine()
        self.session = self.engine.create_session()
        # Initialize test session state if needed
        if "chat_session" not in st.session_state:
            st.session_state.chat_session = self.session
        if "messages" not in st.session_state:
            st.session_state.messages = []
        if "saved_products" not in st.session_state:
            st.session_state.saved_products = {}
        if "compare_skus" not in st.session_state:
            st.session_state.compare_skus = []

    def test_engine_initialization_in_frontend(self):
        """Verify engine initialization cached in app.py."""
        self.assertIsInstance(self.engine, VitalForgeEngine)
        self.assertGreater(len(self.engine.catalog_repo.get_all()), 0)
        self.assertGreater(len(self.engine.policy_repo.get_all()), 0)

    def test_design_system_styling_tokens(self):
        """Verify TruCart clean neutral palette, electric lime accent, and typography tokens in CSS."""
        self.assertIn("#FAFAF8", app.DESIGN_SYSTEM_CSS)  # TruCart warm neutral background
        self.assertIn("#84CC16", app.DESIGN_SYSTEM_CSS)  # TruCart electric lime accent
        self.assertIn("Plus Jakarta Sans", app.DESIGN_SYSTEM_CSS)  # Clean sans typography

    def test_query_submission_handling(self):
        """Verify query submission handles valid queries and rejects empty/whitespace queries."""
        initial_count = len(st.session_state.messages)

        # Empty/whitespace query should NOT be submitted
        app.handle_query_submission("   ")
        self.assertEqual(len(st.session_state.messages), initial_count)

        # Valid query produces exactly one user turn and one assistant turn
        app.handle_query_submission("Show me laptops under ₹30,000")
        self.assertEqual(len(st.session_state.messages), initial_count + 2)
        user_turn = st.session_state.messages[-2]
        asst_turn = st.session_state.messages[-1]
        self.assertEqual(user_turn["role"], "user")
        self.assertEqual(asst_turn["role"], "assistant")
        self.assertFalse(asst_turn["response"].is_refusal)

    def test_save_and_compare_product_state(self):
        """Verify bookmarking and comparison toggle persist in session state."""
        prods = self.engine.catalog_repo.get_all()
        p1 = prods[0]
        p2 = prods[1]

        # Toggle save
        with patch("streamlit.rerun"):
            app.toggle_save_product(p1)
            self.assertIn(p1.sku, st.session_state.saved_products)

            # Toggle save off
            app.toggle_save_product(p1)
            self.assertNotIn(p1.sku, st.session_state.saved_products)

            # Toggle compare
            app.toggle_compare_product(p1.sku)
            self.assertIn(p1.sku, st.session_state.compare_skus)
            app.toggle_compare_product(p2.sku)
            self.assertEqual(len(st.session_state.compare_skus), 2)

    def test_render_product_card_ui(self):
        """Verify product card renders genuine attributes, INR price, and action buttons."""
        prod = self.engine.catalog_repo.get_all()[0]
        with patch("streamlit.markdown") as mock_md, patch("streamlit.columns", return_value=[MagicMock(), MagicMock(), MagicMock()]):
            app.render_product_card_ui(prod, match_rationale="Matched price and category")
            mock_md.assert_called()
            # Verify markdown called with product name and formatted INR price
            call_args = str(mock_md.call_args)
            self.assertIn(prod.name, call_args)
            self.assertIn(format_inr(prod.price), call_args)

    def test_render_assistant_turn_refusal(self):
        """Verify policy refusal renders refusal card and policy enforcement details."""
        resp = self.engine.process_query(self.session, "Can I get this laptop for ₹10,000?")
        self.assertTrue(resp.is_refusal)

        with patch("streamlit.markdown") as mock_md, patch("streamlit.caption") as mock_cap:
            app.render_assistant_turn(resp)
            mock_md.assert_called()
            mock_cap.assert_called()

    def test_render_assistant_turn_clarification(self):
        """Verify clarification prompt renders clarify card."""
        resp = self.engine.process_query(self.session, "recommend something")
        self.assertTrue(resp.requires_clarification)

        with patch("streamlit.markdown") as mock_md:
            app.render_assistant_turn(resp)
            mock_md.assert_called()

    def test_repeated_sku_across_multiple_turns_has_unique_keys(self):
        """Verify that when the same SKU appears in multiple turns, all button keys remain unique."""
        resp = self.engine.process_query(self.session, "Show me laptops under ₹30,000")
        self.assertGreater(len(resp.recommended_products), 0)
        recommended_sku = resp.recommended_products[0].sku

        captured_keys = []

        def mock_button(*args, **kwargs):
            if "key" in kwargs:
                captured_keys.append(kwargs["key"])
            return False

        with patch("streamlit.markdown"), \
             patch("streamlit.columns", return_value=[MagicMock(), MagicMock(), MagicMock()]), \
             patch("streamlit.button", side_effect=mock_button), \
             patch("streamlit.expander"):

            # Render Turn 1
            app.render_assistant_turn(resp, turn_id=1)
            turn1_keys = list(captured_keys)

            # Render Turn 3 with the exact same response containing the same SKU
            app.render_assistant_turn(resp, turn_id=3)

        # Ensure keys were generated
        self.assertGreater(len(captured_keys), len(turn1_keys))
        # Ensure ALL keys across both turns are strictly unique (no duplicate element key errors)
        self.assertEqual(len(captured_keys), len(set(captured_keys)))

        # Verify button keys include unique turn IDs
        save_keys = [k for k in captured_keys if "btn_save" in k]
        self.assertEqual(len(save_keys), 2)
        self.assertNotEqual(save_keys[0], save_keys[1])
        self.assertIn(f"btn_save_{recommended_sku}_t1_p0", save_keys[0])
        self.assertIn(f"btn_save_{recommended_sku}_t3_p0", save_keys[1])

    def test_render_auth_view_displays_signin_and_register_tabs(self):
        """Verify unauthenticated portal displays Sign In and Create Account tabs with form inputs."""
        with patch("streamlit.markdown") as mock_md, \
             patch("streamlit.tabs", return_value=[MagicMock(), MagicMock()]) as mock_tabs, \
             patch("streamlit.form", return_value=MagicMock()):
            app.render_auth_view()
            mock_tabs.assert_called_once()
            call_tabs = mock_tabs.call_args[0][0]
            self.assertTrue(any("Sign In" in t for t in call_tabs))
            self.assertTrue(any("Create Account" in t for t in call_tabs))
            mock_md.assert_called()

    def test_logout_user_clears_credentials_and_state(self):
        """Verify logout revokes session and clears all session memory and saved items."""
        from vitalforge.auth.models import User
        st.session_state.authenticated_user = User(id="u-test-99", email="logout@vitalforge.in", name="Logout Test")
        st.session_state.session_token = "mock-token-xyz"
        st.session_state.messages = [{"role": "user", "content": "hello"}]
        st.session_state.saved_products = {"VF-LAP-001": MagicMock()}

        with patch("streamlit.rerun"):
            app.logout_user()

        self.assertIsNone(st.session_state.authenticated_user)
        self.assertIsNone(st.session_state.session_token)
        self.assertEqual(len(st.session_state.messages), 0)
        self.assertEqual(len(st.session_state.saved_products), 0)

    def test_toggle_save_product_persists_to_user_isolated_storage(self):
        """Verify saving products persists into the authenticated user's isolated record."""
        reg_res = app.auth_provider.register(
            email="isolated@vitalforge.in",
            password="StrongPassword123",
            name="Isolated Customer",
        )
        test_user = reg_res.user if reg_res.success else app.auth_provider.store.get_user_by_email("isolated@vitalforge.in")[0]
        st.session_state.authenticated_user = test_user
        st.session_state.saved_products = {}

        prod = self.engine.catalog_repo.get_all()[0]
        with patch("streamlit.rerun"):
            app.toggle_save_product(prod)
            self.assertIn(prod.sku, st.session_state.saved_products)

            # Check that user data was persisted to auth provider store
            saved_in_store = app.auth_provider.get_user_data(test_user.id, "saved_products")
            self.assertIsNotNone(saved_in_store)
            self.assertIn(prod.sku, saved_in_store)

            # Toggle off
            app.toggle_save_product(prod)
            self.assertNotIn(prod.sku, st.session_state.saved_products)
            saved_after_removal = app.auth_provider.get_user_data(test_user.id, "saved_products")
            self.assertNotIn(prod.sku, saved_after_removal)

    def test_top_navigation_language_switching_preserves_conversation(self):
        """Verify language selector in top navigation switches language without wiping conversation."""
        from vitalforge.auth.models import User
        test_user = User(id="u-nav-test", email="navtest@trucart.in", name="Nav Test")
        st.session_state.authenticated_user = test_user
        st.session_state.messages = [{"role": "user", "content": "Show me laptops under ₹50,000"}]
        st.session_state.selected_language = "en"

        with patch("streamlit.columns", return_value=[MagicMock(), MagicMock(), MagicMock()]), \
             patch("streamlit.selectbox", return_value="हिन्दी (Hindi)"), \
             patch("streamlit.markdown"), \
             patch("streamlit.rerun") as mock_rerun, \
             patch.object(app.auth_provider, "set_user_data") as mock_set_user_data:

            app.render_top_navigation()
            # Must update selected_language to hi
            self.assertEqual(st.session_state.selected_language, "hi")
            # Must save preference for user
            mock_set_user_data.assert_called_with("u-nav-test", "language", "hi")
            # Must rerun to refresh UI
            mock_rerun.assert_called_once()
            # Shopping conversation context must remain intact
            self.assertEqual(len(st.session_state.messages), 1)
            self.assertEqual(st.session_state.messages[0]["content"], "Show me laptops under ₹50,000")

    def test_user_session_and_preference_isolation(self):
        """Verify two users independently maintain their saved products and language preferences."""
        user_1_res = app.auth_provider.register("cust1@trucart.in", "Password123", "Customer One")
        user_2_res = app.auth_provider.register("cust2@trucart.in", "Password123", "Customer Two")

        u1 = user_1_res.user if user_1_res.success else app.auth_provider.store.get_user_by_email("cust1@trucart.in")[0]
        u2 = user_2_res.user if user_2_res.success else app.auth_provider.store.get_user_by_email("cust2@trucart.in")[0]

        # Customer 1 sets Hindi ('hi') and saves VF-LAP-001
        app.auth_provider.set_user_data(u1.id, "language", "hi")
        app.auth_provider.set_user_data(u1.id, "saved_products", ["VF-LAP-001"])

        # Customer 2 sets Telugu ('te') and saves VF-AUD-001
        app.auth_provider.set_user_data(u2.id, "language", "te")
        app.auth_provider.set_user_data(u2.id, "saved_products", ["VF-AUD-001"])

        # Assert zero leakage between users
        self.assertEqual(app.auth_provider.get_user_data(u1.id, "language"), "hi")
        self.assertEqual(app.auth_provider.get_user_data(u2.id, "language"), "te")
        self.assertEqual(app.auth_provider.get_user_data(u1.id, "saved_products"), ["VF-LAP-001"])
        self.assertEqual(app.auth_provider.get_user_data(u2.id, "saved_products"), ["VF-AUD-001"])

    def test_voice_input_widget_rendering(self):
        """Verify voice input custom component renders with native Streamlit protocol, locale mapping, and no page reloads."""
        import os
        index_path = os.path.join(os.path.dirname(__file__), "..", "vitalforge", "components", "voice_input", "index.html")
        self.assertTrue(os.path.exists(index_path))
        with open(index_path, "r", encoding="utf-8") as f:
            html_content = f.read()

        # Check native speech recognition and Streamlit communication protocol
        self.assertIn("webkitSpeechRecognition", html_content)
        self.assertIn("streamlit:setComponentValue", html_content)
        self.assertIn("streamlit:componentReady", html_content)
        self.assertNotIn("location.href", html_content)  # Zero page reloads
        self.assertNotIn("Object.getOwnPropertyDescriptor", html_content)  # Zero arbitrary DOM manipulation

        # Verify python widget calling with proper locale parameters
        with patch("app.voice_input_widget") as mock_widget:
            # English
            app.render_voice_input_widget(lang="en", widget_id="test_en")
            mock_widget.assert_called_with(
                lang="en",
                voice_locale="en-IN",
                tooltip=app.t("voice_input_tooltip", "en"),
                is_processing=False,
                key="trucart_voice_test_en",
            )

            # Hindi
            app.render_voice_input_widget(lang="hi", widget_id="test_hi")
            mock_widget.assert_called_with(
                lang="hi",
                voice_locale="hi-IN",
                tooltip=app.t("voice_input_tooltip", "hi"),
                is_processing=False,
                key="trucart_voice_test_hi",
            )

            # Telugu
            app.render_voice_input_widget(lang="te", widget_id="test_te")
            mock_widget.assert_called_with(
                lang="te",
                voice_locale="te-IN",
                tooltip=app.t("voice_input_tooltip", "te"),
                is_processing=False,
                key="trucart_voice_test_te",
            )

    def test_voice_response_controls_rendering(self):
        """Verify browser text-to-speech controls render play/stop buttons and voice selector."""
        with patch("streamlit.components.v1.html") as mock_html:
            app.render_voice_response_controls("Here are the best laptops found", turn_id=1, lang="en")
            mock_html.assert_called()
            html_content = str(mock_html.call_args[0][0])
            self.assertIn("speechSynthesis", html_content)
            self.assertIn("SpeechSynthesisUtterance", html_content)
            self.assertIn("playTTS_1", html_content)
            self.assertIn("stopTTS_1", html_content)
            self.assertIn("tts-voice-select-1", html_content)

    def test_render_assistant_turn_empty_catalog_match_mobile_phones(self):
        """Verify querying uncarried products like 'mobile phones' renders reassuring empty state and department pills."""
        resp = self.engine.process_query(self.session, "mobile phones")
        self.assertTrue(resp.is_refusal)
        self.assertEqual(len(resp.recommended_products), 0)
        self.assertIn("mobile", resp.summary.lower())

        with patch("streamlit.markdown") as mock_md, \
             patch("streamlit.columns", return_value=[MagicMock(), MagicMock(), MagicMock(), MagicMock()]), \
             patch("streamlit.button") as mock_btn, \
             patch("streamlit.components.v1.html") as mock_html:

            app.render_assistant_turn(resp, turn_id=5)
            mock_md.assert_called()
            mock_html.assert_called()

            # Ensure markdown includes empty state badge and explanation
            all_md_calls = " ".join(str(call) for call in mock_md.call_args_list)
            self.assertIn("No Exact Catalog Matches", all_md_calls)
            self.assertIn("Explore Verified In-Stock Departments", all_md_calls)

            # Ensure actionable department buttons are rendered
            btn_labels = [call[0][0] for call in mock_btn.call_args_list]
            self.assertTrue(any("Laptops" in lbl for lbl in btn_labels))
            self.assertTrue(any("Audio" in lbl for lbl in btn_labels))
            self.assertTrue(any("Footwear" in lbl for lbl in btn_labels))
            self.assertTrue(any("Kitchen" in lbl for lbl in btn_labels))

    def test_voice_and_typed_queries_execute_identical_pipeline(self):
        """Verify submitting typed or voice queries flows through the exact same engine and session state."""
        # Reset session to fresh state
        st.session_state.chat_session = self.engine.create_session()
        st.session_state.messages = []

        # 1. Fresh query for uncarried inventory produces grounded empty state
        app.handle_query_submission("mobile phones")
        self.assertEqual(len(st.session_state.messages), 2)
        m_user = st.session_state.messages[-2]
        m_asst = st.session_state.messages[-1]
        self.assertEqual(m_user["content"], "mobile phones")
        self.assertTrue(m_asst["response"].is_refusal)
        self.assertIn("mobile", m_asst["response"].summary.lower())
        self.assertEqual(st.session_state.last_submitted_query, "mobile phones")
        self.assertEqual(st.session_state.transcribed_query, "mobile phones")
        self.assertIsNotNone(st.session_state.last_search_results)

        # 2. Reset and search verified inventory
        st.session_state.chat_session = self.engine.create_session()
        app.handle_query_submission("Show me all laptops")
        self.assertEqual(len(st.session_state.messages), 4)
        v_user = st.session_state.messages[-2]
        v_asst = st.session_state.messages[-1]
        self.assertEqual(v_user["content"], "Show me all laptops")
        self.assertGreater(len(v_asst["response"].recommended_products), 0)
        self.assertEqual(st.session_state.last_submitted_query, "Show me all laptops")

    def test_structured_budget_filter_laptops_under_30000(self):
        """Verify 'Show me laptops under 30000.' and currency query correctly apply structured budget filter."""
        # Test 1: Plain number budget
        s1 = self.engine.create_session()
        r1 = self.engine.process_query(s1, "Show me laptops under 30000.")
        self.assertFalse(r1.is_refusal)
        self.assertGreater(len(r1.recommended_products), 0)
        # All recommended products must be laptops and <= 30000
        for p in r1.recommended_products:
            self.assertEqual(p.category, "Laptops")
            self.assertLessEqual(p.price, 30000)
        self.assertEqual(r1.recommended_products[0].sku, "VF-LAP-003")

        # Test 2: Currency symbol budget
        s2 = self.engine.create_session()
        r2 = self.engine.process_query(s2, "Are there any laptops under ₹30,000?")
        self.assertFalse(r2.is_refusal)
        self.assertGreater(len(r2.recommended_products), 0)
        for p in r2.recommended_products:
            self.assertEqual(p.category, "Laptops")
            self.assertLessEqual(p.price, 30000)
        self.assertEqual(r2.recommended_products[0].sku, "VF-LAP-003")

    def test_unrelated_widget_rerun_preserves_search_results(self):
        """Verify language changes, bookmarking, or filter changes do not erase search results."""
        st.session_state.chat_session = self.engine.create_session()
        st.session_state.messages = []
        app.handle_query_submission("Show me laptops under 30000.")

        self.assertEqual(len(st.session_state.messages), 2)
        initial_response = st.session_state.last_search_results
        self.assertIsNotNone(initial_response)

        # Simulate language switch to Hindi
        st.session_state.selected_language = "hi"
        self.assertEqual(len(st.session_state.messages), 2)
        self.assertEqual(st.session_state.last_submitted_query, "Show me laptops under 30000.")
        self.assertEqual(st.session_state.last_search_results, initial_response)

        # Simulate bookmarking product
        prod = initial_response.recommended_products[0]
        with patch("streamlit.rerun"):
            app.toggle_save_product(prod)
            self.assertIn(prod.sku, st.session_state.saved_products)
            # Messages and search results must remain completely intact
            self.assertEqual(len(st.session_state.messages), 2)
            self.assertEqual(st.session_state.messages[-1]["response"], initial_response)

    def test_automatic_voice_submission_and_conversation_continuity(self):
        """Verify automatic voice submission appends query to conversation and preserves context across multiple turns."""
        st.session_state.chat_session = self.engine.create_session()
        st.session_state.messages = []
        st.session_state.last_processed_voice_id = None

        # Turn 1: Say "Is there any red shoes?"
        # Submits automatically without user clicking Search Now or pressing Enter
        with patch("app.voice_input_widget", return_value={"id": "rec_001", "transcript": "Is there any red shoes?"}), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="hero")

        # Acceptance Test 1 & 2: Query submits automatically and appears in current conversation
        self.assertEqual(len(st.session_state.messages), 2)
        self.assertEqual(st.session_state.messages[0]["role"], "user")
        self.assertEqual(st.session_state.messages[0]["content"], "Is there any red shoes?")
        self.assertEqual(st.session_state.messages[1]["role"], "assistant")
        self.assertFalse(st.session_state.messages[1]["response"].is_refusal)
        self.assertEqual(st.session_state.last_processed_voice_id, "rec_001")

        # Acceptance Test 4: One recording produces exactly one submission (duplicate rerun suppression)
        with patch("app.voice_input_widget", return_value={"id": "rec_001", "transcript": "Is there any red shoes?"}), \
             patch("streamlit.rerun") as mock_rerun:
            app.render_voice_input_widget(lang="en", widget_id="hero")
            # Must NOT call rerun or append duplicate messages
            mock_rerun.assert_not_called()
            self.assertEqual(len(st.session_state.messages), 2)

        # Acceptance Test 3: Say a second query. First query and response remain visible!
        with patch("app.voice_input_widget", return_value={"id": "rec_002", "transcript": "Which one is lighter?"}), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="conv_followup")

        # 4 messages now in history: Turn 1 (user + asst) and Turn 2 (user + asst)
        self.assertEqual(len(st.session_state.messages), 4)
        self.assertEqual(st.session_state.messages[0]["content"], "Is there any red shoes?")
        self.assertEqual(st.session_state.messages[2]["content"], "Which one is lighter?")

        # Acceptance Test 5: A typed query still works seamlessly in the same conversation
        app.handle_query_submission("Show warranty details")
        self.assertEqual(len(st.session_state.messages), 6)
        self.assertEqual(st.session_state.messages[4]["content"], "Show warranty details")

        # Acceptance Test 7: An empty recording does not submit
        with patch("app.voice_input_widget", return_value={"id": "rec_empty", "transcript": "   "}), \
             patch("streamlit.rerun") as mock_rerun:
            app.render_voice_input_widget(lang="en", widget_id="conv_followup")
            mock_rerun.assert_not_called()
            self.assertEqual(len(st.session_state.messages), 6)


if __name__ == "__main__":
    unittest.main()
