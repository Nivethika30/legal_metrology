import unittest
from unittest.mock import patch

from app.extractor.fusion_engine import FusionEngine
from app.compliance.compliance_checker import ComplianceChecker
from app.services.category_service import CategoryService
from app.extractor.image_spec_extractor import ImageSpecExtractor
from app.extractor.regex_extractor import RegexExtractor
from app.extractor.image_entity_extractor import ImageEntityExtractor
from rule_engine.loader.rule_loader import RuleLoader
from rule_engine.validator.rule_validator import RuleValidator


class MandatoryFieldCategoryTests(unittest.TestCase):
    def setUp(self):
        self.loader = RuleLoader()
        self.validator = RuleValidator()

    def test_laptop_without_expiry_is_not_failed(self):
        product = {"title": "Apex Laptop", "description": "16 GB RAM laptop", "listing_text": ""}
        results = self.validator.validate(product, {}, self.loader.load_rules_for_category("Electronics"), "Electronics")
        self.assertFalse(any(item["rule_id"] == "LM-R6-1DA-BESTBEFORE" and item["status"] == "fail" for item in results))

    def test_food_without_expiry_is_failed(self):
        product = {"title": "Packaged food snack", "description": "Ready to eat food", "listing_text": ""}
        results = self.validator.validate(product, {}, self.loader.load_rules_for_category("Food"), "Food")
        expiry_result = next(item for item in results if item["rule_id"] == "LM-R6-1DA-BESTBEFORE")
        self.assertEqual(expiry_result["status"], "fail")


class SpecPosterExtractionTests(unittest.TestCase):
    def test_extracts_laptop_specs_from_poster_text(self):
        text = "POWERFUL PERFORMANCE 16GB RAM 512GB SSD Intel Core i5 15.6 inch Display Windows 11 1.65 kg"
        self.assertTrue(ImageSpecExtractor.is_spec_poster(text))
        specs = ImageSpecExtractor.extract(text)
        self.assertEqual(specs["ram"], "16GB RAM")
        self.assertEqual(specs["storage"], "512GB SSD")
        self.assertEqual(specs["operating_system"], "Windows 11")

    def test_page_text_wins_over_conflicting_ocr_spec(self):
        fused = FusionEngine.fuse({"ram": "16 GB RAM"}, [{"ocr_status": "SUCCESS", "extracted_fields": {"ram": "8 GB RAM"}}])
        self.assertEqual(FusionEngine.final_values(fused)["ram"], "16 GB RAM")
        self.assertEqual(fused["ram"]["status"], "Mismatch")


class DeclarationEvidenceTests(unittest.TestCase):
    def test_description_only_evidence_is_validated(self):
        fused = FusionEngine.fuse({"generic_name": "Laptop"}, [])
        report = ComplianceChecker().check(
            {"title": "Apex Laptop"},
            {"generic_name": "Laptop"},
            fused,
            {"category": "Electronics"},
            has_declaration_evidence=True,
        )
        self.assertNotEqual(report["status"], "Declaration evidence unavailable")
        row = next(item for item in report["comparison"] if item["field_name"] == "Generic Name")
        self.assertEqual(row["status"], "AVAILABLE — DESCRIPTION")

    def test_conflicting_sources_are_both_checked_against_rules(self):
        fused = FusionEngine.fuse({"net_quantity": "512 GB"}, [{"ocr_status": "SUCCESS", "extracted_fields": {"net_quantity": "1.59 kg"}}])
        report = ComplianceChecker().check(
            {"title": "HP Laptop"},
            {"net_quantity": "512 GB"},
            fused,
            {"category": "Electronics"},
            has_declaration_evidence=True,
        )
        quantity_rule = next(item for item in report["results"] if item["rule_id"] == "LM-R6-1C-NETQTY")
        self.assertEqual(quantity_rule["status"], "pass")
        self.assertEqual(quantity_rule["evidence_results"], {"description": "fail", "image": "pass"})


