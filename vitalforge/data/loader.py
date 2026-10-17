"""
Data loader and repository interfaces for verified catalog and policy stores.
Ensures schema adherence, deterministic indexing, and fast in-memory lookup.
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import Dict, List, Optional, Set, Union
from vitalforge.core.schema import Product, PolicySection


class CatalogRepository:
    """In-memory verified catalog repository with indexed lookups."""

    def __init__(self, products: Optional[List[Product]] = None) -> None:
        self._products_by_sku: Dict[str, Product] = {}
        self._categories: Set[str] = set()
        self._brands: Set[str] = set()

        if products:
            for p in products:
                self.add_product(p)

    def add_product(self, product: Product) -> None:
        """Register product into index."""
        self._products_by_sku[product.sku] = product
        self._categories.add(product.category)
        if product.brand:
            self._brands.add(product.brand)

    def get_by_sku(self, sku: str) -> Optional[Product]:
        """Case-insensitive SKU lookup."""
        sku_clean = sku.strip().upper()
        for k, v in self._products_by_sku.items():
            if k.upper() == sku_clean:
                return v
        return None

    def get_all(self) -> List[Product]:
        return list(self._products_by_sku.values())

    def get_categories(self) -> List[str]:
        return sorted(list(self._categories))

    def get_brands(self) -> List[str]:
        return sorted(list(self._brands))

    def __len__(self) -> int:
        return len(self._products_by_sku)

    @classmethod
    def load_from_json(cls, file_path: Union[str, Path]) -> CatalogRepository:
        """Load and strictly validate product list from JSON file."""
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"Catalog file not found at: {path}")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, dict):
            for k in ("products", "items", "catalog", "data"):
                if k in data and isinstance(data[k], list):
                    data = data[k]
                    break

        if not isinstance(data, list):
            raise ValueError(f"Catalog data must be a list of products, got {type(data)}")

        products: List[Product] = []
        for idx, item in enumerate(data):
            try:
                raw_price = item["price"]
                if isinstance(raw_price, str):
                    clean_price_str = raw_price.replace("₹", "").replace(",", "").replace("$", "").strip()
                    parsed_price = float(clean_price_str)
                else:
                    parsed_price = float(raw_price)

                prod = Product(
                    sku=item["sku"],
                    name=item["name"],
                    category=item["category"],
                    price=parsed_price,
                    currency=item.get("currency", "INR"),
                    in_stock=item.get("in_stock", True),
                    stock_quantity=int(item.get("stock_quantity", 0)),
                    brand=item.get("brand", ""),
                    description=item.get("description", ""),
                    attributes=item.get("attributes", {}),
                    tags=item.get("tags", []),
                    policy_reference=item.get("policy_reference"),
                )
                products.append(prod)
            except Exception as e:
                raise ValueError(f"Error parsing product at index {idx} ({item.get('sku', 'unknown')}): {e}")

        return cls(products)


class PolicyRepository:
    """In-memory verified policy store with keyword and category lookup."""

    def __init__(self, sections: Optional[List[PolicySection]] = None) -> None:
        self._sections_by_id: Dict[str, PolicySection] = {}
        if sections:
            for s in sections:
                self.add_section(s)

    def add_section(self, section: PolicySection) -> None:
        self._sections_by_id[section.section_id] = section

    def get_by_id(self, section_id: str) -> Optional[PolicySection]:
        clean_id = section_id.strip().upper()
        for k, v in self._sections_by_id.items():
            if k.upper() == clean_id:
                return v
        return None

    def get_all(self) -> List[PolicySection]:
        return list(self._sections_by_id.values())

    def get_by_category(self, category: str) -> List[PolicySection]:
        cat_lower = category.lower().strip()
        return [s for s in self._sections_by_id.values() if s.category.lower() == cat_lower]

    def __len__(self) -> int:
        return len(self._sections_by_id)

    @classmethod
    def load_from_json(cls, file_path: Union[str, Path]) -> PolicyRepository:
        """Load and strictly validate policy list from JSON file."""
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"Policy file not found at: {path}")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, dict):
            for k in ("policies", "sections", "data"):
                if k in data and isinstance(data[k], list):
                    data = data[k]
                    break

        if not isinstance(data, list):
            raise ValueError(f"Policy data must be a list of sections, got {type(data)}")

        sections: List[PolicySection] = []
        for idx, item in enumerate(data):
            try:
                sec = PolicySection(
                    section_id=item["section_id"],
                    title=item["title"],
                    category=item["category"],
                    content=item["content"],
                    rules=item.get("rules", []),
                    keywords=item.get("keywords", []),
                )
                sections.append(sec)
            except Exception as e:
                raise ValueError(f"Error parsing policy section at index {idx} ({item.get('section_id', 'unknown')}): {e}")

        return cls(sections)
