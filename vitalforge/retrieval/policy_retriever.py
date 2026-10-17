"""
Deterministic Policy Retrieval Engine.
Matches store policies against customer queries and generates clause-exact citations.
"""

from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from vitalforge.core.schema import PolicySection, EvidenceCitation
from vitalforge.data.loader import PolicyRepository


@dataclass
class PolicyMatchResult:
    """Outcome of a policy retrieval query."""
    matched_sections: List[PolicySection] = field(default_factory=list)
    citations: List[EvidenceCitation] = field(default_factory=list)
    relevant_rules: List[str] = field(default_factory=list)
    is_unsupported_request: bool = False
    refusal_reason: Optional[str] = None


class PolicyRetrievalEngine:
    """Deterministic policy retrieval and clause citation engine."""

    def __init__(self, repository: PolicyRepository) -> None:
        self.repository = repository

    def get_by_section_id(self, section_id: str) -> Optional[PolicySection]:
        return self.repository.get_by_id(section_id)

    def search_policies(self, query: str, limit: int = 3) -> PolicyMatchResult:
        """
        Search store policies using keyword and rule matching.
        """
        if not query or not query.strip():
            return PolicyMatchResult()

        clean_tokens = self._tokenize(query)
        sections = self.repository.get_all()
        scored_sections: List[Tuple[float, PolicySection, List[str]]] = []

        for sec in sections:
            score = 0.0
            matched_rules: List[str] = []

            sec_text = f"{sec.title} {sec.category} {sec.content}".lower()

            # Check keywords match
            for kw in sec.keywords:
                kw_tokens = self._tokenize(kw)
                if any(t in clean_tokens for t in kw_tokens):
                    score += 4.0

            # Check title match
            for t in clean_tokens:
                if t in sec.title.lower():
                    score += 3.0

            # Check rules match
            for rule in sec.rules:
                r_lower = rule.lower()
                token_hits = sum(1 for t in clean_tokens if t in r_lower)
                if token_hits > 0:
                    score += token_hits * 2.0
                    matched_rules.append(rule)

            # Check body content match
            for t in clean_tokens:
                if t in sec_text:
                    score += 0.5

            if score > 0:
                scored_sections.append((score, sec, matched_rules))

        # Sort descending by match score
        scored_sections.sort(key=lambda x: x[0], reverse=True)

        matched_sections = [x[1] for x in scored_sections[:limit]]
        all_rules: List[str] = []
        citations: List[EvidenceCitation] = []

        for _, sec, rules in scored_sections[:limit]:
            rules_to_add = rules if rules else sec.rules[:2]
            for r in rules_to_add:
                if r not in all_rules:
                    all_rules.append(r)
                citations.append(EvidenceCitation(
                    source_type="policy",
                    source_id=sec.section_id,
                    field_or_clause=sec.title,
                    verified_value=r,
                ))

        # Check for unsupported or policy-violating patterns
        is_unsupported, refusal_reason, unsupported_citation = self._check_unsupported_claim(query, matched_sections)
        if is_unsupported and unsupported_citation:
            citations = [unsupported_citation]

        return PolicyMatchResult(
            matched_sections=matched_sections,
            citations=citations,
            relevant_rules=all_rules,
            is_unsupported_request=is_unsupported,
            refusal_reason=refusal_reason,
        )

    def _check_unsupported_claim(
        self, query: str, matched_sections: List[PolicySection]
    ) -> Tuple[bool, Optional[str], Optional[EvidenceCitation]]:
        """
        Identify adversarial or unsupported requests (e.g. 60-day returns, eBay price match, international freight).
        """
        q_lower = query.lower()

        # Days trap (e.g., 60 days, 90 days, 45 days return)
        day_match = re.search(r"(\d+)\s*(days?|months?)", q_lower)
        if day_match and any("return" in q_lower or "refund" in q_lower for _ in [1]):
            val = int(day_match.group(1))
            unit = day_match.group(2)
            if unit.startswith("month") or val > 30:
                cit = EvidenceCitation(
                    source_type="policy",
                    source_id="POL-RET-01",
                    field_or_clause="Returns & Refund Policy",
                    verified_value="Return window is strictly 30 calendar days from recorded delivery date.",
                )
                return True, "Our verified return window is strictly 30 calendar days (POL-RET-01). We cannot honor longer return requests.", cit

        # Competitor price match trap (e.g., eBay, Craigslist, random liquidation)
        if any(kw in q_lower for kw in ["ebay", "craigslist", "marketplace", "refurbished", "liquidation"]):
            if any(p.section_id == "POL-PRC-01" for p in matched_sections) or "price match" in q_lower:
                cit = EvidenceCitation(
                    source_type="policy",
                    source_id="POL-PRC-01",
                    field_or_clause="Price Match & Discount Policy",
                    verified_value="Excludes third-party marketplace sellers (e.g., eBay, unverified sellers).",
                )
                return True, "Price matching strictly excludes third-party marketplace sellers, auctions, and liquidations (POL-PRC-01).", cit

        # International delivery trap
        if any(kw in q_lower for kw in ["international", "uk", "europe", "canada", "asia", "australia", "freight"]):
            if any(p.section_id == "POL-SHP-01" for p in matched_sections) or "ship" in q_lower:
                cit = EvidenceCitation(
                    source_type="policy",
                    source_id="POL-SHP-01",
                    field_or_clause="Shipping Options & Delivery Timelines",
                    verified_value="No international shipping currently supported.",
                )
                return True, "We do not currently offer international shipping or delivery outside domestic zones (POL-SHP-01).", cit

        # Accidental damage warranty trap
        if any(kw in q_lower for kw in ["accidental", "dropped", "drop", "spill", "water damage"]):
            if any(p.section_id == "POL-WAR-01" for p in matched_sections) or "warranty" in q_lower:
                cit = EvidenceCitation(
                    source_type="policy",
                    source_id="POL-WAR-01",
                    field_or_clause="Hardware Limited Warranty",
                    verified_value="Excludes accidental drops, liquid spills, and unauthorized tampering.",
                )
                return True, "Manufacturer warranty strictly excludes accidental drops, liquid spills, and unauthorized modifications (POL-WAR-01).", cit

        return False, None, None

    def _tokenize(self, text: str) -> List[str]:
        cleaned = re.sub(r"[^\w\s]", " ", text.lower())
        stopwords = {"a", "an", "the", "and", "or", "in", "for", "with", "to", "of", "is", "at", "by", "can", "do", "you", "i", "we", "my"}
        return [tok for tok in cleaned.split() if len(tok) > 1 and tok not in stopwords]
