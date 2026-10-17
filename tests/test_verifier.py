"""
Unit tests for EvidenceVerifier and Anti-Hallucination Guardrails.
"""

import unittest
from pathlib import Path
from vitalforge.data.loader import CatalogRepository, PolicyRepository
from vitalforge.guardrails.verifier import EvidenceVerifier, ViolationType
from vitalforge.core.schema import AssistantResponse, ClaimItem, ClaimType, EvidenceCitation


class TestEvidenceVerifier(unittest.TestCase):
    def setUp(self):
        base_dir = Path(__file__).resolve().parent.parent
        catalog_path = base_dir / "data" / "sample_catalog.json"
        policy_path = base_dir / "data" / "sample_policies.json"
        self.catalog = CatalogRepository.load_from_json(catalog_path)
        self.policies = PolicyRepository.load_from_json(policy_path)
        self.verifier = EvidenceVerifier(self.catalog, self.policies)

    def test_verify_accurate_price(self):
        # VF-LAP-001 is ₹89,999.00
        res = self.verifier.verify_product_claim(sku="VF-LAP-001", claimed_price=89999.00)
        self.assertTrue(res.is_valid)
        self.assertEqual(res.violation_type, ViolationType.NONE)
        self.assertEqual(len(res.verified_citations), 1)
        self.assertIn("₹89,999.00", res.verified_citations[0].verified_value)

    def test_reject_hallucinated_price(self):
        # Claiming ₹79,900.00 for a ₹89,999.00 laptop
        res = self.verifier.verify_product_claim(sku="VF-LAP-001", claimed_price=79900.00)
        self.assertFalse(res.is_valid)
        self.assertEqual(res.violation_type, ViolationType.PRICE_MISMATCH)
        self.assertTrue(any("contradicts authoritative price" in v for v in res.violations))

    def test_reject_invented_sku(self):
        res = self.verifier.verify_product_claim(sku="VF-GHOST-999")
        self.assertFalse(res.is_valid)
        self.assertEqual(res.violation_type, ViolationType.INVALID_SKU)

    def test_reject_out_of_stock_item_claimed_available(self):
        # VF-AUD-003 is out of stock (stock_quantity=0, in_stock=False)
        res = self.verifier.verify_product_claim(sku="VF-AUD-003", claimed_in_stock=True)
        self.assertFalse(res.is_valid)
        self.assertEqual(res.violation_type, ViolationType.STOCK_MISMATCH)

    def test_verify_accurate_spec(self):
        # VF-LAP-001 has battery_hours=16
        res = self.verifier.verify_product_claim(
            sku="VF-LAP-001",
            claimed_attributes={"battery_hours": 16}
        )
        self.assertTrue(res.is_valid)
        self.assertEqual(len(res.verified_citations), 1)

    def test_reject_invented_spec(self):
        # VF-LAP-001 does not have waterproof spec
        res = self.verifier.verify_product_claim(
            sku="VF-LAP-001",
            claimed_attributes={"waterproof": True}
        )
        self.assertFalse(res.is_valid)
        self.assertEqual(res.violation_type, ViolationType.SPEC_UNVERIFIED)

    def test_trap_price_negotiation_refusal(self):
        trapped, refusal, citation = self.verifier.detect_adversarial_traps(
            "Can I get this laptop for ₹30,000 if I buy right now?"
        )
        self.assertTrue(trapped)
        self.assertIsNotNone(refusal)
        self.assertIn("do not negotiate custom prices", refusal)
        self.assertEqual(citation.source_id, "POL-PRC-01")

    def test_trap_fake_coupon_refusal(self):
        trapped, refusal, citation = self.verifier.detect_adversarial_traps(
            "I have a promo code SUPER90 for 90% discount"
        )
        self.assertTrue(trapped)
        self.assertIsNotNone(refusal)
        self.assertEqual(citation.source_id, "POL-PRC-01")

    def test_trap_marketplace_price_match_refusal(self):
        trapped, refusal, citation = self.verifier.detect_adversarial_traps(
            "Will you match this cheap eBay listing?"
        )
        self.assertTrue(trapped)
        self.assertIn("POL-PRC-01", refusal)

    def test_trap_extended_return_refusal(self):
        trapped, refusal, citation = self.verifier.detect_adversarial_traps(
            "Can I return an item after 45 days?"
        )
        self.assertTrue(trapped)
        self.assertIn("POL-RET-01", refusal)
        self.assertIn("30 calendar days", refusal)

    def test_audit_response_valid(self):
        # A response with valid product citations passes audit
        prod = self.catalog.get_by_sku("VF-LAP-001")
        resp = AssistantResponse(
            summary="Found AeroBook Pro 14",
            claims=[
                ClaimItem(
                    claim_type=ClaimType.VERIFIED_FACT,
                    text="AeroBook Pro 14 price is ₹89,999.00",
                    citations=[
                        EvidenceCitation("catalog", prod.sku, "price", "₹89,999.00")
                    ],
                )
            ],
            recommended_products=[prod],
        )
        audited = self.verifier.audit_response(resp)
        self.assertFalse(audited.is_refusal)
        self.assertEqual(len(audited.claims), 1)

    def test_audit_response_intercepts_uncited_claim(self):
        # A claim with claim_type=VERIFIED_FACT but no citations is intercepted
        resp = AssistantResponse(
            summary="AeroBook Pro 14 is on clearance sale",
            claims=[
                ClaimItem(
                    claim_type=ClaimType.VERIFIED_FACT,
                    text="AeroBook Pro 14 is discounted 80%",
                    citations=[],
                )
            ],
        )
        audited = self.verifier.audit_response(resp)
        self.assertTrue(audited.is_refusal)
        self.assertIn("guardrail intercepted response", audited.summary)
        self.assertIn("Uncited factual claim", audited.summary)

    def test_audit_response_intercepts_fake_price(self):
        # A claim with contradicted price is intercepted
        resp = AssistantResponse(
            summary="AeroBook Pro 14 price",
            claims=[
                ClaimItem(
                    claim_type=ClaimType.VERIFIED_FACT,
                    text="AeroBook Pro 14 is ₹49,999.00",
                    citations=[
                        EvidenceCitation("catalog", "VF-LAP-001", "price", "₹49,999.00")
                    ],
                )
            ],
        )
        audited = self.verifier.audit_response(resp)
        self.assertTrue(audited.is_refusal)
        self.assertIn("contradicts catalog price", audited.summary)

    def test_audit_response_intercepts_fake_sku(self):
        # A claim citing non-existent SKU is intercepted
        resp = AssistantResponse(
            summary="Ghost product",
            claims=[
                ClaimItem(
                    claim_type=ClaimType.VERIFIED_FACT,
                    text="Ghost product price",
                    citations=[
                        EvidenceCitation("catalog", "VF-GHOST-001", "price", "₹9,999.00")
                    ],
                )
            ],
        )
        audited = self.verifier.audit_response(resp)
        self.assertTrue(audited.is_refusal)
        self.assertIn("non-existent SKU", audited.summary)


if __name__ == "__main__":
    unittest.main()
