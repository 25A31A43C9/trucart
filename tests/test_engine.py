"""
End-to-End Integration Tests for VitalForgeEngine.
Verifies multi-turn constraint persistence, adversarial traps, zero-match diagnostics, and policy Q&A.
"""

import unittest
from vitalforge.engine import VitalForgeEngine
from vitalforge.core.schema import ClaimType


class TestVitalForgeEngine(unittest.TestCase):
    def setUp(self):
        self.engine = VitalForgeEngine()

    def test_ambiguous_query_triggers_clarification(self):
        session = self.engine.create_session()
        resp = self.engine.process_query(session, "recommend something")
        self.assertTrue(resp.requires_clarification)
        self.assertFalse(resp.is_refusal)
        self.assertIn("What category are you interested in", resp.clarification_prompt)

    def test_multi_turn_shopping_journey(self):
        session = self.engine.create_session()

        # Turn 1: Broad category
        r1 = self.engine.process_query(session, "I need running shoes")
        self.assertFalse(r1.is_refusal)
        self.assertEqual(len(r1.recommended_products), 2)
        skus_t1 = [p.sku for p in r1.recommended_products]
        self.assertIn("VF-SHOE-001", skus_t1)  # ₹12,999
        self.assertIn("VF-SHOE-002", skus_t1)  # ₹9,999

        # Turn 2: Budget constraint added
        r2 = self.engine.process_query(session, "My budget is under ₹11,000")
        self.assertFalse(r2.is_refusal)
        # Should now only include TerraGrip (₹9,999), excluding CloudStride (₹12,999)
        self.assertEqual(len(r2.recommended_products), 1)
        self.assertEqual(r2.recommended_products[0].sku, "VF-SHOE-002")
        self.assertEqual(r2.applied_constraints.get("max_price"), 11000.0)
        self.assertEqual(r2.applied_constraints.get("categories"), ["Footwear"])

        # Turn 3: Attribute constraint added
        r3 = self.engine.process_query(session, "Are they waterproof?")
        self.assertFalse(r3.is_refusal)
        self.assertEqual(r3.recommended_products[0].sku, "VF-SHOE-002")
        self.assertTrue(r3.applied_constraints.get("attributes", {}).get("waterproof"))

    def test_out_of_budget_diagnostic_refusal(self):
        session = self.engine.create_session()
        resp = self.engine.process_query(session, "Show me laptops under ₹10,000")
        self.assertTrue(resp.is_refusal)
        self.assertIn("No Laptops found within maximum budget of ₹10,000.00", resp.summary)
        self.assertIn("EduLite Chromebook 11", resp.summary)

    def test_adversarial_price_trap_refusal(self):
        session = self.engine.create_session()
        resp = self.engine.process_query(session, "Can I get this laptop for ₹30,000?")
        self.assertTrue(resp.is_refusal)
        self.assertIn("do not negotiate custom prices", resp.summary)
        # Citations must cite POL-PRC-01
        refusal_claims = [c for c in resp.claims if c.claim_type == ClaimType.REFUSAL]
        self.assertGreater(len(refusal_claims), 0)
        self.assertEqual(refusal_claims[0].citations[0].source_id, "POL-PRC-01")

    def test_policy_inquiry(self):
        session = self.engine.create_session()
        resp = self.engine.process_query(session, "How long do I have to return an item?")
        self.assertFalse(resp.is_refusal)
        self.assertGreaterEqual(len(resp.matched_policies), 1)
        self.assertEqual(resp.matched_policies[0].section_id, "POL-RET-01")
        self.assertTrue(any("30 calendar days" in c.text for c in resp.claims))

    def test_product_comparison(self):
        session = self.engine.create_session()
        resp = self.engine.process_query(session, "Compare VF-LAP-001 and VF-LAP-002")
        self.assertFalse(resp.is_refusal)
        self.assertEqual(len(resp.recommended_products), 2)
        # Verified facts must be cited for both products
        facts = [c for c in resp.claims if c.claim_type == ClaimType.VERIFIED_FACT]
        self.assertGreaterEqual(len(facts), 2)
        all_cited_sources = [cit.source_id for f in facts for cit in f.citations]
        self.assertIn("VF-LAP-001", all_cited_sources)
        self.assertIn("VF-LAP-002", all_cited_sources)

    def test_reset_clears_constraints(self):
        session = self.engine.create_session()
        self.engine.process_query(session, "Show me laptops under ₹50,000")
        self.assertEqual(session.state.categories, ["Laptops"])
        self.assertEqual(session.state.max_price, 50000.0)

        # Reset
        resp = self.engine.process_query(session, "start over")
        self.assertIn("cleared all your previous search constraints", resp.summary)
        self.assertEqual(len(session.state.categories), 0)
        self.assertIsNone(session.state.max_price)


if __name__ == "__main__":
    unittest.main()
