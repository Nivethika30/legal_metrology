from app.extractor.ner_extractor import NERExtractor
from app.extractor.regex_extractor import RegexExtractor


class EntityExtractor:

    @staticmethod
    def extract(product):

        text = " ".join([

            product.get("title", ""),

            product.get("brand", ""),

            product.get("description", ""),

            product.get("listing_text", "")

        ])

        ner_result = NERExtractor.extract(text)

        regex_result = RegexExtractor.extract(text)

        result = {

            "organization": ner_result["organization"],

            "country": ner_result["country"],

            "location": ner_result["location"],

            "manufacturer": regex_result["manufacturer"],

            "packer": regex_result["packer"],

            "importer": regex_result["importer"],

            "net_quantity": regex_result["net_quantity"],

            "phone": regex_result["phone"],

            "email": regex_result["email"],

            "mrp": regex_result["mrp"],

            "country_of_origin": regex_result["country_of_origin"],

            "manufacturing_date": regex_result["manufacturing_date"],

            "best_before": regex_result["best_before"],

            "dimensions": regex_result["dimensions"],

            "generic_name": regex_result["generic_name"]

        }

        return result
