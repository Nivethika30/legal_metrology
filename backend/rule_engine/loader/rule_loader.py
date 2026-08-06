import json
from pathlib import Path


class RuleLoader:
    """Loads the structured Legal Metrology rules used by the checker."""

    def __init__(self):
        self.rules_path = Path(__file__).resolve().parents[2] / "rules" / "rules.json"

    def load_rules(self):
        with self.rules_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return data.get("rules", [])

    def load_rules_for_category(self, category: str):
        """Return common package rules plus rules relevant to one product category."""
        category_key = (category or "unknown").strip().lower()
        common = {
            "scope_exclusion", "manufacturer_details", "country_of_origin", "generic_name",
            "net_quantity", "mfg_date", "best_before", "mrp", "dimensions",
            "consumer_care", "ecommerce_display", "language",
        }
        category_rules = {
            "food": {"gm_declaration", "veg_nonveg_dot"},
            "packaged food": {"gm_declaration", "veg_nonveg_dot"},
            "grocery": {"gm_declaration", "veg_nonveg_dot"},
            "cosmetics": {"veg_nonveg_dot"},
            "personal care": {"veg_nonveg_dot"},
            "electronics": {"manufacturer_details"},
            "medical devices": {"manufacturer_details"},
            "toys": set(), "footwear": set(), "household cleaning": set(),
            "household cleaning products": set(), "electrical products": set(),
        }
        selected_categories = common | category_rules.get(category_key, set())
        return [
            rule for rule in self.load_rules()
            if rule.get("category") in selected_categories and self._applies_to_category(rule, category_key)
        ]

    @staticmethod
    def _applies_to_category(rule: dict, category_key: str) -> bool:
        """Respect optional rule-level category gates before validation."""
        applicable = rule.get("applicable_categories")
        if not applicable:
            return True
        return category_key in {str(value).strip().lower() for value in applicable}
