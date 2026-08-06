from rule_engine.loader.rule_loader import RuleLoader
from rule_engine.validator.rule_validator import RuleValidator
from app.extractor.fusion_engine import FusionEngine


class ComplianceChecker:
    def __init__(self):
        self.loader = RuleLoader()
        self.validator = RuleValidator()

    def check(self, product, entities, merged_information=None, classification=None, has_declaration_evidence=True):
        """Validate fused declarations and expose a field-level audit trail."""
        declarations = dict(entities)
        if merged_information:
            declarations.update(FusionEngine.final_values(merged_information))
        category = (classification or {}).get("category", "Unknown")
        rules = self.loader.load_rules_for_category(category)
        results = self._validate_evidence_candidates(product, declarations, merged_information or {}, rules, category) if has_declaration_evidence else []
        passed = sum(item["status"] == "pass" for item in results)
        failed = sum(item["status"] == "fail" for item in results)
        review = sum(item["status"] == "not_checked" for item in results)

        if not has_declaration_evidence:
            status = "Declaration evidence unavailable"
        elif failed:
            status = "Needs attention"
        else:
            # A manual-review result is an informational limitation of online
            # evidence (for example, physical-label font or date inspection),
            # not a detected violation. If every machine-verifiable rule
            # passes, the product is compliant and must be counted as such on
            # the dashboard. The review count remains in the report summary.
            status = "Compliant"

        comparison = self._comparison(merged_information or {}, results)
        return {
            "status": status,
            "message": "No rule validation was run because neither the listing nor package-label OCR produced any declarations." if not has_declaration_evidence else "This automated assessment accepts declarations from either the listing or package-label evidence, and compares them when both are available.",
            "summary": {"passed": passed, "failed": failed, "manual_review": review},
            # Manual-review items are explicitly not machine-verifiable, so
            # they should not lower the automated compliance score. The score
            # reflects only rules that produced a pass/fail outcome.
            "overall_score": round(passed * 100 / max(1, passed + failed)) if has_declaration_evidence else None,
            "category": category,
            "results": results,
            "failed_rules": [item for item in results if item["status"] == "fail"],
            "comparison": comparison,
            "recommendations": self._recommendations(comparison, results),
        }

    @staticmethod
    def _recommendations(comparison, results):
        """Turn machine findings into concise listing-improvement actions."""
        recommendations = []
        for item in comparison:
            if item["status"] == "MISSING":
                recommendations.append(f"Add {item['field_name']} to the product listing or package image.")
            elif item["status"] == "MISMATCH":
                recommendations.append(f"Resolve the different description and package-image values for {item['field_name']}.")
        for result in results:
            if result["status"] == "fail":
                recommendations.append(result["message"])
        return list(dict.fromkeys(recommendations))

    def _validate_evidence_candidates(self, product, declarations, merged_information, rules, category):
        """Validate either source, while evaluating both values for conflicts.

        The description value is the normal baseline. For every field where OCR
        disagrees, an additional validation run substitutes the OCR value. A
        rule passes when either usable source satisfies it; the comparison table
        continues to expose the disagreement for manual resolution.
        """
        candidates = [("description", declarations)]
        for field, data in merged_information.items():
            if data.get("status") != "Mismatch" or not data.get("image_value"):
                continue
            image_candidate = dict(declarations)
            image_candidate[field] = data["image_value"]
            candidates.append(("image", image_candidate))

        runs = [(source, self.validator.validate(product, values, rules, category)) for source, values in candidates]
        by_rule = {}
        for source, result_set in runs:
            for result in result_set:
                by_rule.setdefault(result["rule_id"], []).append((source, result))

        merged_results = []
        for rule_id, source_results in by_rule.items():
            passing = next((item for item in source_results if item[1]["status"] == "pass"), None)
            chosen_source, chosen_result = passing or source_results[0]
            result = dict(chosen_result)
            if len(source_results) > 1:
                outcomes = {item[1]["status"] for item in source_results}
                result["evidence_results"] = {source: item["status"] for source, item in source_results}
                if len(outcomes) > 1:
                    result["message"] = f"{chosen_result['message']} It was checked against both description and image evidence."
            merged_results.append(result)
        return merged_results

    @staticmethod
    def _comparison(merged_information, results):
        """Create the response contract used to audit each required declaration."""
        fields = {"manufacturer", "packer", "importer", "country_of_origin", "generic_name", "net_quantity", "manufacturing_date", "best_before", "expiry_date", "mrp", "customer_care", "phone", "email", "dimensions", "license_number", "certificate", "batch_number", "ram", "storage", "processor", "display_size", "operating_system", "weight", "battery", "ports"}
        failed_fields = set()
        for result in results:
            if result["status"] == "fail":
                message = result.get("message", "").lower().replace(" ", "_")
                failed_fields.update(field for field in fields if field in message)
        comparison = []
        for field in sorted(fields):
            data = merged_information.get(field, {})
            if not data and field not in failed_fields:
                continue
            fusion_status = data.get("status", "Not available")
            final_value = data.get("value", "")
            status = {
                "Consistent": "CONSISTENT",
                "Mismatch": "MISMATCH",
                "Missing": "MISSING",
                "Found only in description": "AVAILABLE — DESCRIPTION",
                "Found only in OCR": "AVAILABLE — OCR",
                "Not available": "NOT AVAILABLE",
            }.get(fusion_status, "NOT AVAILABLE")
            comparison.append({"field_name": field.replace("_", " ").title(), "required": True, "description_value": data.get("description_value", data.get("description", "")), "image_value": data.get("image_value", data.get("image", "")), "final_value": final_value, "status": status, "source": data.get("source", "")})
        return comparison
