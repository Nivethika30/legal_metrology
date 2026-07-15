import re


class RegexExtractor:

    @staticmethod
    def extract(text):

        result = {

            "net_quantity": "",

            "phone": "",

            "email": "",

            "manufacturer": "",

            "mrp": ""
        }

        # Net Quantity

        quantity = re.search(
            r"(\d+(\.\d+)?)\s*(g|kg|ml|l|litre|litres|pcs|piece|pieces|unit|units)",
            text,
            re.IGNORECASE
        )

        if quantity:
            result["net_quantity"] = quantity.group()

        # Phone

        phone = re.search(
            r"(\+91[- ]?)?[6-9]\d{9}",
            text
        )

        if phone:
            result["phone"] = phone.group()

        # Email

        email = re.search(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text
        )

        if email:
            result["email"] = email.group()

        # Manufacturer

        manufacturer = re.search(
            r"Manufactured\s+by\s*[:\-]?\s*(.*?)(\.|,|\n|$)",
            text,
            re.IGNORECASE
        )

        if manufacturer:
            result["manufacturer"] = manufacturer.group(1).strip()

        # MRP

        mrp = re.search(
            r"(₹|Rs\.?)\s*\d+(\.\d+)?",
            text
        )

        if mrp:
            result["mrp"] = mrp.group()

        return result