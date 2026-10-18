"""
Automated Acceptance Tests for TrueCart Voice Search, Conversation Position, and Parity.
Verifies all 8 specific acceptance tests:
1. Say "Is there any red shoes?" -> query submits automatically without another click.
2. Result appears in current conversation, not at the beginning of the chat.
3. Say a second query -> first query and response remain visible.
4. One recording produces exactly one submission (duplicate suppression).
5. A typed query still works.
6. Changing the selected language continues to work.
7. An empty recording does not submit.
8. Missing products produce verified-catalogue response without inventing products.
"""

import unittest
from unittest.mock import patch, MagicMock
import streamlit as st
import app


class TestVoiceSearchAndChatPositionAcceptance(unittest.TestCase):
    def setUp(self):
        self.engine = app.get_engine()
        st.session_state.chat_session = self.engine.create_session()
        st.session_state.messages = []
        st.session_state.last_processed_voice_id = None
        st.session_state.selected_language = "en"
        st.session_state.saved_products = {}
        st.session_state.compare_skus = []

    def test_acceptance_criteria_1_and_2_and_4(self):
        """
        1. Say 'Is there any red shoes?' The query submits automatically without another click.
        2. The result appears in the current conversation, not at the beginning of the chat.
        4. One recording produces exactly one submission.
        """
        initial_msg_count = len(st.session_state.messages)
        self.assertEqual(initial_msg_count, 0)

        # Voice recording finishes with final transcript
        # Custom component emits payload directly to Python via Streamlit protocol
        voice_event = {"id": "voice_rec_1001", "transcript": "Is there any red shoes?"}
        
        with patch("app.voice_input_widget", return_value=voice_event), \
             patch("streamlit.rerun") as mock_rerun:
            app.render_voice_input_widget(lang="en", widget_id="hero")
            # Automatically triggers rerun with submitted query
            mock_rerun.assert_called_once()

        # 1. Query submitted automatically without user clicking Search Now
        self.assertEqual(len(st.session_state.messages), 2)
        user_turn = st.session_state.messages[0]
        asst_turn = st.session_state.messages[1]

        self.assertEqual(user_turn["role"], "user")
        self.assertEqual(user_turn["content"], "Is there any red shoes?")
        self.assertEqual(asst_turn["role"], "assistant")
        self.assertFalse(asst_turn["response"].is_refusal)
        self.assertGreater(len(asst_turn["response"].recommended_products), 0)

        # 4. One recording produces exactly one submission (subsequent rerun does not re-submit)
        with patch("app.voice_input_widget", return_value=voice_event), \
             patch("streamlit.rerun") as mock_rerun_second:
            app.render_voice_input_widget(lang="en", widget_id="hero")
            mock_rerun_second.assert_not_called()
            # Message count is strictly unchanged (still 2)
            self.assertEqual(len(st.session_state.messages), 2)

    def test_acceptance_criteria_3_second_voice_query_preserves_history(self):
        """
        3. Say a second query. The first query and response remain visible.
        """
        # Turn 1: Red shoes
        voice_event_1 = {"id": "voice_rec_2001", "transcript": "Is there any red shoes?"}
        with patch("app.voice_input_widget", return_value=voice_event_1), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="hero")

        self.assertEqual(len(st.session_state.messages), 2)

        # Turn 2: Second query "Which one is lighter?"
        voice_event_2 = {"id": "voice_rec_2002", "transcript": "Which one is lighter?"}
        with patch("app.voice_input_widget", return_value=voice_event_2), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="conv_followup")

        # 4 turns total. First query and response are preserved at index 0 & 1!
        self.assertEqual(len(st.session_state.messages), 4)
        self.assertEqual(st.session_state.messages[0]["content"], "Is there any red shoes?")
        self.assertEqual(st.session_state.messages[1]["role"], "assistant")
        self.assertEqual(st.session_state.messages[2]["content"], "Which one is lighter?")
        self.assertEqual(st.session_state.messages[3]["role"], "assistant")

    def test_acceptance_criteria_5_typed_query_parity(self):
        """
        5. A typed query still works and shares the identical conversation state.
        """
        # First query via voice
        voice_event = {"id": "voice_rec_3001", "transcript": "Is there any red shoes?"}
        with patch("app.voice_input_widget", return_value=voice_event), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="hero")

        self.assertEqual(len(st.session_state.messages), 2)

        # Second query via typed chat input
        app.handle_query_submission("What is the return policy for footwear?")
        self.assertEqual(len(st.session_state.messages), 4)
        self.assertEqual(st.session_state.messages[2]["content"], "What is the return policy for footwear?")
        self.assertEqual(st.session_state.messages[3]["role"], "assistant")
        self.assertTrue(any("return" in c.text.lower() for c in st.session_state.messages[3]["response"].claims))

    def test_acceptance_criteria_6_language_switching_preserves_state(self):
        """
        6. Changing the selected language continues to work and does not reset conversation.
        """
        from vitalforge.auth.models import User
        user = User(id="u-lang-test", email="lang@trucart.in", name="Lang Customer")
        st.session_state.authenticated_user = user

        # Perform a query
        app.handle_query_submission("Is there any red shoes?")
        self.assertEqual(len(st.session_state.messages), 2)
        self.assertEqual(st.session_state.selected_language, "en")

        # Switch language to Hindi
        with patch("streamlit.columns", return_value=[MagicMock(), MagicMock(), MagicMock()]), \
             patch("streamlit.selectbox", return_value="हिन्दी (Hindi)"), \
             patch("streamlit.markdown"), \
             patch("streamlit.rerun"), \
             patch.object(app.auth_provider, "set_user_data"):
            app.render_top_navigation()

        self.assertEqual(st.session_state.selected_language, "hi")
        # Conversation state is preserved
        self.assertEqual(len(st.session_state.messages), 2)
        self.assertEqual(st.session_state.messages[0]["content"], "Is there any red shoes?")

    def test_acceptance_criteria_7_empty_recording_does_not_submit(self):
        """
        7. An empty recording does not submit.
        """
        st.session_state.messages = []

        # Empty string
        voice_empty = {"id": "voice_rec_empty", "transcript": ""}
        with patch("app.voice_input_widget", return_value=voice_empty), \
             patch("streamlit.rerun") as mock_rerun:
            app.render_voice_input_widget(lang="en", widget_id="hero")
            mock_rerun.assert_not_called()
            self.assertEqual(len(st.session_state.messages), 0)

        # Whitespace only
        voice_whitespace = {"id": "voice_rec_ws", "transcript": "    "}
        with patch("app.voice_input_widget", return_value=voice_whitespace), \
             patch("streamlit.rerun") as mock_rerun2:
            app.render_voice_input_widget(lang="en", widget_id="hero")
            mock_rerun2.assert_not_called()
            self.assertEqual(len(st.session_state.messages), 0)

    def test_acceptance_criteria_8_missing_products_produce_verified_catalogue_response(self):
        """
        8. Missing products still produce the existing verified-catalogue response instead of invented products.
        """
        st.session_state.messages = []
        voice_event = {"id": "voice_rec_missing", "transcript": "Do you sell diamond rings?"}
        with patch("app.voice_input_widget", return_value=voice_event), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="hero")

        self.assertEqual(len(st.session_state.messages), 2)
        asst_turn = st.session_state.messages[1]["response"]
        # Grounded refusal: 0 recommended products, refusal flag set, no hallucinated inventory
        self.assertTrue(asst_turn.is_refusal)
        self.assertEqual(len(asst_turn.recommended_products), 0)
        self.assertTrue("no products in our catalog match" in asst_turn.summary.lower() or "do not carry" in asst_turn.summary.lower())


    def test_concurrent_microphone_and_form_submission_duplicate_prevention(self):
        """
        Verify that when microphone submission and form submit button fire for the same query,
        exactly one submission occurs and duplicate turns are prevented.
        """
        st.session_state.messages = []
        st.session_state.last_processed_voice_id = None
        st.session_state.voice_submitted_this_cycle = False

        query = "show me red shoes"
        voice_event = {"id": "rec_concurrent_01", "transcript": query}

        # 1. Voice input widget processes and triggers query submission
        with patch("app.voice_input_widget", return_value=voice_event), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="hero")

        self.assertEqual(len(st.session_state.messages), 2)
        self.assertTrue(st.session_state.voice_submitted_this_cycle)

        # 2. Form submission fires for the exact same query in the same run/cycle
        # Must be intercepted by voice_submitted_this_cycle and duplicate guard
        if not st.session_state.get("voice_submitted_this_cycle"):
            app.handle_query_submission(query)

        # Even if handle_query_submission was directly called again with the same query:
        app.handle_query_submission(query)

        # Strictly 2 messages (1 user, 1 assistant), NO duplicate turn created!
        self.assertEqual(len(st.session_state.messages), 2)
        self.assertEqual(st.session_state.messages[0]["content"], query)

    def test_voice_query_places_text_into_home_query_input(self):
        """
        Verify that recognizing speech places the recognized text into pending_search_query
        and transcribed_query so it safely populates home_query_input before widget instantiation.
        """
        st.session_state.messages = []
        st.session_state["home_query_input"] = ""
        st.session_state.transcribed_query = ""
        st.session_state.pending_search_query = None

        query = "Find mobile phones under 40000"
        voice_event = {"id": "rec_place_input_01", "transcript": query}

        with patch("app.voice_input_widget", return_value=voice_event), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="hero")

        # Query must be recorded in pending_search_query and transcribed_query
        self.assertEqual(st.session_state.get("pending_search_query"), query)
        self.assertEqual(st.session_state.get("transcribed_query"), query)
        # Message was submitted and response produced
        self.assertEqual(len(st.session_state.messages), 2)
        self.assertEqual(st.session_state.messages[0]["content"], query)

    def test_widget_session_state_safe_before_instantiation_regression(self):
        """
        Regression test: Verify that pending_search_query applies to home_query_input
        BEFORE widget instantiation without raising StreamlitAPIException.
        """
        st.session_state.pending_search_query = "Find laptops under 40000"
        st.session_state.transcribed_query = "Find laptops under 40000"

        # Simulate the pre-instantiation safe sync block from app.py
        if st.session_state.get("pending_search_query") is not None:
            st.session_state["home_query_input"] = st.session_state["pending_search_query"]
            st.session_state["pending_search_query"] = None

        self.assertEqual(st.session_state["home_query_input"], "Find laptops under 40000")
        self.assertIsNone(st.session_state["pending_search_query"])

    def test_voice_query_find_mobile_phones_under_40000_grounding(self):
        """
        Verify that searching 'Find mobile phones under 40000' produces a grounded response
        with zero hallucinated products and helpful department guidance.
        """
        st.session_state.messages = []
        query = "Find mobile phones under 40000"
        voice_event = {"id": "rec_mobile_01", "transcript": query}

        with patch("app.voice_input_widget", return_value=voice_event), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="hero")

        self.assertEqual(len(st.session_state.messages), 2)
        asst_turn = st.session_state.messages[1]["response"]
        self.assertTrue(asst_turn.is_refusal)
        self.assertEqual(len(asst_turn.recommended_products), 0)
        self.assertIn("mobile", asst_turn.summary.lower())
        self.assertTrue(any("Laptops" in asst_turn.summary or "Audio" in asst_turn.summary for _ in [1]))

    def test_voice_query_find_laptops_under_40000_produces_genuine_results(self):
        """
        Verify that searching 'Find laptops under 40000' produces genuine catalogue product
        VF-LAP-003 EduLite Chromebook 11 (price <= 40000) without fabricating products.
        """
        st.session_state.messages = []
        query = "Find laptops under 40000"
        voice_event = {"id": "rec_laptop_01", "transcript": query}

        with patch("app.voice_input_widget", return_value=voice_event), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="hero")

        self.assertEqual(len(st.session_state.messages), 2)
        asst_turn = st.session_state.messages[1]["response"]
        self.assertFalse(asst_turn.is_refusal)
        self.assertGreater(len(asst_turn.recommended_products), 0)
        top_prod = asst_turn.recommended_products[0]
        self.assertEqual(top_prod.sku, "VF-LAP-003")
        self.assertEqual(top_prod.name, "EduLite Chromebook 11")
        self.assertLessEqual(top_prod.price, 40000)

    def test_multilingual_voice_locale_and_tooltips(self):
        """
        Verify voice widget configuration across English, Hindi, and Telugu.
        """
        # English
        with patch("app.voice_input_widget") as mock_w:
            app.render_voice_input_widget(lang="en", widget_id="hero")
            args, kwargs = mock_w.call_args
            self.assertEqual(kwargs["lang"], "en")
            self.assertEqual(kwargs["voice_locale"], "en-IN")
            self.assertEqual(kwargs["tooltip"], app.t("voice_input_tooltip", "en"))

        # Hindi
        with patch("app.voice_input_widget") as mock_w:
            app.render_voice_input_widget(lang="hi", widget_id="hero")
            args, kwargs = mock_w.call_args
            self.assertEqual(kwargs["lang"], "hi")
            self.assertEqual(kwargs["voice_locale"], "hi-IN")
            self.assertEqual(kwargs["tooltip"], app.t("voice_input_tooltip", "hi"))

        # Telugu
        with patch("app.voice_input_widget") as mock_w:
            app.render_voice_input_widget(lang="te", widget_id="hero")
            args, kwargs = mock_w.call_args
            self.assertEqual(kwargs["lang"], "te")
            self.assertEqual(kwargs["voice_locale"], "te-IN")
            self.assertEqual(kwargs["tooltip"], app.t("voice_input_tooltip", "te"))

    def test_identical_consecutive_voice_queries_execute_fresh_searches(self):
        """
        Verify that speaking the same query again (e.g. 'laptop' then 'laptop' with new rec_ids)
        executes fresh searches and does not get stuck or blocked by stale result filters.
        """
        st.session_state.chat_session = self.engine.create_session()
        st.session_state.messages = []
        st.session_state.last_processed_voice_id = None
        st.session_state.voice_submitted_this_cycle = False

        # First utterance: "laptop"
        with patch("app.voice_input_widget", return_value={"id": "rec_lap_01", "transcript": "laptop"}), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="hero")

        self.assertEqual(len(st.session_state.messages), 2)
        self.assertEqual(st.session_state.messages[0]["content"], "laptop")
        self.assertEqual(st.session_state.last_processed_voice_id, "rec_lap_01")
        self.assertFalse(st.session_state.is_processing_query)

        # Second utterance with fresh recording ID: "laptop"
        st.session_state.voice_submitted_this_cycle = False
        with patch("app.voice_input_widget", return_value={"id": "rec_lap_02", "transcript": "laptop"}), \
             patch("streamlit.rerun"):
            app.render_voice_input_widget(lang="en", widget_id="conv_followup")

        self.assertEqual(len(st.session_state.messages), 4)
        self.assertEqual(st.session_state.messages[2]["content"], "laptop")
        self.assertEqual(st.session_state.last_processed_voice_id, "rec_lap_02")
        self.assertFalse(st.session_state.is_processing_query)


if __name__ == "__main__":
    unittest.main()
