"""Conservative product-category classification for Legal Metrology checks."""

import logging
import re

LOGGER = logging.getLogger(__name__)


class CategoryService:
    """Classify products with AI, backed by title-based safety checks."""

    # Each category has high-signal phrases.  Title matches are deliberately
    # weighted most heavily: retailer descriptions and OCR commonly contain
    # unrelated words from recommendations, ingredient lists, or promotions.
    KEYWORDS = {
        "Household Cleaning Products": (
            "detergent", "washing powder", "washing liquid", "dishwash", "dish wash",
            "floor cleaner", "toilet cleaner", "fabric conditioner", "laundry cleaner",
        ),
        "Cosmetics / Personal Care": (
            "soap", "shampoo", "face wash", "toothpaste", "lotion", "cream", "serum",
            "cosmetic", "makeup", "skin care", "body wash", "sunscreen", "sun screen",
            "sunblock", "spf",
        ),
        "Food": (
            "rice", "flour", "atta", "oil", "spice", "biscuits", "milk powder", "tea",
            "coffee", "snack", "cereal", "oats", "edible", "beverage", "grocery",
        ),
        "Electrical Products": (
            "led bulb", "bulb", "ceiling fan", "fan", "extension board", "power strip",
            "electric kettle", "electrical appliance",
        ),
        "Electronics": (
            "mobile phone", "smartphone", "laptop", "earphones", "headphones", "tablet",
            "computer", "speaker", "smart watch",
        ),
        "Medical Devices": ("medical device", "thermometer", "glucometer", "blood pressure monitor"),
        "Toys": ("toy", "doll", "puzzle", "board game"),
        "Footwear": ("shoe", "sandal", "slipper", "footwear"),
    }

    def classify(self, product: dict) -> dict:
        title = self._text(product.get("title"))
        brand = self._text(product.get("brand"))
        description = self._text(" ".join(filter(None, (product.get("description", ""), product.get("listing_text", ""), product.get("ocr_text", "")))))
        scores = self._scores(title, brand, description)
        category, score = max(scores.items(), key=lambda item: item[1], default=("Unknown", 0))
        runner_up = sorted(scores.values(), reverse=True)[1] if len(scores) > 1 else 0

        # The title names the commodity; the rest of a marketplace listing
        # often describes what it can remove or clean.  For example, a Tide
        # listing can contain "oil", "gravy" and "tea stains" even though it
        # is plainly not food.  Resolve an explicit product type in the title
        # before consulting the AI model or scoring supporting text.
        title_scores = self._scores(title, "", "")
        title_category, title_score = max(title_scores.items(), key=lambda item: item[1], default=("Unknown", 0))
        if title_score >= 4:
            return {
                "category": title_category,
                "subcategory": "",
                "confidence": "High",
                "reason": "Matched an explicit product type in the listing title.",
            }

        # Ask the model first. It handles product names and wording that are
        # not represented in the small local keyword catalog.
        ai_result = self._ai_classify({**product, "description": description})

        # A product-type phrase in the title is a stronger signal than words
        # used to describe stains, fragrance, ingredients, or recommendations.
        # This prevents e.g. a detergent mentioning "oil" and "tea stains"
        # from ever being labelled Food by an otherwise valid AI response.
        title_match = self._has_keyword(title, self.KEYWORDS.get(category, ()))
        deterministic_result = {
            "category": category,
            "subcategory": "",
            "confidence": "High" if title_match else "Medium",
            "reason": "Matched product-type evidence across the title, brand, and listing attributes.",
        }
        if ai_result:
            ai_category = ai_result["category"]
            if title_match and score >= 4 and ai_category != category:
                return {
                    **deterministic_result,
                    "reason": f"Title contains an unambiguous {category.lower()} product type; it overrides the conflicting AI category {ai_category}.",
                }
            return ai_result

        # AI is optional at runtime. Use the local evidence model only when
        # the provider is unavailable or does not return a supported category.
        if score >= 4 and (title_match or score >= runner_up + 2):
            return deterministic_result

        return {"category": "Unknown", "subcategory": "", "confidence": "Low", "reason": "Insufficient unambiguous product evidence for a category."}

    def _ai_classify(self, product: dict) -> dict | None:
        """Return a validated AI result, or ``None`` when AI is unavailable."""
        try:
            from app.classifier.llm_classifier import LLMClassifier
            result = LLMClassifier.classify(product) or {}
            candidate = str(result.get("category", "")).strip()
            if candidate in self.KEYWORDS:
                return {
                    **result,
                    "category": candidate,
                    "subcategory": str(result.get("subcategory", "")).strip(),
                    "confidence": result.get("confidence") or "Medium",
                }
        except Exception as error:
            LOGGER.info("AI classification unavailable; using local category evidence: %s", error)
        return None

    @classmethod
    def _scores(cls, title: str, brand: str, description: str) -> dict[str, int]:
        scores = {}
        for category, keywords in cls.KEYWORDS.items():
            scores[category] = (
                4 * sum(keyword in title for keyword in keywords)
                + 2 * sum(keyword in brand for keyword in keywords)
                + sum(keyword in description for keyword in keywords)
            )
        return scores

    @staticmethod
    def _text(value) -> str:
        return re.sub(r"\s+", " ", str(value or "").lower()).strip()

    @staticmethod
    def _has_keyword(text: str, keywords: tuple[str, ...]) -> bool:
        return any(keyword in text for keyword in keywords)