class CategoryClassificationTests(unittest.TestCase):
    def test_laptop_is_classified_as_electronics(self):
        category = CategoryService().classify({"title": "HP 15 Laptop", "brand": "HP", "description": "13th Gen Intel processor"})
        self.assertEqual(category["category"], "Electronics")

    def test_detergent_is_classified_as_household_cleaning_products(self):
        category = CategoryService().classify({"title": "Tide Plus Detergent Washing Powder - 10kg", "brand": "Tide"})
        self.assertEqual(category["category"], "Household Cleaning Products")

    @patch.object(CategoryService, "_ai_classify")
    def test_detergent_title_is_not_misclassified_as_food_from_stain_words(self, classify):
        classify.return_value = {"category": "Food", "subcategory": "", "confidence": "High"}
        title = "Tide Plus Detergent Washing Powder - 10kg Mega Saver Pack | Removes deep-seated Oil, Gravy, Tea Stains"
        result = CategoryService().classify({"title": title, "brand": "Tide"})
        self.assertEqual(result["category"], "Household Cleaning Products")
        classify.assert_not_called()

    def test_common_products_use_the_correct_categories(self):
        cases = {
            "Surf Excel Detergent Powder": "Household Cleaning Products",
            "Ariel Washing Powder": "Household Cleaning Products",
            "Vim Dishwash Liquid": "Household Cleaning Products",
            "Dove Soap": "Cosmetics / Personal Care",
            "Dr. Sheth's Ceramide & Vitamin C Sunscreen SPF 50+": "Cosmetics / Personal Care",
            "Colgate Toothpaste": "Cosmetics / Personal Care",
            "Basmati Rice": "Food",
            "Sunflower Oil": "Food",
            "Milk Powder": "Food",
            "LED Bulb": "Electrical Products",
            "Wireless Earphones": "Electronics",
        }
        for title, expected in cases.items():
            with self.subTest(title=title):
                self.assertEqual(CategoryService().classify({"title": title})["category"], expected)

    def test_ambiguous_product_is_unknown(self):
        self.assertEqual(CategoryService().classify({"title": "Premium Everyday Pack"})["category"], "Unknown")

    @patch.object(CategoryService, "_ai_classify")
    def test_title_safety_check_rejects_food_ai_result_for_detergent(self, classify):
        classify.return_value = {"category": "Food", "subcategory": "", "confidence": "High"}
        result = CategoryService().classify({"title": "Tide Plus Detergent Washing Powder - 10kg"})
        self.assertEqual(result["category"], "Household Cleaning Products")


class QuantityAndScoreTests(unittest.TestCase):
    def test_electronic_storage_is_not_used_as_net_quantity(self):
        declarations = RegexExtractor.extract("Net Quantity: 512 GB | Item Weight: 1.4 kg")
        self.assertEqual(declarations["net_quantity"], "1.4 kg")

    def test_quantity_spacing_does_not_create_a_source_mismatch(self):
        fused = FusionEngine.fuse({"net_quantity": "10kg"}, [{"ocr_status": "SUCCESS", "extracted_fields": {"net_quantity": "10 kg"}}])
        self.assertEqual(fused["net_quantity"]["status"], "Consistent")

    def test_landline_consumer_care_number_is_extracted(self):
        declarations = RegexExtractor.extract("Consumer Relations: 022-24942113")
        self.assertEqual(declarations["phone"], "022-24942113")

    def test_best_before_keeps_only_the_date_from_listing_content(self):
        declarations = RegexExtractor.extract(
            "Best Before: 01 SEP 2027 Brief content visible, double tap to read full content. "
            "Colour: Maroon Mix Make a Colour selection"
        )
        self.assertEqual(declarations["best_before"], "01 SEP 2027")

    def test_best_before_keeps_only_the_declared_period_when_no_date_is_printed(self):
        declarations = RegexExtractor.extract(
            "Best Before: 24 months from manufacturing date MRP: ₹650.00"
        )
        self.assertEqual(declarations["best_before"], "24 months from manufacturing date")

    def test_package_ocr_values_do_not_include_adjacent_text(self):
        declarations = ImageEntityExtractor.extract(
            "MRP: ₹650.00 (incl. of all taxes) | Best Before: 24 MONTHS FROM MANUFACTURING DATE | "
            "Net Quantity: 3.6 g (Pack of 1) Make a Size selection"
        )
        self.assertEqual(declarations["mrp"], "MRP: ₹650.00")
        self.assertEqual(declarations["net_quantity"], "3.6 g")

    def test_vision_quantity_is_trimmed_before_it_is_merged(self):
        fused = FusionEngine.fuse(
            {"net_quantity": "50 g (Pack of 1) Make a Size selection 30 g ₹269.00"},
            [{"ocr_status": "SUCCESS", "extracted_fields": {"net_quantity": "50 g (Pack of 1) Make a Size selection"}}],
        )
        self.assertEqual(FusionEngine.final_values(fused)["net_quantity"], "50 g")

    def test_manual_review_does_not_reduce_automated_score(self):
        checker = ComplianceChecker()
        checker.loader.load_rules_for_category = lambda _category: []
        checker._validate_evidence_candidates = lambda *_args: [
            {"rule_id": "pass", "status": "pass", "message": "ok"},
            {"rule_id": "review", "status": "not_checked", "message": "manual"},
        ]
        report = checker.check({}, {}, {}, {"category": "Electronics"})
        self.assertEqual(report["overall_score"], 100)
        self.assertEqual(report["status"], "Compliant")


if __name__ == "__main__":
    unittest.main()
