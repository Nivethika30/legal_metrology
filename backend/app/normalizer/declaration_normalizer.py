"""Canonical declaration keys and comparison-safe values."""

import re
from typing import Any


class DeclarationNormalizer:
    FIELD_ALIASES = {
        "country": "country_of_origin", "country_of_origin": "country_of_origin", "origin": "country_of_origin",
        "made_in": "country_of_origin", "manufactured_in": "country_of_origin", "country_of_manufacture": "country_of_origin",
        "manufacturer": "manufacturer", "manufactured_by": "manufacturer", "mfd_by": "manufacturer",
        "importer": "importer", "imported_by": "importer", "packer": "packer", "packed_by": "packer",
        "net_qty": "net_quantity", "net_quantity": "net_quantity", "net_weight": "net_quantity", "net_wt": "net_quantity",
        "mrp": "mrp", "maximum_retail_price": "mrp", "max_retail_price": "mrp",
        "customer_care": "customer_care", "consumer_care": "customer_care", "phone": "phone", "contact_number": "phone",
        "os": "operating_system", "operating_system": "operating_system", "ram": "ram", "storage": "storage",
    }

    @classmethod
    def canonical_field(cls, field: str) -> str:
        key = re.sub(r"[^a-z0-9]+", "_", str(field or "").lower()).strip("_")
        return cls.FIELD_ALIASES.get(key, key)

    @classmethod
    def fields(cls, values: dict[str, Any] | None) -> dict[str, str]:
        normalized: dict[str, str] = {}
        for field, value in (values or {}).items():
            value = str(value or "").strip()
            if value:
                canonical = cls.canonical_field(field)
                normalized.setdefault(canonical, value)
        return normalized

    @staticmethod
    def comparison_value(value: Any) -> str:
        text = str(value or "").lower()
        text = re.sub(r"\b(private)\b", "pvt", text)
        text = re.sub(r"\b(limited)\b", "ltd", text)
        text = re.sub(r"\b(incorporated)\b", "inc", text)
        text = re.sub(r"\b(?:country\s+of\s+origin|country\s+of\s+manufacture|made\s+in|manufactured\s+in|origin)\s*[:\-]?\s*", "", text)
        text = re.sub(r"[^a-z0-9]+", " ", text).strip()
        # OCR and retailer pages freely vary between `10kg` and `10 kg`.
        # They express the same declared quantity and must not create a false
        # source mismatch.
        return re.sub(r"\b(\d+(?:\.\d+)?)\s+(kg|g|ml|l|pcs?|pieces?|units?)\b", r"\1\2", text)

    @classmethod
    def same(cls, first: Any, second: Any) -> bool:
        first_value, second_value = cls.comparison_value(first), cls.comparison_value(second)
        return bool(first_value and second_value and (first_value == second_value or first_value in second_value or second_value in first_value))
