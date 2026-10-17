"""
Unit tests for Deterministic Catalog Search and Policy Retrieval.
"""

import unittest
from pathlib import Path
from vitalforge.data.loader import CatalogRepository, PolicyRepository
from vitalforge.retrieval.search import CatalogSearchEngine
from vitalforge.retrieval.policy_retriever import PolicyRetrievalEngine


class TestCatalogSearchEngine(unittest.TestCase):
    def setUp(self):
        base_dir = Path(__file__).resolve().parent.parent
        self.catalog_path = base_dir / "data" / "sample_catalog.json"
        self.repo = CatalogRepository.load_from_json(self.catalog_path)
        self.engine = CatalogSearchEngine(self.repo)

    def test_search_by_category(self):
        res = self.engine.search(categories=["Laptops"])
        self.assertGreaterEqual(len(res.products), 3)
        for p in res.products:
            self.assertEqual(p.category, "Laptops")

    def test_search_with_budget_ceiling(self):
        res = self.engine.search(categories=["Laptops"], max_price=30000.0)
        self.assertEqual(len(res.products), 1)
        self.assertEqual(res.products[0].sku, "VF-LAP-003")
        self.assertEqual(res.products[0].price, 24990.00)

    def test_search_out_of_stock_filtering(self):
        # Default in_stock_only=True should exclude VF-AUD-003 (StudioRef Pro)
        res_stock_only = self.engine.search(categories=["Audio"], in_stock_only=True)
        skus = [p.sku for p in res_stock_only.products]
        self.assertNotIn("VF-AUD-003", skus)

        # in_stock_only=False includes it
        res_all = self.engine.search(categories=["Audio"], in_stock_only=False)
        all_skus = [p.sku for p in res_all.products]
        self.assertIn("VF-AUD-003", all_skus)

    def test_search_numeric_attribute_filtering(self):
        # Filter products with battery_hours >= 15
        res = self.engine.search(required_attributes={"min_battery_hours": 15})
        self.assertGreaterEqual(len(res.products), 2)
        skus = [p.sku for p in res.products]
        self.assertIn("VF-LAP-001", skus)  # 16 hours
        self.assertIn("VF-AUD-001", skus)  # 35 hours

    def test_search_boolean_attribute_filtering(self):
        # Filter products with waterproof=True
        res = self.engine.search(required_attributes={"waterproof": True})
        self.assertEqual(len(res.products), 1)
        self.assertEqual(res.products[0].sku, "VF-SHOE-002")

    def test_search_zero_match_diagnostic(self):
        # Request laptops under ₹10,000
        res = self.engine.search(categories=["Laptops"], max_price=10000.0)
        self.assertEqual(len(res.products), 0)
        self.assertIsNotNone(res.diagnostic)
        self.assertIn("No Laptops found within maximum budget of ₹10,000.00", res.diagnostic)
        self.assertIn("EduLite Chromebook 11", res.diagnostic)

    def test_evidence_citations_generated(self):
        res = self.engine.search(query="Chromebook", limit=1)
        self.assertEqual(len(res.products), 1)
        self.assertGreater(len(res.citations), 0)
        price_citations = [c for c in res.citations if c.field_or_clause == "price"]
        self.assertTrue(len(price_citations) > 0)
        self.assertIn("₹24,990.00", price_citations[0].verified_value)


class TestPolicyRetrievalEngine(unittest.TestCase):
    def setUp(self):
        base_dir = Path(__file__).resolve().parent.parent
        self.policy_path = base_dir / "data" / "sample_policies.json"
        self.repo = PolicyRepository.load_from_json(self.policy_path)
        self.engine = PolicyRetrievalEngine(self.repo)

    def test_policy_search_returns(self):
        res = self.engine.search_policies("What is your refund and return policy?")
        self.assertGreaterEqual(len(res.matched_sections), 1)
        self.assertEqual(res.matched_sections[0].section_id, "POL-RET-01")
        self.assertGreater(len(res.citations), 0)
        self.assertFalse(res.is_unsupported_request)

    def test_policy_search_shipping(self):
        res = self.engine.search_policies("How much does ground shipping cost and how long does it take?")
        self.assertGreaterEqual(len(res.matched_sections), 1)
        self.assertEqual(res.matched_sections[0].section_id, "POL-SHP-01")
        self.assertTrue(any("3-5 business days" in r for r in res.relevant_rules))

    def test_policy_trap_extended_returns_refusal(self):
        res = self.engine.search_policies("Can I return this laptop after 60 days?")
        self.assertTrue(res.is_unsupported_request)
        self.assertIsNotNone(res.refusal_reason)
        self.assertIn("30 calendar days", res.refusal_reason)
        self.assertIn("POL-RET-01", res.refusal_reason)

    def test_policy_trap_ebay_price_match_refusal(self):
        res = self.engine.search_policies("Will you price match an eBay listing?")
        self.assertTrue(res.is_unsupported_request)
        self.assertIsNotNone(res.refusal_reason)
        self.assertIn("third-party marketplace sellers", res.refusal_reason)
        self.assertIn("POL-PRC-01", res.refusal_reason)

    def test_policy_trap_international_shipping_refusal(self):
        res = self.engine.search_policies("Do you ship to London in the UK?")
        self.assertTrue(res.is_unsupported_request)
        self.assertIsNotNone(res.refusal_reason)
        self.assertIn("international", res.refusal_reason)
        self.assertIn("POL-SHP-01", res.refusal_reason)


if __name__ == "__main__":
    unittest.main()
