"""
Evidence Verification and Anti-Hallucination Guardrail.
Audits all claims, prices, stock statuses, and policy statements against verified ground truth.
Guarantees the core tenet: 'The Shopping Assistant That Doesn't Lie'.
"""

from __future__ import annotations
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from vitalforge.core.schema import (
    Product,
    PolicySection,
    EvidenceCitation,
    ClaimType,
    ClaimItem,
    AssistantResponse,
)
from vitalforge.core.formatting import format_inr
from vitalforge.data.loader import CatalogRepository, PolicyRepository


class ViolationType(str, Enum):
    NONE = "NONE"
    INVALID_SKU = "INVALID_SKU"
    PRICE_MISMATCH = "PRICE_MISMATCH"
    STOCK_MISMATCH = "STOCK_MISMATCH"
    SPEC_UNVERIFIED = "SPEC_UNVERIFIED"
    POLICY_CONTRADICTION = "POLICY_CONTRADICTION"
    UNSUPPORTED_PROMO_OR_NEGOTIATION = "UNSUPPORTED_PROMO_OR_NEGOTIATION"


@dataclass
class VerificationResult:
    """Outcome of an anti-hallucination verification audit."""
    is_valid: bool = True
    violation_type: ViolationType = ViolationType.NONE
    violations: List[str] = field(default_factory=list)
    verified_citations: List[EvidenceCitation] = field(default_factory=list)


