from app.extractor.ner_extractor import NERExtractor
from app.extractor.regex_extractor import RegexExtractor


class EntityExtractor:

    @staticmethod
    def extract(product):

        text = " ".join([

            product.get("title", ""),

            product.get("brand", ""),

            product.get("description", "")

        ])

        ner_result = NERExtractor.extract(text)

        regex_result = RegexExtractor.extract(text)

        result = {

            "organization": ner_result["organization"],

            "country": ner_result["country"],

            "location": ner_result["location"],

            "manufacturer": regex_result["manufacturer"],

            "net_quantity": regex_result["net_quantity"],

            "phone": regex_result["phone"],

            "email": regex_result["email"],

            "mrp": regex_result["mrp"]

        }

        return result