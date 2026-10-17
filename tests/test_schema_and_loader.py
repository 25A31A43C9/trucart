"""
Tests for Core Schemas, Data Contracts, and Repositories.
"""

import unittest
from pathlib import Path
from vitalforge.core.schema import (
    Product,
    PolicySection,
    EvidenceCitation,
    ClaimType,
    ClaimItem,
    ConstraintState,
    AssistantResponse,
)
from vitalforge.data.loader import CatalogRepository, PolicyRepository


class TestCoreSchemas(unittest.TestCase):
    def test_product_validation_success(self):
        prod = Product(
            sku="VF-TEST-01",
            name="Test Headphones",
            category="Audio",
            price=129.99,
            stock_quantity=10,
        )
        self.assertEqual(prod.sku, "VF-TEST-01")
        self.assertTrue(prod.in_stock)
        self.assertEqual(prod.price, 129.99)

    def test_product_zero_stock_sets_in_stock_false(self):
        prod = Product(
            sku="VF-TEST-02",
            name="Sold Out Item",
            category="Audio",
            price=50.0,
            stock_quantity=0,
        )
        self.assertFalse(prod.in_stock)

    def test_product_negative_price_raises_error(self):
        with self.assertRaises(ValueError):
            Product(
                sku="VF-TEST-03",
                name="Invalid Price",
                category="Audio",
                price=-10.0,
                stock_quantity=5,
            )

    def test_product_negative_stock_raises_error(self):
        with self.assertRaises(ValueError):
            Product(
                sku="VF-TEST-04",
                name="Invalid Stock",
                category="Audio",
                price=10.0,
                stock_quantity=-2,
            )

    def test_policy_section_validation(self):
        policy = PolicySection(
            section_id="POL-TEST-01",
            title="Test Policy",
            category="Returns",
            content="Items can be returned within 14 days.",
        )
        self.assertEqual(policy.section_id, "POL-TEST-01")
        self.assertEqual(policy.category, "Returns")

        with self.assertRaises(ValueError):
            PolicySection(
                section_id="POL-TEST-02",
                title="Empty Content Policy",
                category="Returns",
                content="   ",
            )

    def test_evidence_citation_formatting(self):
        citation = EvidenceCitation(
            source_type="catalog",
            source_id="VF-LAP-001",
            field_or_clause="price",
            verified_value="₹89,999.00",
        )
        formatted = citation.to_citation_str()
        self.assertIn("[CATALOG:VF-LAP-001#price -> ₹89,999.00]", formatted)

    def test_constraint_state_reset(self):
        state = ConstraintState(
            categories=["Laptops"],
            min_price=500.0,
            max_price=1000.0,
            brand_preferences=["ApexTech"],
        )
        self.assertEqual(len(state.categories), 1)
        state.reset()
        self.assertEqual(len(state.categories), 0)
        self.assertIsNone(state.min_price)
        self.assertIsNone(state.max_price)
        self.assertEqual(len(state.brand_preferences), 0)


class TestDataRepositories(unittest.TestCase):
    def setUp(self):
        self.base_dir = Path(__file__).resolve().parent.parent
        self.catalog_path = self.base_dir / "data" / "sample_catalog.json"
        self.policy_path = self.base_dir / "data" / "sample_policies.json"

    def test_load_sample_catalog(self):
        repo = CatalogRepository.load_from_json(self.catalog_path)
        self.assertGreaterEqual(len(repo), 10)

        # Verify SKU lookup (case-insensitive)
        prod = repo.get_by_sku("vf-lap-001")
        self.assertIsNotNone(prod)
        self.assertEqual(prod.name, "AeroBook Pro 14")
        self.assertEqual(prod.price, 89999.00)
        self.assertEqual(prod.currency, "INR")
        self.assertTrue(prod.in_stock)

        # Verify out-of-stock item is properly flagged
        out_of_stock = repo.get_by_sku("VF-AUD-003")
        self.assertIsNotNone(out_of_stock)
        self.assertFalse(out_of_stock.in_stock)
        self.assertEqual(out_of_stock.stock_quantity, 0)

        # Verify category and brand indexing
        categories = repo.get_categories()
        self.assertIn("Laptops", categories)
        self.assertIn("Audio", categories)
        self.assertIn("Footwear", categories)

        brands = repo.get_brands()
        self.assertIn("ApexTech", brands)
        self.assertIn("CuisineCraft", brands)

    def test_load_sample_policies(self):
        repo = PolicyRepository.load_from_json(self.policy_path)
        self.assertGreaterEqual(len(repo), 5)

        # Lookup by section ID
        returns_pol = repo.get_by_id("POL-RET-01")
        self.assertIsNotNone(returns_pol)
        self.assertEqual(returns_pol.category, "Returns")
        self.assertTrue(any("30 calendar days" in r for r in returns_pol.rules))

        # Lookup by category
        shipping_pols = repo.get_by_category("Shipping")
        self.assertEqual(len(shipping_pols), 1)
        self.assertEqual(shipping_pols[0].section_id, "POL-SHP-01")


if __name__ == "__main__":
    unittest.main()
