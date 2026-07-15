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

        return brand.strip()

    @staticmethod
    def normalize_price(price):

        if not price:
            return ""

        price = ProductNormalizer.clean_text(price)

        price = price.replace("₹", "")
        price = price.replace(",", "")
        price = price.replace(".", "")

        return price.strip()

    @staticmethod
    def normalize_description(description):

        if not description:
            return ""

        description = ProductNormalizer.clean_text(description)

        description = description.replace(
            "About this item",
            ""
        )

        return description.strip()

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
            )

        }