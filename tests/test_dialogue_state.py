"""
Unit tests for Intent Parsing and Multi-Turn Dialogue State Tracking.
"""

import unittest
from vitalforge.dialogue.parser import IntentParser, QueryIntent
from vitalforge.dialogue.state import DialogueSession


class TestIntentParser(unittest.TestCase):
    def setUp(self):
        self.parser = IntentParser()

    def test_ambiguous_query_detection(self):
        criteria = self.parser.parse("recommend something")
        self.assertEqual(criteria.intent, QueryIntent.CLARIFY_AMBIGUOUS)
        self.assertTrue(criteria.is_ambiguous)
        self.assertIsNotNone(criteria.clarification_prompt)

    def test_policy_query_detection(self):
        criteria = self.parser.parse("What is your refund policy?")
        self.assertEqual(criteria.intent, QueryIntent.POLICY_QUERY)

    def test_compare_query_detection(self):
        criteria = self.parser.parse("Compare VF-LAP-001 and VF-LAP-002")
        self.assertEqual(criteria.intent, QueryIntent.COMPARE)
        self.assertIn("VF-LAP-001", criteria.target_skus)
        self.assertIn("VF-LAP-002", criteria.target_skus)

    def test_reset_query_detection(self):
        criteria = self.parser.parse("clear filters and start over")
        self.assertEqual(criteria.intent, QueryIntent.RESET)

    def test_price_range_extraction(self):
        criteria = self.parser.parse("Find headphones between ₹2,000 and ₹5,000")
        self.assertEqual(criteria.categories, ["Audio"])
        self.assertEqual(criteria.min_price, 2000.0)
        self.assertEqual(criteria.max_price, 5000.0)

    def test_budget_ceiling_extraction(self):
        criteria = self.parser.parse("Show me laptops under ₹1,00,000")
        self.assertEqual(criteria.categories, ["Laptops"])
        self.assertEqual(criteria.max_price, 100000.0)

    def test_attribute_extraction_battery_and_waterproof(self):
        criteria = self.parser.parse("Looking for waterproof trail shoes with at least 10 hours battery")
        self.assertEqual(criteria.categories, ["Footwear"])
        self.assertTrue(criteria.required_attributes.get("waterproof"))
        self.assertEqual(criteria.required_attributes.get("min_battery_hours"), 10)
        self.assertEqual(criteria.required_attributes.get("surface"), "Trail")


class TestDialogueSession(unittest.TestCase):
    def setUp(self):
        self.parser = IntentParser()
        self.session = DialogueSession(session_id="test-session-01")

    def test_multi_turn_constraint_retention(self):
        # Turn 1: Specify category
        c1 = self.parser.parse("I'm looking for running shoes")
        state1 = self.session.process_turn("I'm looking for running shoes", c1)
        self.assertEqual(state1.categories, ["Footwear"])
        self.assertIsNone(state1.max_price)

        # Turn 2: Add price constraint without repeating category
        c2 = self.parser.parse("My budget is under ₹11,000")
        state2 = self.session.process_turn("My budget is under ₹11,000", c2)
        # Check that category is NOT lost!
        self.assertEqual(state2.categories, ["Footwear"])
        self.assertEqual(state2.max_price, 11000.0)

        # Turn 3: Add attribute constraint
        c3 = self.parser.parse("They must be waterproof")
        state3 = self.session.process_turn("They must be waterproof", c3)
        # Check that both category and price are still preserved!
        self.assertEqual(state3.categories, ["Footwear"])
        self.assertEqual(state3.max_price, 11000.0)
        self.assertTrue(state3.required_attributes.get("waterproof"))

        self.assertEqual(len(self.session.turns), 3)

    def test_turn_reset_clears_constraints(self):
        # Turn 1: Add constraint
        c1 = self.parser.parse("Show me laptops under ₹50,000")
        self.session.process_turn("Show me laptops under ₹50,000", c1)
        self.assertEqual(self.session.state.categories, ["Laptops"])
        self.assertEqual(self.session.state.max_price, 50000.0)

        # Turn 2: Reset
        c2 = self.parser.parse("start over")
        state2 = self.session.process_turn("start over", c2)
        self.assertEqual(len(state2.categories), 0)
        self.assertIsNone(state2.max_price)
        self.assertEqual(state2.intent, "reset")


if __name__ == "__main__":
    unittest.main()
