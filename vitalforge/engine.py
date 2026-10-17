"""
VitalForge R3 Core Orchestrator Engine.
Coordinates Dialogue State, Search, Policy Retrieval, and the Anti-Hallucination Guardrail.
Guarantees verified citations, proactive clarification, and zero ungrounded claims.
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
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
from vitalforge.retrieval.search import CatalogSearchEngine
from vitalforge.retrieval.policy_retriever import PolicyRetrievalEngine
from vitalforge.dialogue.parser import IntentParser, QueryIntent, ExtractedCriteria
from vitalforge.dialogue.state import DialogueSession
from vitalforge.guardrails.verifier import EvidenceVerifier


class VitalForgeEngine:
    """The central conversational shopping engine that doesn't lie."""

    def __init__(
        self,
        catalog_path: Optional[Union[str, Path]] = None,
        policy_path: Optional[Union[str, Path]] = None,
    ) -> None:
        base_dir = Path(__file__).resolve().parent.parent
        c_path = catalog_path or os.environ.get("VITALFORGE_CATALOG_PATH") or (base_dir / "data" / "sample_catalog.json")
        p_path = policy_path or os.environ.get("VITALFORGE_POLICY_PATH") or (base_dir / "data" / "sample_policies.json")

        self.catalog_repo = CatalogRepository.load_from_json(c_path)
        self.policy_repo = PolicyRepository.load_from_json(p_path)

        self.search_engine = CatalogSearchEngine(self.catalog_repo)
        self.policy_engine = PolicyRetrievalEngine(self.policy_repo)
        self.parser = IntentParser()
        self.verifier = EvidenceVerifier(self.catalog_repo, self.policy_repo)

    def create_session(self, session_id: Optional[str] = None) -> DialogueSession:
        return DialogueSession(session_id=session_id)

    def process_query(self, session: DialogueSession, query: str) -> AssistantResponse:
        """Process a single conversation turn and return a verified, audited response."""
        clean_query = query.strip()
        if not clean_query:
            return self.verifier.build_clarification_response(
                "How can I assist your shopping today? Please ask about a product or store policy.",
                constraints=session.get_summary_of_constraints(),
            )

        # 1. Adversarial Trap Interception (Price traps, fake coupons, invalid policy claims)
        trapped, trap_refusal, citation = self.verifier.detect_adversarial_traps(clean_query)
        if trapped:
            resp = self.verifier.build_refusal_response(
                reason=trap_refusal or "Request violates store policy.",
                citation=citation,
                constraints=session.get_summary_of_constraints(),
            )
            session.record_turn_response(resp.summary)
            return resp

        # 2. Extract Intent and Entities
        criteria = self.parser.parse(clean_query)

        # 3. Handle Ambiguous Queries proactively
        if criteria.intent == QueryIntent.CLARIFY_AMBIGUOUS:
            resp = self.verifier.build_clarification_response(
                prompt=criteria.clarification_prompt or "Could you clarify what you're looking for?",
                constraints=session.get_summary_of_constraints(),
            )
            session.record_turn_response(resp.summary)
            return resp

        # 4. Update Dialogue State
        state = session.process_turn(clean_query, criteria)
        active_constraints = session.get_summary_of_constraints()

        # 5. Dispatch Intent
        if criteria.intent == QueryIntent.RESET:
            resp = AssistantResponse(
                summary="I have cleared all your previous search constraints and filters. What would you like to explore now?",
                claims=[
                    ClaimItem(
                        claim_type=ClaimType.ASSUMPTION,
                        text="Search filters and session history reset.",
                    )
                ],
                applied_constraints={},
            )
            session.record_turn_response(resp.summary)
            return resp

        if criteria.intent == QueryIntent.POLICY_QUERY:
            raw_resp = self._handle_policy_query(session, clean_query, active_constraints)
        elif criteria.intent == QueryIntent.COMPARE:
            raw_resp = self._handle_comparison(session, criteria, active_constraints)
        else:
            # Default: Product Search & Recommendation
            raw_resp = self._handle_search(session, clean_query, criteria, active_constraints)

        # 6. Anti-Hallucination Guardrail Audit
        audited_resp = self.verifier.audit_response(raw_resp)
        session.record_turn_response(audited_resp.summary)
        return audited_resp

    def _handle_policy_query(
        self, session: DialogueSession, query: str, active_constraints: Dict[str, Any]
    ) -> AssistantResponse:
        """Handle store policy questions with clause-level citations."""
        policy_res = self.policy_engine.search_policies(query)

        if policy_res.is_unsupported_request:
            resp = self.verifier.build_refusal_response(
                reason=policy_res.refusal_reason or "This request is not supported under our store policies.",
                citation=policy_res.citations[0] if policy_res.citations else None,
                constraints=active_constraints,
            )
            session.record_turn_response(resp.summary)
            return resp

        if not policy_res.matched_sections:
            refusal_text = (
                "I could not locate an official store policy addressing that specific question. "
                "To ensure accuracy, I will not speculate. Please contact customer support for guidance."
            )
            resp = self.verifier.build_refusal_response(
                reason=refusal_text,
                constraints=active_constraints,
            )
            session.record_turn_response(resp.summary)
            return resp

        top_section = policy_res.matched_sections[0]
        claims: List[ClaimItem] = []

        # Verified Policy Rules
        for r in policy_res.relevant_rules:
            claims.append(ClaimItem(
                claim_type=ClaimType.VERIFIED_FACT,
                text=r,
                citations=[EvidenceCitation(
                    source_type="policy",
                    source_id=top_section.section_id,
                    field_or_clause=top_section.title,
                    verified_value=r,
                )],
            ))

        summary = f"According to our {top_section.title} ({top_section.section_id}): {top_section.content}"
        resp = AssistantResponse(
            summary=summary,
            claims=claims,
            matched_policies=policy_res.matched_sections,
            applied_constraints=active_constraints,
        )
        session.record_turn_response(resp.summary)
        return resp

    def _handle_comparison(
        self, session: DialogueSession, criteria: ExtractedCriteria, active_constraints: Dict[str, Any]
    ) -> AssistantResponse:
        """Handle side-by-side product comparison with verified attributes."""
        skus = criteria.target_skus
        products_to_compare: List[Product] = []

        if len(skus) >= 2:
            for s in skus:
                prod = self.catalog_repo.get_by_sku(s)
                if prod:
                    products_to_compare.append(prod)
                else:
                    refusal = f"Cannot compare: SKU '{s}' does not exist in our catalog."
                    return self.verifier.build_refusal_response(refusal, constraints=active_constraints)
        else:
            # Fallback: search using current category constraints and compare top 2
            search_res = self.search_engine.search(
                categories=session.state.categories,
                max_price=session.state.max_price,
                limit=2,
            )
            products_to_compare = search_res.products

        if len(products_to_compare) < 2:
            return self.verifier.build_clarification_response(
                "Please specify at least two products (or product SKUs) that you would like to compare.",
                constraints=active_constraints,
            )

        p1, p2 = products_to_compare[0], products_to_compare[1]
        claims: List[ClaimItem] = []

        # Verified Fact 1
        claims.append(ClaimItem(
            claim_type=ClaimType.VERIFIED_FACT,
            text=f"{p1.name} ({p1.sku}) is priced at {format_inr(p1.price)} with {p1.stock_quantity} units available.",
            citations=[
                EvidenceCitation("catalog", p1.sku, "price", format_inr(p1.price)),
                EvidenceCitation("catalog", p1.sku, "stock_quantity", f"{p1.stock_quantity} units"),
            ],
        ))

        # Verified Fact 2
        claims.append(ClaimItem(
            claim_type=ClaimType.VERIFIED_FACT,
            text=f"{p2.name} ({p2.sku}) is priced at {format_inr(p2.price)} with {p2.stock_quantity} units available.",
            citations=[
                EvidenceCitation("catalog", p2.sku, "price", format_inr(p2.price)),
                EvidenceCitation("catalog", p2.sku, "stock_quantity", f"{p2.stock_quantity} units"),
            ],
        ))

        # Recommendation based on verified attributes
        recommendation_text = (
            f"If your priority is lower cost, {p1.name if p1.price < p2.price else p2.name} offers a more economical option. "
            f"Review the verified specifications above to match your specific performance needs."
        )
        claims.append(ClaimItem(
            claim_type=ClaimType.RECOMMENDATION,
            text=recommendation_text,
            citations=[],
        ))

        summary = f"Comparison between {p1.name} ({p1.sku}) and {p2.name} ({p2.sku}):"
        resp = AssistantResponse(
            summary=summary,
            claims=claims,
            recommended_products=[p1, p2],
            applied_constraints=active_constraints,
        )
        session.record_turn_response(resp.summary)
        return resp

    def _handle_search(
        self,
        session: DialogueSession,
        query: str,
        criteria: ExtractedCriteria,
        active_constraints: Dict[str, Any],
    ) -> AssistantResponse:
        """Handle product search and recommendation applying cumulative constraints."""
        # If this turn was purely to relax budget or filters, don't bias query matching with filter words
        search_q: Optional[str] = query
        if criteria.clear_price_bounds and not criteria.categories and not criteria.brands and not criteria.target_skus:
            search_q = None

        search_res = self.search_engine.search(
            query=search_q,
            categories=session.state.categories,
            min_price=session.state.min_price,
            max_price=session.state.max_price,
            brands=session.state.brand_preferences,
            required_attributes=session.state.required_attributes,
            target_skus=session.state.target_skus,
            limit=5,
        )

        # If zero items match, emit clear diagnostic refusal
        if not search_res.products:
            diag_reason = search_res.diagnostic or "No products in our catalog match all of your active constraints."
            resp = self.verifier.build_refusal_response(
                reason=diag_reason,
                constraints=active_constraints,
            )
            session.record_turn_response(resp.summary)
            return resp

        claims: List[ClaimItem] = []
        for prod in search_res.products:
            prod_citations = list(c for c in search_res.citations if c.source_id == prod.sku)
            top_attributes = list(prod.attributes.items())[:3]
            spec_desc = ", ".join(f"{k}: {v}" for k, v in top_attributes)

            # Ensure all stated attributes have explicit citations
            for attr_k, attr_v in top_attributes:
                already_cited = any(c.field_or_clause == f"attributes.{attr_k}" for c in prod_citations)
                if not already_cited:
                    prod_citations.append(EvidenceCitation(
                        source_type="catalog",
                        source_id=prod.sku,
                        field_or_clause=f"attributes.{attr_k}",
                        verified_value=str(attr_v),
                    ))

            fact_text = f"{prod.name} ({prod.sku}) by {prod.brand}: {format_inr(prod.price)}. [{spec_desc}]."
            claims.append(ClaimItem(
                claim_type=ClaimType.VERIFIED_FACT,
                text=fact_text,
                citations=prod_citations,
            ))

            # Recommendation Claim
            rec_text = f"Recommended because it matches your criteria in {prod.category} within your specified parameters."
            claims.append(ClaimItem(
                claim_type=ClaimType.RECOMMENDATION,
                text=rec_text,
                citations=[],
            ))

        item_names = [f"{p.name} ({format_inr(p.price)})" for p in search_res.products]
        summary = f"Found {len(search_res.products)} verified options matching your preferences: {', '.join(item_names)}."

        resp = AssistantResponse(
            summary=summary,
            claims=claims,
            recommended_products=search_res.products,
            applied_constraints=active_constraints,
        )
        session.record_turn_response(resp.summary)
        return resp
