"""Declaration extraction from retailer descriptions and rendered listing text."""

import re


class RegexExtractor:
    """Extract Legal Metrology declarations from label/value and prose content."""

    # Best-before declarations must resolve to the printed date, rather than the
    # rest of an adjacent product-description paragraph.  Keep the supported
    # formats deliberately broad for retailer listings while returning only the
    # date token that is relevant to the declaration.
    _DATE_VALUE = re.compile(
        r"\b(?:\d{1,2}\s*(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s*\d{2,4}|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s*\d{2,4}|\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{4}[./-]\d{1,2}[./-]\d{1,2})\b",
        re.IGNORECASE,
    )
    _BEST_BEFORE_PERIOD = re.compile(
        r"\b\d+\s*(?:day|days|month|months|year|years)\s+from\s+(?:the\s+)?(?:manufacturing|manufacture|mfg|mfd)\s+date\b",
        re.IGNORECASE,
    )

    @staticmethod
    def _label_value(text, labels):
        text = re.sub(r"\s+", " ", text.replace("\u200e", " ").replace("\u200f", " ").replace("\u200b", " ").replace("\xa0", " "))
        label = "|".join(re.escape(item) for item in labels)
        stops = "Manufacturer|Packer|Importer|Country of Origin|Net Quantity|Item Weight|MRP|Maximum Retail Price|Customer Care|Use By|Best Before|Expiry Date|Date of Manufacture|Manufacturing Date|Generic Name|Product details"
        match = re.search(rf"\b(?:{label})\s*(?:[:\-]|\u2013|\u2014)\s*(.+?)(?=\s*\||\s+(?:{stops})\s*(?:[:\-]|\u2013|\u2014)|$)", text, re.IGNORECASE)
        return match.group(1).split("{")[0].strip(" :,-")[:500] if match else ""

    @classmethod
    def _best_before_date(cls, text):
        """Return only the date immediately associated with a best-before label."""
        text = re.sub(r"\s+", " ", (text or "").replace("\u200e", " ").replace("\u200f", " ").replace("\u200b", " ").replace("\xa0", " "))
        label = r"best\s+before|use\s+by|expiry\s+date|expiration\s+date"
        match = re.search(rf"\b(?:{label})\b[^\n|]{{0,80}}", text, re.IGNORECASE)
        if not match:
            return ""
        date = cls._DATE_VALUE.search(match.group(0))
        if date:
            return date.group(0).strip()
        period = cls._BEST_BEFORE_PERIOD.search(match.group(0))
        return period.group(0).strip() if period else ""

    @staticmethod
    def _normalise_quantity(value):
        match = re.search(r"(\d+(?:\.\d+)?)\s*(grams?|kilograms?|millilit(?:er|re)s?|lit(?:er|re)s?|pieces?|units?|pcs?)\b", value, re.IGNORECASE)
        if not match:
            return value
        unit = match.group(2).lower()
        canonical = "kg" if unit.startswith("kilo") else "g" if unit.startswith("gram") else "ml" if unit.startswith("milli") else "l" if unit.startswith("lit") else "pcs" if unit.startswith(("piece", "pc")) else "units"
        return f"{match.group(1)} {canonical}"

    @staticmethod
    def _is_legal_quantity(value):
        """Return whether a value represents a package quantity, not storage."""
        return bool(re.search(
            r"\b\d+(?:\.\d+)?\s*(?:g|kg|ml|l|litre|litres|pieces?|units?|pcs?)\b",
            value or "", re.IGNORECASE,
        ))

    @classmethod
    def extract(cls, text):
        """Return stable declaration fields from description/listing text."""
        text = text or ""
        result = {field: "" for field in ("net_quantity", "phone", "email", "manufacturer", "mrp", "country_of_origin", "manufacturing_date", "best_before", "dimensions", "packer", "importer", "generic_name", "tax_inclusive")}
        result["manufacturer"] = cls._label_value(text, ("Manufacturer Contact Information", "Manufacturer", "Manufactured by"))
        if not result["manufacturer"]:
            match = re.search(r"(?:manufactured|marketed|packed)\s+by\s*[:\-]?\s*(.*?)(?:\.|,|\n|\||$)", text, re.IGNORECASE)
            result["manufacturer"] = match.group(1).strip() if match else ""
        result["packer"] = cls._label_value(text, ("Packer Contact Information", "Packer", "Packed by"))
        result["importer"] = cls._label_value(text, ("Importer Contact Information", "Importer", "Imported by"))
        result["country_of_origin"] = cls._label_value(text, ("Country of Origin", "Country of Manufacture", "Country of Assembly", "Made in"))
        # Retailers often label SSD/RAM capacity as "Net Quantity".  GB is
        # storage capacity, not the Legal Metrology package quantity. Prefer a
        # labelled value with a valid weight/volume/count unit, such as the
        # listing's Item Weight.
        quantity_values = [cls._label_value(text, (label,)) for label in ("Net Quantity", "Item Weight", "Size")]
        result["net_quantity"] = next((value for value in quantity_values if cls._is_legal_quantity(value)), "")
        if not result["net_quantity"]:
            match = re.search(r"\b\d+(?:\.\d+)?\s*(?:g|kg|ml|l|litre|litres|pcs|piece|pieces|unit|units)\b", text, re.IGNORECASE)
            result["net_quantity"] = match.group() if match else ""
        result["net_quantity"] = cls._normalise_quantity(result["net_quantity"])
        mrp = re.search(r"(?:m\.?\s*r\.?\s*p\.?|maximum\s+retail\s+price|max\.?\s*retail\s*price)\s*[:\-]?\s*(?:₹|rs\.?|inr)\s*[\d,]+(?:\.\d+)?", text, re.IGNORECASE)
        result["mrp"] = mrp.group().strip() if mrp else cls._label_value(text, ("MRP", "M.R.P", "Maximum Retail Price", "Max. Retail Price"))
        result["manufacturing_date"] = cls._label_value(text, ("Date of Manufacture", "Manufacturing Date", "Date of Packing", "Packed On", "Mfg Date"))
        result["best_before"] = cls._best_before_date(text)
        result["dimensions"] = cls._label_value(text, ("Item Dimensions LxWxH", "Item Dimensions", "Product Dimensions"))
        result["generic_name"] = cls._label_value(text, ("Generic Name", "Item Type Name"))
        result["tax_inclusive"] = "inclusive of all taxes" if re.search(r"\b(?:inclusive\s+of\s+(?:all\s+)?tax(?:es)?|incl\.?\s*(?:of\s+)?(?:all\s+)?tax(?:es)?)\b", text, re.IGNORECASE) else ""
        phone = re.search(r"(?:\+91[- ]?)?(?:[6-9]\d{9}|0\d{2,4}[- ]?\d{6,8})", text)
        email = re.search(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", text)
        result["phone"] = phone.group() if phone else ""
        result["email"] = email.group() if email else ""
        return result
