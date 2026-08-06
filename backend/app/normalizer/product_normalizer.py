import re


class ProductNormalizer:

    @staticmethod
    def clean_text(text):

        if not text:
            return ""

        text = text.replace("\n", " ")
        text = text.replace("\t", " ")

        text = re.sub(r"\s+", " ", text)

        return text.strip()

    @staticmethod
    def normalize_brand(brand):

        if not brand:
            return ""

        brand = ProductNormalizer.clean_text(brand)

        brand = brand.replace("Visit the", "")
        brand = brand.replace("Store", "")

        # re-clean after the replacements above, since removing
        # "Visit the" / "Store" can leave double spaces or
        # leading/trailing whitespace behind
        brand = ProductNormalizer.clean_text(brand)

        return brand

    @staticmethod
    def normalize_price(price):
        """
        Returns the price as a numeric string with the decimal point
        preserved, e.g. '₹1,299.50' -> '1299.50'.

        Returns None (not a numeric string) if nothing usable is found,
        so downstream rule checks can distinguish "missing MRP" from
        "MRP present but zero/invalid" instead of silently treating
        both as falsy strings.
        """

        if not price:
            return None

        price = ProductNormalizer.clean_text(price)

        # Keep only digits and a single decimal point; strips currency
        # symbols (₹, Rs, INR, $, ...), thousands separators, and any
        # trailing text like "incl. of all taxes".
        match = re.search(r"\d[\d,]*(?:\.\d+)?", price)
        if not match:
            return None

        cleaned = match.group(0).replace(",", "")

        return cleaned

    @staticmethod
    def normalize_description(description):

        if not description:
            return ""

        description = ProductNormalizer.clean_text(description)

        description = description.replace(
            "About this item",
            ""
        )

        # The full page text remains available to the compliance extractor;
        # the result card only needs a concise, readable product description.
        return ProductNormalizer.clean_text(description)[:1200]

    @staticmethod
    def normalize(product):

        return {

            "platform": product.get("platform", ""),

            "title": ProductNormalizer.clean_text(
                product.get("title")
            ),

            "brand": ProductNormalizer.normalize_brand(
                product.get("brand")
            ),

            "price": ProductNormalizer.normalize_price(
                product.get("price")
            ),

            "description": ProductNormalizer.normalize_description(
                product.get("description")
            ),

            "listing_text": ProductNormalizer.clean_text(
                product.get("listing_text")
            ),

            "url": product.get("url", ""),

            "image": product.get("image", "")

        }
