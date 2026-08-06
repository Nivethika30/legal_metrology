"""Source-independent declaration fusion with explicit evidence provenance."""

import re
from typing import Any

from app.normalizer.declaration_normalizer import DeclarationNormalizer
from app.extractor.image_entity_extractor import ImageEntityExtractor


class FusionEngine:
    """Combine listing and per-image declarations without discarding conflicts."""

    RULE_FIELDS = {
        "manufacturer", "packer", "importer", "country_of_origin", "generic_name", "net_quantity",
        "manufacturing_date", "best_before", "expiry_date", "mrp", "customer_care", "phone", "email",
        "dimensions", "license_number", "certificate", "batch_number", "tax_inclusive", "unit_sale_price",
        "ram", "storage", "processor", "display_size", "operating_system", "weight", "battery", "ports",
    }

    @classmethod
    def fuse(cls, description_json: dict[str, Any], ocr_data: dict[str, Any] | list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        description_json = DeclarationNormalizer.fields(description_json)
        image_candidates = cls._image_candidates(ocr_data)
        fields = cls.RULE_FIELDS | set(description_json) | set(image_candidates)
        fused = {}
        for field in sorted(fields):
            description_value = cls._field_value(field, (description_json or {}).get(field))
            candidates = cls._unique(cls._field_value(field, item) for item in image_candidates.get(field, []))
            image_value = candidates[0] if len(candidates) == 1 else ""
            if description_value and candidates and any(cls._same(description_value, item) for item in candidates):
                fused[field] = {"value": description_value, "source": "Description + Image", "status": "Consistent", "description_value": description_value, "image_value": description_value, "image_candidates": candidates}
            elif description_value and candidates:
                fused[field] = {"description_value": description_value, "image_value": image_value, "image_candidates": candidates, "source": "Description + Image", "status": "Mismatch"}
            elif description_value:
                fused[field] = {"value": description_value, "source": "Description", "status": "Found only in description", "description_value": description_value, "image_value": "", "image_candidates": []}
            elif candidates:
                fused[field] = {"value": image_value or candidates[0], "source": "Image", "status": "Found only in OCR", "description_value": "", "image_value": image_value or candidates[0], "image_candidates": candidates}
            else:
                fused[field] = {"value": None, "source": None, "status": "Not available", "description_value": "", "image_value": "", "image_candidates": []}
        return fused

    @classmethod
    def final_values(cls, fused_fields: dict[str, dict[str, Any]]) -> dict[str, str]:
        return {field: str(data.get("value") or data.get("description_value") or data.get("image_value") or "") for field, data in fused_fields.items()}

    @classmethod
    def _image_candidates(cls, ocr_data):
        if isinstance(ocr_data, dict):
            return {field: [cls._value(value)] for field, value in ocr_data.items() if cls._value(value)}
        candidates = {}
        for record in ocr_data or []:
            if record.get("ocr_status") == "FAILED":
                continue
            for field, value in DeclarationNormalizer.fields(record.get("extracted_fields")).items():
                value = cls._value(value)
                if value:
                    candidates.setdefault(field, []).append(value)
        return candidates

    @staticmethod
    def _value(value: Any) -> str:
        return str(value).strip() if value not in (None, "") else ""

    @classmethod
    def _field_value(cls, field: str, value: Any) -> str:
        value = cls._value(value)
        if field == "net_quantity" and value:
            # Keep the final declaration clean even if it came from a legacy
            # OCR record or a model response that included adjacent copy.
            return ImageEntityExtractor.normalise_net_quantity(value) or value
        return value

    @classmethod
    def _unique(cls, values):
        result = []
        seen = set()
        for value in values:
            normal = cls._normalize(value)
            if normal and normal not in seen:
                result.append(value)
                seen.add(normal)
        return result

    @staticmethod
    def _normalize(value: str) -> str:
        return DeclarationNormalizer.comparison_value(value)

    @classmethod
    def _same(cls, first: str, second: str) -> bool:
        return cls._normalize(first) == cls._normalize(second)
