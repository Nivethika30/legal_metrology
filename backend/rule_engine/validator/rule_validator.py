import re


class RuleValidator:
    """Evaluates listing evidence against the atomic rules in rules.json."""

    FIELD_ALIASES = {
        "manufacturer_name_address": "manufacturer",
        "manufacturer_name_qr_fallback": "manufacturer",
        "country_of_origin": "country_of_origin",
        "common_or_generic_name": "generic_name",
        "net_quantity": "net_quantity",
        "month_year_of_manufacture_or_packing_or_import": "manufacturing_date",
        "best_before_or_use_by_date": "best_before",
        "retail_sale_price": "mrp",
        "consumer_care_contact": "consumer_care",
        "dimensions": "dimensions",
        "net_quantity_wording": "net_quantity",
        "unit_system": "net_quantity",
    }

    def validate(self, product, entities, rules, category="Unknown"):
        declarations = self._declarations(product, entities)
        results = []

        for rule in rules:
            result = self._validate_rule(rule, declarations, product, category)
            if result:
                field = self.FIELD_ALIASES.get(rule.get("field_name"), rule.get("field_name"))
                result["expected"] = rule.get("citation_text", "")
                result["extracted"] = declarations.get(field, "") if field else ""
                results.append(result)

        return results

    def _declarations(self, product, entities):
        text = "\n".join(filter(None, (product.get("listing_text", ""), product.get("ocr_text", ""))))
        phone = entities.get("phone", "")
        email = entities.get("email", "")
        return {
            "title": product.get("title", ""),
            "generic_name": entities.get("generic_name", "") or product.get("title", ""),
            "manufacturer": entities.get("manufacturer", ""),
            "country_of_origin": entities.get("country_of_origin", "") or self._search(r"(?:country of origin|country of manufacture)\s*[:\-]?\s*([^\n|]{2,80})", text),
            "net_quantity": entities.get("net_quantity", ""),
            "manufacturing_date": entities.get("manufacturing_date", "") or self._search(r"(?:mfg|manufactured|packed|imported)(?:\s*on)?\s*[:\-]?\s*((?:0?[1-9]|1[0-2])\s*[-/]?\s*(?:19|20)\d{2})", text),
            "best_before": entities.get("best_before", "") or self._search(r"(?:best before|use by|expiry|exp)(?:\s*[:\-]?)\s*([^\n|]{2,40})", text),
            "mrp": entities.get("mrp", ""),
            "tax_inclusive": entities.get("tax_inclusive", "") or self._search(r"\b(inclusive\s+of\s+(?:all\s+)?tax(?:es)?|incl\.?\s*(?:of\s+)?(?:all\s+)?tax(?:es)?)\b", text),
            "consumer_care": " | ".join(value for value in (phone, email) if value),
            "dimensions": entities.get("dimensions", "") or self._search(r"\b\d+(?:\.\d+)?\s*(?:cm|mm|m|inch|in)\s*[x×]\s*\d+", text),
        }

    @staticmethod
    def _search(pattern, text):
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(1).strip(" :,-") if match else ""

    def _validate_rule(self, rule, declarations, product, category):
        rule_id = rule.get("rule_id", "")
        field = rule.get("field_name")
        evidence_text = "\n".join(filter(None, (product.get("listing_text", ""), product.get("ocr_text", ""))))

        if rule_id.startswith("LM-R3"):
            return self._result(rule, "pass", "The listing is being assessed as an e-commerce retail package.")

        if rule_id.startswith("LM-R24") or rule_id.startswith("LM-R26-EXEMPT"):
            return None

        if rule_id == "LM-R6-1AA-COO" and not self._is_imported(product):
            return self._result(rule, "not_applicable", "Country of origin is checked when the listing identifies the product as imported.")

        if rule_id == "LM-R6-1DA-BESTBEFORE" and not self._category_requires_expiry(rule, category):
            return self._result(rule, "not_applicable", "Best-before declaration is only assessed for products that may become unfit for consumption.")

        if rule_id == "LM-R6-7-GMFOOD" and "gm" not in evidence_text.lower():
            return self._result(rule, "not_applicable", "No genetically modified food declaration is indicated by the listing or package OCR text.")

        if rule_id == "LM-R6-1A-ELECTRONIC-QR" and not self._is_electronic(product):
            return self._result(rule, "not_applicable", "The product is not identified as an electronic product.")

        if rule_id in {"LM-R26-G-ECOMMERCE-LOOSE", "LM-R6-11-UNITSALEPRICE-EXEMPT"}:
            return self._result(rule, "not_applicable", "This product is assessed as a pre-packaged retail product, not a loose or exempt package.")

        if rule_id == "LM-R9-LANGUAGE":
            has_english = bool(re.search(r"[A-Za-z]{3,}", evidence_text))
            return self._result(rule, "pass" if has_english else "not_checked", "English declaration text was found in the listing or package OCR." if has_english else "No readable declaration language was extracted from the package image.")

        if rule_id == "LM-R6-8-VEGNONVEG":
            if not self._is_cosmetic_or_toiletry(product):
                return self._result(rule, "not_applicable", "The product is not identified as a cosmetic or toiletry requiring this symbol.")
            return self._result(rule, "not_checked", "The vegetarian/non-vegetarian dot is a visual symbol and cannot be verified reliably from OCR text alone.")

        if rule_id == "LM-R7-NUMERAL-HEIGHT":
            return self._result(rule, "not_checked", "Minimum lettering height requires package-panel dimensions and is not derivable from OCR text alone.")

        if rule_id == "LM-R6-10-ECOMMERCE":
            required = ("manufacturer", "title", "net_quantity", "mrp", "consumer_care")
            missing = [name.replace("_", " ") for name in required if not declarations.get(name)]
            if missing:
                return self._result(rule, "fail", f"Listing evidence was not found for: {', '.join(missing)}.")
            return self._result(rule, "pass", "Core mandatory declarations were found in the listing text.")

        if rule_id == "LM-R6-1D-MFGDATE" and not declarations.get("manufacturing_date"):
            return self._result(rule, "not_checked", "Manufacturing or packing month/year was not found. It is not required on the e-commerce listing, but must be verified on the physical package.")

        if rule_id == "LM-R6-1E-MRP":
            if not declarations.get("mrp"):
                return self._result(rule, "fail", "No maximum retail price was found in the listing or package evidence.")
            if not declarations.get("tax_inclusive"):
                return self._result(rule, "not_checked", "An MRP amount was found, but inclusive-of-all-taxes wording was not found.")
            return self._result(rule, "pass", "MRP and inclusive-of-all-taxes wording were found.")

        if rule_id in {"LM-R12-6-MISLEADING", "LM-R13-UNITS"}:
            quantity = declarations.get("net_quantity", "")
            if not quantity:
                return self._result(rule, "fail", "No net quantity was found for this check.")
            if rule_id == "LM-R12-6-MISLEADING":
                prohibited = re.search(rule.get("validation_regex", ""), quantity, re.IGNORECASE)
                return self._result(rule, "fail" if prohibited else "pass", "Net quantity contains prohibited qualifying wording." if prohibited else "Net quantity has no prohibited qualifying wording.")
            prohibited = re.search(rule.get("validation_regex", ""), quantity, re.IGNORECASE)
            valid = re.search(r"\d+(?:\.\d+)?\s*(g|kg|ml|l|litre|litres|pcs|pieces|units?|n|u)\b", quantity, re.IGNORECASE)
            return self._result(rule, "pass" if valid and not prohibited else "fail", "Net quantity uses a recognised SI unit." if valid and not prohibited else "Net quantity does not use a recognised SI unit.")

        if not field or not rule.get("is_mandatory"):
            return None

        value = declarations.get(self.FIELD_ALIASES.get(field, field), "")
        if not value:
            return self._result(rule, "fail", f"No {field.replace('_', ' ')} was found in the extracted listing text.")

        validation_regex = rule.get("validation_regex")
        if validation_regex and not re.search(validation_regex, value, re.IGNORECASE):
            return self._result(rule, "fail", f"A value was found for {field.replace('_', ' ')}, but its format could not be verified.")

        return self._result(rule, "pass", f"{field.replace('_', ' ').capitalize()} was found in the listing text.")

    @staticmethod
    def _result(rule, status, message):
        return {
            "rule_id": rule.get("rule_id"),
            "rule_name": rule.get("section_number") or rule.get("rule_id"),
            "status": status,
            "compliant": status == "pass",
            "message": message,
            "citation": rule.get("citation_text", ""),
        }

    @staticmethod
    def _is_imported(product):
        text = " ".join(str(product.get(key, "")) for key in ("title", "description", "listing_text")).lower()
        # Do not infer import status from incidental prose (for example a rule
        # notice or product comparison). Require an importer declaration or a
        # phrase that explicitly identifies the product as imported.
        return bool(re.search(r"\bimporter\s*[:\-]|\bimported\s+(?:by|from)\b", text))

    @staticmethod
    def _is_food(product):
        text = " ".join(str(product.get(key, "")) for key in ("title", "description")).lower()
        return any(word in text for word in ("food", "snack", "beverage", "edible", "grocery"))

    @staticmethod
    def _category_requires_expiry(rule, category):
        applicable = {str(value).strip().lower() for value in rule.get("applicable_categories", [])}
        if applicable:
            return str(category or "").strip().lower() in applicable
        return RuleValidator._is_food({"title": category, "description": category})

    @staticmethod
    def _is_electronic(product):
        text = " ".join(str(product.get(key, "")) for key in ("title", "description", "listing_text")).lower()
        return any(word in text for word in ("electronic", "charger", "battery", "phone", "laptop", "speaker", "appliance"))

    @staticmethod
    def _is_cosmetic_or_toiletry(product):
        text = " ".join(str(product.get(key, "")) for key in ("title", "description")).lower()
        return any(word in text for word in ("serum", "cosmetic", "cream", "shampoo", "soap", "toothpaste", "lotion", "face", "skin"))
