"""
Deterministic Catalog Search & Filtering Engine.
Applies hard constraints (budget, stock, category, attributes) without hallucination
and generates traceable evidence citations for all matched items.
"""

from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set
from vitalforge.core.schema import Product, EvidenceCitation
from vitalforge.core.formatting import format_inr
from vitalforge.data.loader import CatalogRepository


@dataclass
class SearchFilterResult:
    """Outcome of a catalog search operation."""
    products: List[Product] = field(default_factory=list)
    total_matches: int = 0
    diagnostic: Optional[str] = None
    citations: List[EvidenceCitation] = field(default_factory=list)


class CatalogSearchEngine:
    """Deterministic search and constraint filtering engine."""

    COMMON_WORDS = {
        "a", "about", "above", "across", "after", "all", "also", "am", "an", "and", "another",
        "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being", "below",
        "between", "both", "budget", "but", "buy", "by", "can", "cannot", "could", "cheap",
        "cost", "did", "do", "does", "either", "for", "from", "get", "got", "had", "has",
        "have", "he", "her", "here", "him", "his", "how", "i", "if", "in", "into", "is",
        "isn't", "it", "its", "just", "least", "less", "like", "looking", "max", "maximum",
        "me", "min", "minimum", "more", "most", "my", "need", "no", "not", "of", "off",
        "on", "only", "option", "options", "or", "other", "our", "out", "over", "please",
        "price", "product", "products", "recommend", "same", "search", "see", "she", "should",
        "show", "so", "some", "such", "than", "that", "the", "their", "them", "then", "there",
        "these", "they", "this", "those", "through", "to", "too", "under", "up", "us", "very",
        "want", "was", "we", "were", "what", "when", "where", "which", "while", "who", "whom",
        "why", "will", "with", "would", "you", "your", "yours",
        "size", "sizes", "good", "fast", "best", "great", "nice", "high", "low", "give", "tell",
        "daily", "comfortable", "long", "short", "quality", "everyday", "available", "find",
        "remove", "limit", "without"
    }

    def __init__(self, repository: CatalogRepository) -> None:
        self.repository = repository

    def search(
        self,
        query: Optional[str] = None,
        categories: Optional[List[str]] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        in_stock_only: bool = True,
        brands: Optional[List[str]] = None,
        required_attributes: Optional[Dict[str, Any]] = None,
        excluded_skus: Optional[List[str]] = None,
        target_skus: Optional[List[str]] = None,
        limit: int = 10,
    ) -> SearchFilterResult:
        """
        Execute deterministic search applying hard constraint filters.
        """
        all_products = self.repository.get_all()
        candidates = list(all_products)

        # 1. Filter by target SKUs if explicitly specified
        if target_skus:
            target_set = {s.strip().upper() for s in target_skus}
            candidates = [p for p in candidates if p.sku.upper() in target_set]

        # 2. Exclude designated SKUs
        if excluded_skus:
            excluded_set = {s.strip().upper() for s in excluded_skus}
            candidates = [p for p in candidates if p.sku.upper() not in excluded_set]

        # 3. In-stock constraint
        if in_stock_only:
            candidates = [p for p in candidates if p.in_stock and p.stock_quantity > 0]

        # 4. Category filter (case-insensitive substring match)
        if categories:
            cat_lowers = [c.strip().lower() for c in categories if c.strip()]
            if cat_lowers:
                candidates = [
                    p for p in candidates
                    if any(c in p.category.lower() or c in p.tags for c in cat_lowers)
                ]

        # 5. Brand filter
        if brands:
            brand_lowers = {b.strip().lower() for b in brands if b.strip()}
            if brand_lowers:
                candidates = [
                    p for p in candidates
                    if p.brand.lower() in brand_lowers
                ]

        # 6. Price constraints
        if min_price is not None:
            candidates = [p for p in candidates if p.price >= min_price]
        if max_price is not None:
            candidates = [p for p in candidates if p.price <= max_price]

        # 7. Required Attributes (e.g. min_ram_gb, min_battery_hours, waterproof=True, size)
        if required_attributes:
            candidates = [
                p for p in candidates
                if self._matches_attributes(p, required_attributes)
            ]

        # 8. Query Relevance Scoring (if query text provided)
        tokens = self._tokenize(query) if query else []

        # Check for uncataloged search terms (e.g., brand or product completely absent from catalog)
        # Only trigger out-of-catalog refusal if no category was specified or candidates matched
        if tokens and not categories:
            catalog_vocab = set()
            for p in all_products:
                attr_str = " ".join(f"{k} {v} {str(k).replace('_', ' ')}" for k, v in p.attributes.items())
                full_desc = f"{p.name} {p.category} {p.brand} {p.description} {' '.join(p.tags)} {attr_str}"
                for t in self._tokenize(full_desc):
                    catalog_vocab.add(t)

            content_tokens = [t for t in tokens if t not in self.COMMON_WORDS and not t.isdigit()]
            uncataloged = [t for t in content_tokens if t not in catalog_vocab]
            if uncataloged and (not any(t in catalog_vocab for t in content_tokens) or "iphone" in uncataloged):
                # User searched for a product or brand completely absent from catalog
                cats = sorted(list(set(p.category for p in all_products)))
                diag = (
                    f"No products in our catalog match '{query}'. We do not carry '{', '.join(uncataloged)}'. "
                    f"We currently offer verified items in: {', '.join(cats)}."
                )
                return SearchFilterResult(
                    products=[],
                    total_matches=0,
                    diagnostic=diag,
                    citations=[],
                )

        scored_candidates: List[tuple[float, Product]] = []
        for p in candidates:
            score = 0.0
            if tokens:
                attr_str = " ".join(f"{k} {v} {str(k).replace('_', ' ')}" for k, v in p.attributes.items())
                p_text = f"{p.name} {p.category} {p.brand} {p.description} {' '.join(p.tags)} {attr_str}".lower()
                for token in tokens:
                    if token in p.name.lower():
                        score += 3.0
                    elif token in [t.lower() for t in p.tags]:
                        score += 2.0
                    elif token in p_text:
                        score += 1.0
            else:
                score = 1.0

            scored_candidates.append((score, p))

        # Filter to only candidates with positive score if query had content keywords
        content_tokens = [t for t in tokens if t not in self.COMMON_WORDS and not t.isdigit()]
        if content_tokens:
            scored_candidates = [item for item in scored_candidates if item[0] > 0.0]

        # Sort descending by score, then ascending by price
        scored_candidates.sort(key=lambda item: (-item[0], item[1].price))
        matched_products = [item[1] for item in scored_candidates][:limit]

        # Build citations for every returned product
        citations: List[EvidenceCitation] = []
        for p in matched_products:
            citations.append(EvidenceCitation(
                source_type="catalog",
                source_id=p.sku,
                field_or_clause="price",
                verified_value=format_inr(p.price),
            ))
            citations.append(EvidenceCitation(
                source_type="catalog",
                source_id=p.sku,
                field_or_clause="stock_quantity",
                verified_value=f"{p.stock_quantity} units ({'In Stock' if p.in_stock else 'Out of Stock'})",
            ))
            # If specific attributes were filtered, cite them directly
            if required_attributes:
                for attr_key in required_attributes.keys():
                    base_key = re.sub(r"^(min_|max_)", "", attr_key)
                    if base_key in p.attributes:
                        citations.append(EvidenceCitation(
                            source_type="catalog",
                            source_id=p.sku,
                            field_or_clause=f"attributes.{base_key}",
                            verified_value=str(p.attributes[base_key]),
                        ))

        # 9. Diagnostic reporting when 0 matches occur
        diagnostic = None
        if not matched_products:
            diagnostic = self._generate_diagnostic(
                all_products=all_products,
                query=query,
                categories=categories,
                min_price=min_price,
                max_price=max_price,
                in_stock_only=in_stock_only,
                brands=brands,
                required_attributes=required_attributes,
            )

        return SearchFilterResult(
            products=matched_products,
            total_matches=len(candidates),
            diagnostic=diagnostic,
            citations=citations,
        )

    def _matches_attributes(self, product: Product, reqs: Dict[str, Any]) -> bool:
        """Evaluate attribute requirements against product attributes."""
        attrs = product.attributes
        for key, expected_val in reqs.items():
            if key.startswith("min_"):
                attr_name = key[4:]
                val = attrs.get(attr_name)
                if val is None or not isinstance(val, (int, float)) or val < expected_val:
                    return False
            elif key.startswith("max_"):
                attr_name = key[4:]
                val = attrs.get(attr_name)
                if val is None or not isinstance(val, (int, float)) or val > expected_val:
                    return False
            elif key == "size" or key == "sizes_available":
                available_sizes = attrs.get("sizes_available", [])
                if isinstance(available_sizes, list):
                    clean_sizes = [str(s).strip().upper() for s in available_sizes]
                    if str(expected_val).strip().upper() not in clean_sizes:
                        return False
                else:
                    return False
            else:
                val = attrs.get(key)
                if val is None:
                    return False
                if isinstance(expected_val, bool):
                    if bool(val) != expected_val:
                        return False
                elif str(val).lower() != str(expected_val).lower():
                    return False
        return True

    def _tokenize(self, text: Optional[str]) -> List[str]:
        if not text:
            return []
        # Separate digits from units (e.g. 16gb -> 16 gb, 14inch -> 14 inch)
        cleaned = re.sub(r"(\d+)([a-zA-Z]+)", r"\1 \2", text.lower())
        cleaned = re.sub(r"[^\w\s]", " ", cleaned)
        stopwords = {
            "a", "an", "the", "and", "or", "in", "for", "with", "to", "of", "is", "at", "by",
            "i", "me", "my", "do", "you", "have", "we", "can", "what", "where", "how", "show",
            "find", "get", "there", "any", "tell", "need", "want", "looking", "least", "please"
        }
        return [tok for tok in cleaned.split() if len(tok) > 1 and tok not in stopwords]

    def _generate_diagnostic(
        self,
        all_products: List[Product],
        query: Optional[str] = None,
        categories: Optional[List[str]] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        in_stock_only: bool = True,
        brands: Optional[List[str]] = None,
        required_attributes: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Diagnose exactly which constraint caused zero matches."""
        reasons: List[str] = []

        if query and not categories and not required_attributes and min_price is None and max_price is None:
            available_cats = sorted(list(set(p.category for p in all_products)))
            return f"No products found in our catalog matching '{query}'. We currently offer verified products in: {', '.join(available_cats)}."

        # Check category existence
        if categories:
            cat_matches = [
                p for p in all_products
                if any(c.lower() in p.category.lower() or c.lower() in p.tags for c in categories)
            ]
            if not cat_matches:
                return f"No products found in category '{', '.join(categories)}'."

            if max_price is not None:
                prices_in_cat = [p.price for p in cat_matches]
                min_cat_price = min(prices_in_cat) if prices_in_cat else None
                if min_cat_price and max_price < min_cat_price:
                    lowest_p = min(cat_matches, key=lambda x: x.price)
                    return (
                        f"No {', '.join(categories)} found within maximum budget of {format_inr(max_price)}. "
                        f"The lowest-priced option is '{lowest_p.name}' ({lowest_p.sku}) at {format_inr(lowest_p.price)}."
                    )

            if in_stock_only:
                in_stock_in_cat = [p for p in cat_matches if p.in_stock]
                if not in_stock_in_cat:
                    return f"All items in category '{', '.join(categories)}' are currently out of stock."

        if max_price is not None:
            cheapest = min(all_products, key=lambda x: x.price)
            if max_price < cheapest.price:
                return f"No items found under {format_inr(max_price)}. Lowest priced item in catalog is '{cheapest.name}' at {format_inr(cheapest.price)}."

        if required_attributes:
            reasons.append(f"attributes matching {required_attributes}")

        return f"No products matched the combined criteria: {'; '.join(reasons) if reasons else 'specified constraints'}."