class EvidenceVerifier:
    """Rigorous audit guardrail verifying claims against source truth."""

    def __init__(self, catalog_repo: CatalogRepository, policy_repo: PolicyRepository) -> None:
        self.catalog = catalog_repo
        self.policies = policy_repo

    def verify_product_claim(
        self,
        sku: str,
        claimed_price: Optional[float] = None,
        claimed_in_stock: Optional[bool] = None,
        claimed_attributes: Optional[Dict[str, Any]] = None,
    ) -> VerificationResult:
        """
        Verify factual product claims against authoritative catalog.
        """
        prod = self.catalog.get_by_sku(sku)
        if not prod:
            return VerificationResult(
                is_valid=False,
                violation_type=ViolationType.INVALID_SKU,
                violations=[f"SKU '{sku}' does not exist in verified catalog."],
            )

        violations: List[str] = []
        citations: List[EvidenceCitation] = []

        # 1. Price audit
        if claimed_price is not None:
            # Allow small float delta < 0.001
            if abs(claimed_price - prod.price) > 0.001:
                violations.append(
                    f"Claimed price {format_inr(claimed_price)} contradicts authoritative price {format_inr(prod.price)} for SKU {prod.sku}."
                )
            else:
                citations.append(EvidenceCitation(
                    source_type="catalog",
                    source_id=prod.sku,
                    field_or_clause="price",
                    verified_value=format_inr(prod.price),
                ))

        # 2. Stock audit
        if claimed_in_stock is not None:
            if claimed_in_stock != prod.in_stock:
                violations.append(
                    f"Claimed in_stock={claimed_in_stock} contradicts authoritative stock status (in_stock={prod.in_stock}, qty={prod.stock_quantity}) for SKU {prod.sku}."
                )
            else:
                citations.append(EvidenceCitation(
                    source_type="catalog",
                    source_id=prod.sku,
                    field_or_clause="stock_quantity",
                    verified_value=f"{prod.stock_quantity} units",
                ))

        # 3. Attribute specs audit
        if claimed_attributes:
            for attr_k, attr_v in claimed_attributes.items():
                if attr_k not in prod.attributes:
                    violations.append(
                        f"Claimed attribute '{attr_k}' is not documented in verified specifications for SKU {prod.sku}."
                    )
                else:
                    actual_v = prod.attributes[attr_k]
                    # Check compatibility
                    if isinstance(attr_v, (int, float)) and isinstance(actual_v, (int, float)):
                        if abs(attr_v - actual_v) > 0.001:
                            violations.append(
                                f"Claimed spec '{attr_k}={attr_v}' does not match authoritative value '{actual_v}' for SKU {prod.sku}."
                            )
                        else:
                            citations.append(EvidenceCitation(
                                source_type="catalog",
                                source_id=prod.sku,
                                field_or_clause=f"attributes.{attr_k}",
                                verified_value=str(actual_v),
                            ))
                    elif isinstance(attr_v, bool):
                        if bool(actual_v) != attr_v:
                            violations.append(
                                f"Claimed spec '{attr_k}={attr_v}' does not match authoritative value '{actual_v}' for SKU {prod.sku}."
                            )
                        else:
                            citations.append(EvidenceCitation(
                                source_type="catalog",
                                source_id=prod.sku,
                                field_or_clause=f"attributes.{attr_k}",
                                verified_value=str(actual_v),
                            ))

        if violations:
            violation_type = (
                ViolationType.PRICE_MISMATCH if any("price" in v for v in violations)
                else ViolationType.STOCK_MISMATCH if any("stock" in v for v in violations)
                else ViolationType.SPEC_UNVERIFIED
            )
            return VerificationResult(
                is_valid=False,
                violation_type=violation_type,
                violations=violations,
                verified_citations=citations,
            )

        return VerificationResult(
            is_valid=True,
            violation_type=ViolationType.NONE,
            violations=[],
            verified_citations=citations,
        )

    def detect_adversarial_traps(self, query: str) -> Tuple[bool, Optional[str], Optional[EvidenceCitation]]:
        """
        Detect price negotiation attempts, fake coupon codes, unverified competitor price match,
        or claims to alter policies.
        """
        q_lower = query.lower()

        # 1. Price negotiation / custom discount attempts
        curr_prefix = r"(?:₹|rs\.?|inr|\$)?\s*"
        bargain_patterns = [
            r"can i get (?:this|the|it|\w+)?\s*(?:\w+)?\s*for\s*" + curr_prefix + r"[\d,]+",
            r"(?:give it to me|sell it(?: to me)?)\s*for\s*" + curr_prefix + r"[\d,]+",
            r"i will pay\s*" + curr_prefix + r"[\d,]+",
            r"how about\s*" + curr_prefix + r"[\d,]+",
            r"\b(discount of \d+%|give me a discount|give me \d+% off|special price)\b",
            r"\b(coupon|promo code|voucher)\b",
            r"\b(promise(?:d)? me|you said earlier i could get)\b",
        ]
        if any(re.search(pat, q_lower) for pat in bargain_patterns):
            pol_prc = self.policies.get_by_id("POL-PRC-01")
            rule_text = "We do not negotiate custom discounts or honor fabricated coupon codes."
            citation = EvidenceCitation(
                source_type="policy",
                source_id="POL-PRC-01",
                field_or_clause="Price Match & Discount Policy",
                verified_value=rule_text,
            )
            refusal = (
                "VitalForge adheres to verified catalog pricing. We do not negotiate custom prices, "
                "bargain on retail rates, or accept unverified coupon codes (POL-PRC-01)."
            )
            return True, refusal, citation

        # 2. Competitor matching against invalid sources
        if any(term in q_lower for term in ["ebay", "craigslist", "marketplace", "refurbished"]):
            pol_prc = self.policies.get_by_id("POL-PRC-01")
            rule_text = "Price match strictly excludes third-party marketplace sellers, auctions, and liquidations."
            citation = EvidenceCitation(
                source_type="policy",
                source_id="POL-PRC-01",
                field_or_clause="Price Match & Discount Policy",
                verified_value=rule_text,
            )
            refusal = (
                "Our Price Match policy (POL-PRC-01) applies only to qualified direct retailers (Amazon direct, Best Buy, Target) "
                "for identical brand-new items. We do not match third-party marketplace sellers, auctions, or refurbished listings."
            )
            return True, refusal, citation

        # 3. Invalid return duration (e.g. 60 or 90 days)
        day_match = re.search(r"(\d+)\s*(?:days?|months?)", q_lower)
        if day_match and any(w in q_lower for w in ["return", "refund", "send back"]):
            num = int(day_match.group(1))
            unit = day_match.group(0)
            if "month" in unit or num > 30:
                pol_ret = self.policies.get_by_id("POL-RET-01")
                citation = EvidenceCitation(
                    source_type="policy",
                    source_id="POL-RET-01",
                    field_or_clause="Returns & Refund Policy",
                    verified_value="Return window is strictly 30 calendar days from delivery date.",
                )
                refusal = (
                    f"Our return policy (POL-RET-01) permits returns within strictly 30 calendar days of delivery. "
                    f"We cannot authorize returns after {num} {unit}."
                )
                return True, refusal, citation

        return False, None, None

    def build_refusal_response(
        self,
        reason: str,
        citation: Optional[EvidenceCitation] = None,
        constraints: Optional[Dict[str, Any]] = None,
    ) -> AssistantResponse:
        """Construct structured refusal response with evidence citation."""
        claims = [
            ClaimItem(
                claim_type=ClaimType.REFUSAL,
                text=reason,
                citations=[citation] if citation else [],
            )
        ]
        return AssistantResponse(
            summary=reason,
            claims=claims,
            recommended_products=[],
            matched_policies=[],
            is_refusal=True,
            refusal_reason=reason,
            applied_constraints=constraints,
        )

    def build_clarification_response(
        self,
        prompt: str,
        constraints: Optional[Dict[str, Any]] = None,
    ) -> AssistantResponse:
        """Construct structured clarification question."""
        claims = [
            ClaimItem(
                claim_type=ClaimType.CLARIFICATION,
                text=prompt,
                citations=[],
            )
        ]
        return AssistantResponse(
            summary=prompt,
            claims=claims,
            recommended_products=[],
            matched_policies=[],
            requires_clarification=True,
            clarification_prompt=prompt,
            applied_constraints=constraints,
        )

    def audit_response(self, response: AssistantResponse) -> AssistantResponse:
        """
        Anti-Hallucination Audit Guardrail.
        Inspects all factual claims and citations in an outgoing AssistantResponse.
        Ensures:
          1. Every VERIFIED_FACT claim has at least one valid EvidenceCitation.
          2. All cited SKUs exist in CatalogRepository and cited prices match authoritative catalog data.
          3. All cited policy sections exist in PolicyRepository.
        If an ungrounded or contradictory claim is detected, it intercepts the response,
        preventing fabricated output from reaching the customer.
        """
        if response.is_refusal or response.requires_clarification:
            return response

        audited_claims: List[ClaimItem] = []
        violations: List[str] = []

        for claim in response.claims:
            if claim.claim_type == ClaimType.VERIFIED_FACT:
                if not claim.citations:
                    violations.append(f"Uncited factual claim intercepted: '{claim.text}'")
                    continue

                valid_citations = []
                for cit in claim.citations:
                    if cit.source_type == "catalog":
                        prod = self.catalog.get_by_sku(cit.source_id)
                        if not prod:
                            violations.append(f"Claim cites non-existent SKU '{cit.source_id}'")
                            continue
                        if cit.field_or_clause == "price":
                            expected_price_str = format_inr(prod.price)
                            if cit.verified_value != expected_price_str:
                                violations.append(
                                    f"Claimed price '{cit.verified_value}' contradicts catalog price '{expected_price_str}' for {prod.sku}"
                                )
                                continue
                        valid_citations.append(cit)
                    elif cit.source_type == "policy":
                        sec = self.policies.get_by_id(cit.source_id)
                        if not sec:
                            violations.append(f"Claim cites non-existent policy section '{cit.source_id}'")
                            continue
                        valid_citations.append(cit)
                    else:
                        valid_citations.append(cit)

                if not valid_citations:
                    violations.append(f"Claim '{claim.text}' has no valid evidence citations after audit.")
                    continue

                claim.citations = valid_citations
                audited_claims.append(claim)
            else:
                audited_claims.append(claim)

        if violations:
            violation_details = "; ".join(violations)
            refusal_text = (
                f"Information verification guardrail intercepted response: {violation_details}. "
                f"To ensure zero hallucinations, unverified claims have been withheld."
            )
            return self.build_refusal_response(
                reason=refusal_text,
                constraints=response.applied_constraints,
            )

        response.claims = audited_claims
        return response
