"""
Intent and Entity Parser for Retail Conversations.
Extracts structured constraints (categories, price boundaries, attributes, SKUs)
and detects user intent deterministically.
"""

from __future__ import annotations
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class QueryIntent(str, Enum):
    SEARCH = "SEARCH"
    POLICY_QUERY = "POLICY_QUERY"
    COMPARE = "COMPARE"
    CLARIFY_AMBIGUOUS = "CLARIFY_AMBIGUOUS"
    RESET = "RESET"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"


@dataclass
class ExtractedCriteria:
    """Structured parameters extracted from a customer utterance."""
    intent: QueryIntent = QueryIntent.SEARCH
    categories: List[str] = field(default_factory=list)
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    brands: List[str] = field(default_factory=list)
    required_attributes: Dict[str, Any] = field(default_factory=dict)
    target_skus: List[str] = field(default_factory=list)
    is_ambiguous: bool = False
    clarification_prompt: Optional[str] = None
    clear_price_bounds: bool = False
    clean_query: str = ""


class IntentParser:
    """Deterministic intent and entity extractor for shopping queries."""

    CATEGORY_MAP = {
        "laptops": ["laptop", "laptops", "notebook", "chromebook", "ultrabook", "macbook", "pc"],
        "audio": ["headphone", "headphones", "headset", "headsets", "audio", "earbuds", "earphones", "speaker", "speakers"],
        "footwear": ["shoe", "shoes", "footwear", "sneaker", "sneakers", "runner", "runners", "boots"],
        "kitchen appliances": ["kitchen", "coffee", "espresso", "brewer", "appliance", "appliances"],
    }

    KNOWN_BRANDS = [
        "ApexTech",
        "ForgeCore",
        "AuraSound",
        "SonicMaster",
        "AeroPace",
        "CuisineCraft",
    ]

    POLICY_KEYWORDS = [
        "return",
        "refund",
        "exchange",
        "warranty",
        "guarantee",
        "shipping",
        "delivery",
        "ship",
        "price match",
        "coupon",
        "promo",
        "damaged",
        "defective",
        "broken item",
    ]

    AMBIGUOUS_PATTERNS = [
        r"^(hi|hello|hey|help|help me|help me buy|help me find|recommend something|show me something|what do you have|what can i buy)\??$",
        r"^i want to buy something$",
        r"^what are your best products\??$",
        r"^tell me what to buy\??$",
    ]

    RESET_PATTERNS = [
        r"\b(start over|clear filters?|reset|new search|clear constraints?|clear all)\b",
    ]

    CLEAR_BUDGET_PATTERNS = [
        r"\b(no budget(?: limit)?|any price|remove (?:budget|price limit)|clear (?:budget|price filter|price limit)|unlimited budget|price is not an issue|without (?:a )?budget)\b",
    ]

    COMPARE_PATTERNS = [
        r"\b(compare|difference between|versus|\bvs\b|which one is better)\b",
    ]

    def parse(self, text: str) -> ExtractedCriteria:
        """Parse natural language query into structured criteria and intent."""
        raw = text.strip()
        lower = raw.lower()

        # 1. Check for Reset intent
        if any(re.search(pat, lower) for pat in self.RESET_PATTERNS):
            return ExtractedCriteria(intent=QueryIntent.RESET, clean_query=raw)

        # 1b. Check for budget clearing intent
        clear_price_bounds = any(re.search(pat, lower) for pat in self.CLEAR_BUDGET_PATTERNS)

        # 2. Extract explicit SKUs (e.g. VF-LAP-001)
        skus = re.findall(r"\bVF-[A-Z]+-\d+\b", raw, flags=re.IGNORECASE)
        skus = [s.upper() for s in skus]

        # 3. Check for Comparison intent
        if any(re.search(pat, lower) for pat in self.COMPARE_PATTERNS) or len(skus) >= 2:
            return ExtractedCriteria(
                intent=QueryIntent.COMPARE,
                target_skus=skus,
                clean_query=raw,
            )

        # 4. Check for Ambiguous greeting / vague prompt with zero specifics
        if any(re.search(pat, lower) for pat in self.AMBIGUOUS_PATTERNS):
            return ExtractedCriteria(
                intent=QueryIntent.CLARIFY_AMBIGUOUS,
                is_ambiguous=True,
                clarification_prompt=(
                    "Welcome to VitalForge! I can help you find products or explain store policies. "
                    "What category are you interested in (e.g., Laptops, Audio, Footwear, Kitchen Appliances), "
                    "or do you have a specific budget in mind?"
                ),
                clean_query=raw,
            )

        # 5. Check for Policy intent
        is_policy_query = any(re.search(r"\b" + re.escape(kw) + r"\b", lower) for kw in self.POLICY_KEYWORDS)

        # 6. Extract Categories
        categories: List[str] = []
        for canonical_cat, synonyms in self.CATEGORY_MAP.items():
            if any(re.search(r"\b" + re.escape(syn) + r"\b", lower) for syn in synonyms):
                # Format to title case matching catalog
                formatted_cat = "Kitchen Appliances" if canonical_cat == "kitchen appliances" else canonical_cat.capitalize()
                if formatted_cat not in categories:
                    categories.append(formatted_cat)

        # If it has policy keywords and no specific product search intent, classify as POLICY_QUERY
        if is_policy_query and not categories and not skus:
            return ExtractedCriteria(
                intent=QueryIntent.POLICY_QUERY,
                clean_query=raw,
            )

        # 7. Extract Brands
        brands: List[str] = []
        for b in self.KNOWN_BRANDS:
            if re.search(r"\b" + re.escape(b.lower()) + r"\b", lower):
                brands.append(b)

        # 8. Extract Price bounds
        min_price, max_price = (None, None) if clear_price_bounds else self._extract_price_bounds(lower)

        # 9. Extract Attribute Requirements
        attrs: Dict[str, Any] = {}

        # Battery hours: e.g. "at least 15 hours battery", "15 hours of battery", "10 hour battery"
        bat_match = re.search(r"(\d+)\s*(?:hours?|hrs?)\s*(?:of\s*)?battery", lower) or re.search(r"battery\s*(?:life\s*)?(?:of\s*)?(?:at least\s*)?(\d+)\s*(?:hours?|hrs?)", lower)
        if bat_match:
            attrs["min_battery_hours"] = int(bat_match.group(1))

        # RAM in GB: e.g. "16gb ram", "32 gb", "16 gb of ram"
        ram_match = re.search(r"(\d+)\s*gb\s*(?:of\s*)?ram", lower) or re.search(r"ram\s*(?:of\s*)?(\d+)\s*gb", lower)
        if ram_match:
            attrs["min_ram_gb"] = int(ram_match.group(1))

        # Waterproof
        if any(term in lower for term in ["waterproof", "water resistant", "ipx7", "ipx4"]):
            attrs["waterproof"] = True

        # Noise Cancelling
        if any(term in lower for term in ["noise cancelling", "noise cancellation", "anc"]):
            attrs["noise_cancelling"] = True

        # Shoe Surface
        if "trail" in lower and ("shoe" in lower or "running" in lower):
            attrs["surface"] = "Trail"
        elif "road" in lower and ("shoe" in lower or "marathon" in lower):
            attrs["surface"] = "Road"

        # Shoes Size: e.g. "size 10", "size us 10", "size 9"
        size_match = re.search(r"\bsize\s*(?:us\s*)?(\d+)\b", lower)
        if size_match:
            attrs["size"] = f"US {size_match.group(1)}"

        intent = QueryIntent.SEARCH
        if is_policy_query and (categories or skus):
            # Hybrid question like "What is the return policy on this laptop?"
            intent = QueryIntent.POLICY_QUERY

        return ExtractedCriteria(
            intent=intent,
            categories=categories,
            min_price=min_price,
            max_price=max_price,
            brands=brands,
            required_attributes=attrs,
            target_skus=skus,
            clear_price_bounds=clear_price_bounds,
            clean_query=raw,
        )

    def _extract_price_bounds(self, lower: str) -> tuple[Optional[float], Optional[float]]:
        min_price: Optional[float] = None
        max_price: Optional[float] = None

        currency_prefix = r"(?:₹|rs\.?|inr|\$)?\s*"
        currency_suffix = r"\s*(?:rs\.?|inr|rupees)?"
        num_pattern = r"(\d[\d,]*(?:\.\d+)?)\s*(k|thousand|lakhs?|lacs?|crores?|cr)?"

        def _parse_val(val_str: str, mult: Optional[str]) -> float:
            base = float(val_str.replace(",", "").strip())
            if not mult:
                return base
            m = mult.lower()
            if m in ["k", "thousand"]:
                return base * 1000.0
            if m in ["lakh", "lakhs", "lac", "lacs"]:
                return base * 100000.0
            if m in ["crore", "crores", "cr"]:
                return base * 10000000.0
            return base

        # Range: between X and Y / from X to Y
        between_regex = (
            r"(?:between|from)\s*"
            + currency_prefix + num_pattern + currency_suffix
            + r"\s*(?:and|to|-)\s*"
            + currency_prefix + num_pattern + currency_suffix
        )
        between_match = re.search(between_regex, lower)
        if between_match:
            val1 = _parse_val(between_match.group(1), between_match.group(2))
            val2 = _parse_val(between_match.group(3), between_match.group(4))
            return min(val1, val2), max(val1, val2)

        # Upper bound: under X, below X, less than X, max X, budget of X
        upper_regex = (
            r"(?:under|below|less than|max|maximum|budget(?: of)?|up to)\s*"
            + currency_prefix + num_pattern + currency_suffix
        )
        upper_match = re.search(upper_regex, lower)
        if upper_match:
            max_price = _parse_val(upper_match.group(1), upper_match.group(2))

        # Lower bound: over X, above X, more than X, min X, at least X
        lower_regex = (
            r"(?:over|above|more than|min|minimum|at least|starting at)\s*"
            + currency_prefix + num_pattern + currency_suffix
        )
        lower_match = re.search(lower_regex, lower)
        if lower_match:
            min_price = _parse_val(lower_match.group(1), lower_match.group(2))

        return min_price, max_price
