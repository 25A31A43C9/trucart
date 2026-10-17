"""
Tests for Indian Rupee (INR, ₹) Pricing and Formatting Compliance.
Verifies Indian numbering system, realistic demo prices, explicit INR currency storage,
and strict prevention of USD / '$' labels in all customer-facing outputs.
"""

import unittest
from vitalforge.core.formatting import format_inr
from vitalforge.data.loader import CatalogRepository
from vitalforge.dialogue.parser import IntentParser
from vitalforge.engine import VitalForgeEngine
from vitalforge.cli import format_response_terminal


class TestCurrencyINR(unittest.TestCase):
    def setUp(self):
        self.engine = VitalForgeEngine()
        self.parser = IntentParser()

    def test_inr_formatting_basic_and_decimals(self):
        """Test zero, small values, and decimal precision."""
        self.assertEqual(format_inr(0), "₹0.00")
        self.assertEqual(format_inr(0.0), "₹0.00")
        self.assertEqual(format_inr(0.5), "₹0.50")
        self.assertEqual(format_inr(99), "₹99.00")
        self.assertEqual(format_inr(999), "₹999.00")
        self.assertEqual(format_inr(1299.5), "₹1,299.50")
        self.assertEqual(format_inr(9999.99), "₹9,999.99")

    def test_inr_indian_number_grouping(self):
        """Test Indian numbering system (3 digits, then groups of 2)."""
        self.assertEqual(format_inr(10000), "₹10,000.00")
        self.assertEqual(format_inr(89999), "₹89,999.00")
        self.assertEqual(format_inr(135000), "₹1,35,000.00")
        self.assertEqual(format_inr(149900), "₹1,49,900.00")
        self.assertEqual(format_inr(1000000), "₹10,00,000.00")  # 10 Lakhs
        self.assertEqual(format_inr(10000000), "₹1,00,00,000.00")  # 1 Crore
        self.assertEqual(format_inr(123456789.75), "₹12,34,56,789.75")

    def test_inr_negative_and_no_symbol(self):
        """Test negative amounts and include_symbol=False."""
        self.assertEqual(format_inr(-500), "-₹500.00")
        self.assertEqual(format_inr(-135000), "-₹1,35,000.00")
        self.assertEqual(format_inr(135000, include_symbol=False), "1,35,000.00")
        self.assertEqual(format_inr(-135000, include_symbol=False), "-1,35,000.00")

    def test_intent_parser_inr_variations(self):
        """Test parsing of various Indian currency syntaxes, multipliers, and groupings."""
        # Symbol prefix with Indian comma grouping
        c1 = self.parser.parse("Show me laptops under ₹1,50,000")
        self.assertEqual(c1.max_price, 150000.0)

        # 'rs' prefix
        c2 = self.parser.parse("Show me laptops under rs 50,000")
        self.assertEqual(c2.max_price, 50000.0)

        # 'inr' prefix
        c3 = self.parser.parse("Show me laptops under INR 30000")
        self.assertEqual(c3.max_price, 30000.0)

        # Range query with ₹
        c4 = self.parser.parse("Find headphones between ₹2,000 and ₹10,000")
        self.assertEqual(c4.min_price, 2000.0)
        self.assertEqual(c4.max_price, 10000.0)

        # Multipliers: k, lakh, crore
        c5 = self.parser.parse("Show me laptops under 50k")
        self.assertEqual(c5.max_price, 50000.0)

        c6 = self.parser.parse("Laptops under 1.5 lakh")
        self.assertEqual(c6.max_price, 150000.0)

        c7 = self.parser.parse("Laptops under 1 crore")
        self.assertEqual(c7.max_price, 10000000.0)

    def test_all_catalog_products_have_explicit_inr_currency(self):
        """Verify data model enforces currency='INR' and realistic INR prices."""
        catalog = self.engine.catalog_repo.get_all()
        self.assertGreater(len(catalog), 0)
        for prod in catalog:
            self.assertEqual(prod.currency, "INR")
            # Demo prices must be realistic INR amounts (> ₹1,000)
            self.assertGreaterEqual(prod.price, 1000.0)

    def test_prevention_of_usd_in_search_response(self):
        """Verify product search contains ₹ and strictly no $ or USD."""
        session = self.engine.create_session()
        resp = self.engine.process_query(session, "Show me running shoes under ₹15,000")

        self.assertFalse(resp.is_refusal)
        self.assertIn("₹", resp.summary)
        self.assertNotIn("$", resp.summary)
        self.assertNotIn("USD", resp.summary)

        for claim in resp.claims:
            self.assertNotIn("$", claim.text)
            self.assertNotIn("USD", claim.text)
            for cit in claim.citations:
                self.assertNotIn("$", cit.verified_value)
                self.assertNotIn("USD", cit.verified_value)
                self.assertNotIn("$", cit.to_citation_str())

    def test_prevention_of_usd_in_comparison_response(self):
        """Verify comparison output contains ₹ and strictly no $ or USD."""
        session = self.engine.create_session()
        resp = self.engine.process_query(session, "Compare VF-LAP-001 and VF-LAP-002")

        self.assertFalse(resp.is_refusal)
        self.assertTrue(any("₹" in c.text for c in resp.claims))
        self.assertNotIn("$", resp.summary)
        self.assertNotIn("USD", resp.summary)

        for claim in resp.claims:
            self.assertNotIn("$", claim.text)
            self.assertNotIn("USD", claim.text)
            for cit in claim.citations:
                self.assertNotIn("$", cit.verified_value)
                self.assertNotIn("USD", cit.verified_value)

    def test_prevention_of_usd_in_diagnostic_refusal(self):
        """Verify out-of-budget diagnostic refusal contains ₹ and strictly no $ or USD."""
        session = self.engine.create_session()
        resp = self.engine.process_query(session, "Show me laptops under ₹5,000")

        self.assertTrue(resp.is_refusal)
        self.assertIn("₹", resp.summary)
        self.assertNotIn("$", resp.summary)
        self.assertNotIn("USD", resp.summary)

    def test_prevention_of_usd_in_terminal_formatting(self):
        """Verify CLI terminal output formatting has ₹ and strictly no $ or USD."""
        session = self.engine.create_session()
        resp = self.engine.process_query(session, "Show me laptops under ₹30,000")
        formatted = format_response_terminal(resp)

        self.assertIn("₹", formatted)
        self.assertNotIn("$", formatted)
        self.assertNotIn("USD", formatted)


if __name__ == "__main__":
    unittest.main()
