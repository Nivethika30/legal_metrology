"""Extract Legal Metrology declarations from OCR output."""

import re
from typing import Any


class ImageEntityExtractor:
    """Regex-based extractor designed for noisy text read from product labels."""

    FIELDS = (
        "manufacturer", "packer", "importer", "country_of_origin", "mrp", "maximum_retail_price",
        "net_quantity", "customer_care", "email", "phone", "manufacturing_date", "expiry_date",
        "best_before", "license_number", "certificate", "batch_number", "generic_name", "dimensions", "tax_inclusive",
    )

    LABELS = {
        "manufacturer": ("manufacturer", "manufactured by", "mfd by"),
        "packer": ("packer", "packed by", "marketed by"),
        "importer": ("importer", "imported by"),
        "country_of_origin": ("country", "country of origin", "origin", "made in", "manufactured in", "country of manufacture"),
        "net_quantity": ("net quantity", "net wt", "net weight", "net vol", "contents"),
        "mrp": ("m.r.p", "mrp", "maximum retail price", "max retail price"),
        "manufacturing_date": ("date of manufacture", "manufacturing date", "mfg date", "mfd", "packed on"),
        "expiry_date": ("expiry date", "expiration date", "exp date", "use by"),
        "best_before": ("best before",),
        "license_number": ("license no", "lic no", "licence no", "fssai"),
        "certificate": ("certificate no", "certification no", "certificate", "certified by", "dermatologically tested"),
        "batch_number": ("batch no", "batch number", "lot no", "lot number"),
        "generic_name": ("generic name", "commodity", "product name"),
        "dimensions": ("dimensions", "size"),
    }

    _DATE_VALUE = re.compile(
        r"\b(?:\d{1,2}\s*(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s*\d{2,4}|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s*\d{2,4}|\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}[./-]\d{1,2}[./-]\d{1,2})\b",
        re.IGNORECASE,
    )
    _BEST_BEFORE_PERIOD = re.compile(
        r"\b\d+\s*(?:day|days|month|months|year|years)\s+from\s+(?:the\s+)?(?:manufacturing|manufacture|mfg|mfd)\s+date\b",
        re.IGNORECASE,
    )

    @classmethod
    def extract(cls, ocr_results: list[dict[str, Any]] | str) -> dict[str, str]:
        """Return declaration values aggregated from all OCR result records."""
        text = ocr_results if isinstance(ocr_results, str) else "\n".join(
            str(item.get("text", "")) for item in ocr_results if isinstance(item, dict)
        )
        clean_text = cls._clean(text)
        result = {field: "" for field in cls.FIELDS}
        for field, labels in cls.LABELS.items():
            result[field] = cls._label_value(clean_text, labels)
        # Prefer the precise amount: label parsing can otherwise include the
        # next OCR sentence after a price on a densely printed package.
        price = re.search(
            r"\b(?:m\.?r\.?p\.?|maximum\s+retail\s+price)\s*[:\-]?\s*(?:[^\d\s]{1,3}\s*)?[\d,]+(?:\.\d{1,2})?",
            clean_text,
            re.IGNORECASE,
        )
        if price:
            result["mrp"] = price.group(0).strip()
        result["mrp"] = result["mrp"] or cls._match(r"\b(?:m\.?r\.?p\.?|maximum\s+retail\s+price)\s*[:\-]?\s*(?:₹|rs\.?|inr)?\s*[\d,]+(?:\.\d{1,2})?", clean_text)
        result["maximum_retail_price"] = result["mrp"]
        result["tax_inclusive"] = "inclusive of all taxes" if re.search(
            r"\b(?:inclusive\s+of\s+(?:all\s+)?tax(?:es)?|incl\.?\s*(?:of\s+)?(?:all\s+)?tax(?:es)?)\b",
            clean_text,
            re.IGNORECASE,
        ) else ""
        # A label such as "Net quantity" or "Contents" can be followed by a
        # complete OCR paragraph. Extract only the package quantity from that
        # context; never display the whole paragraph as a declaration.
        result["net_quantity"] = cls._net_quantity(clean_text)
        result["manufacturing_date"] = cls._labelled_date(clean_text, cls.LABELS["manufacturing_date"])
        result["best_before"] = cls._labelled_date(clean_text, cls.LABELS["best_before"])
        result["expiry_date"] = cls._labelled_date(clean_text, cls.LABELS["expiry_date"])
        result["phone"] = cls._match(r"\b(?:\+91[\s\-]?)?(?:[6-9]\d{9}|0\d{2,4}[\s\-]?\d{6,8})\b", clean_text)
        result["email"] = cls._match(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b", clean_text)
        result["customer_care"] = " | ".join(value for value in (result["phone"], result["email"]) if value)
        result["batch_number"] = result["batch_number"] or cls._match(r"\b(?:batch|lot)\s*(?:no\.?|number)?\s*[:#\-]?\s*[A-Z0-9][A-Z0-9\-/]{2,}\b", clean_text)
        return {field: value for field, value in result.items() if value}

    @staticmethod
    def _clean(text: str) -> str:
        return re.sub(r"\s+", " ", text.replace("\u20b9", "₹")).strip()

    @classmethod
    def _label_value(cls, text: str, labels: tuple[str, ...]) -> str:
        alternatives = "|".join(re.escape(label) for label in labels)
        match = re.search(rf"\b(?:{alternatives})\s*[:\-#]?\s*(.+?)(?=\s+(?:manufacturer|packer|importer|country of origin|net (?:quantity|wt|weight)|m\.?r\.?p|maximum retail price|batch|lot|mfg|expiry|best before|customer care|email|phone)\b|$)", text, re.IGNORECASE)
        return match.group(1).strip(" :,-")[:300] if match else ""

    @staticmethod
    def _match(pattern: str, text: str) -> str:
        match = re.search(pattern, text, re.IGNORECASE)
        return match.group(0).strip() if match else ""

    @classmethod
    def _labelled_date(cls, text: str, labels: tuple[str, ...]) -> str:
        """Return only the date associated with a given OCR declaration label."""
        alternatives = "|".join(re.escape(label) for label in labels)
        match = re.search(rf"\b(?:{alternatives})\b[^|]{{0,80}}", text, re.IGNORECASE)
        if not match:
            return ""
        date = cls._DATE_VALUE.search(match.group(0))
        if date:
            return date.group(0).strip()
        period = cls._BEST_BEFORE_PERIOD.search(match.group(0))
        return period.group(0).strip() if period else ""

    @staticmethod
    def _net_quantity(text: str) -> str:
        quantity = r"\d+(?:\.\d+)?\s*(?:kg|g|grams?|ml|l|lit(?:re|er)s?|pcs?|pieces?|units?)\b"
        # Package labels often say WEIGHT rather than Net Quantity. Limit the
        # look-ahead window to keep nutritional facts out of this field.
        labelled = re.search(
            rf"\b(?:net\s*(?:quantity|wt|weight|vol)?|weight|contents?)\b[^\d]{{0,24}}({quantity})",
            text,
            re.IGNORECASE,
        )
        if labelled:
            return labelled.group(1).strip()
        candidates = list(re.finditer(quantity, text, re.IGNORECASE))
        for candidate in candidates:
            context = text[max(0, candidate.start() - 24):candidate.start()].lower()
            if not re.search(r"(?:per\s*(?:serve|serving|100)|rda|energy|fat|protein|carbohydrate)", context):
                return candidate.group(0).strip()
        return ""

    @classmethod
    def normalise_net_quantity(cls, value: str) -> str:
        """Keep only the amount and unit from OCR or vision-model output.

        Vision models can correctly read a quantity but append nearby listing
        text such as pack options, prices, or offers.  A declaration field must
        contain just the declared package amount.
        """
        return cls._net_quantity(cls._clean(str(value or "")))
