"""
VitalForge Core Schemas
Strongly typed data contracts for verified products, policies, citations, and conversation state.
"""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Dict, List, Optional


class ClaimType(str, Enum):
    """Categorisation of claims to separate verified ground truths from subjective output."""
    VERIFIED_FACT = "VERIFIED_FACT"        # Backed by direct catalog or policy evidence
    RECOMMENDATION = "RECOMMENDATION"      # Logical suggestion based on verified facts
    ASSUMPTION = "ASSUMPTION"              # Stated premise or default user context
    REFUSAL = "REFUSAL"                    # Explicit refusal to fabricate unsupported information
    CLARIFICATION = "CLARIFICATION"        # Question prompting user to narrow ambiguity


@dataclass
class EvidenceCitation:
    """Traceable citation linking a factual assertion directly to source data."""
    source_type: str             # "catalog" or "policy"
    source_id: str               # e.g., SKU "VF-LAP-001" or section "POL-RET-01"
    field_or_clause: str         # e.g., "price", "stock_quantity", "return_window_days"
    verified_value: str          # e.g., "₹89,999.00", "14 units in stock", "30 days"

    def to_citation_str(self) -> str:
        return f"[{self.source_type.upper()}:{self.source_id}#{self.field_or_clause} -> {self.verified_value}]"


@dataclass
class Product:
    """Authoritative product catalog entity."""
    sku: str
    name: str
    category: str
    price: float
    currency: str = "INR"
    in_stock: bool = True
    stock_quantity: int = 0
    brand: str = ""
    description: str = ""
    attributes: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    policy_reference: Optional[str] = None

    def __post_init__(self):
        if not self.sku or not isinstance(self.sku, str):
            raise ValueError("Product SKU must be a non-empty string.")
        if self.price < 0:
            raise ValueError(f"Product price cannot be negative: {self.price}")
        if self.stock_quantity < 0:
            raise ValueError(f"Stock quantity cannot be negative: {self.stock_quantity}")
        if self.stock_quantity == 0:
            self.in_stock = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PolicySection:
    """Authoritative store policy clause."""
    section_id: str
    title: str
    category: str
    content: str
    rules: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.section_id or not isinstance(self.section_id, str):
            raise ValueError("Policy section_id must be a non-empty string.")
        if not self.content.strip():
            raise ValueError("Policy content cannot be empty.")

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ConstraintState:
    """
    Tracks and accumulates customer criteria across multi-turn sessions.
    Prevents context amnesia and constraint dropping.
    """
    categories: List[str] = field(default_factory=list)
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    in_stock_only: bool = True
    brand_preferences: List[str] = field(default_factory=list)
    required_attributes: Dict[str, Any] = field(default_factory=dict)
    excluded_skus: List[str] = field(default_factory=list)
    target_skus: List[str] = field(default_factory=list)
    intent: str = "search"  # search, compare, policy_query, clarify, out_of_scope
    raw_query_history: List[str] = field(default_factory=list)

    def reset(self) -> None:
        """Clear all active constraints."""
        self.categories.clear()
        self.min_price = None
        self.max_price = None
        self.in_stock_only = True
        self.brand_preferences.clear()
        self.required_attributes.clear()
        self.excluded_skus.clear()
        self.target_skus.clear()
        self.intent = "search"
        self.raw_query_history.clear()

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ClaimItem:
    """Individual assertion with classification and citations."""
    claim_type: ClaimType
    text: str
    citations: List[EvidenceCitation] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_type": self.claim_type.value,
            "text": self.text,
            "citations": [asdict(c) for c in self.citations]
        }


@dataclass
class AssistantResponse:
    """Structured, verified response emitted to customer or UI."""
    summary: str
    claims: List[ClaimItem] = field(default_factory=list)
    recommended_products: List[Product] = field(default_factory=list)
    matched_policies: List[PolicySection] = field(default_factory=list)
    is_refusal: bool = False
    refusal_reason: Optional[str] = None
    requires_clarification: bool = False
    clarification_prompt: Optional[str] = None
    applied_constraints: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "summary": self.summary,
            "claims": [c.to_dict() for c in self.claims],
            "recommended_products": [p.to_dict() for p in self.recommended_products],
            "matched_policies": [p.to_dict() for p in self.matched_policies],
            "is_refusal": self.is_refusal,
            "refusal_reason": self.refusal_reason,
            "requires_clarification": self.requires_clarification,
            "clarification_prompt": self.clarification_prompt,
            "applied_constraints": self.applied_constraints,
        }
