try:
    import spacy
    nlp = spacy.load("en_core_web_sm")
except (ImportError, OSError):
    nlp = None


class NERExtractor:

    @staticmethod
    def extract(text):

        if nlp is None:
            return {"organization": [], "country": [], "location": []}

        doc = nlp(text)

        result = {
            "organization": [],
            "country": [],
            "location": []
        }

        for ent in doc.ents:

            if ent.label_ == "ORG":
                result["organization"].append(ent.text)

            elif ent.label_ == "GPE":
                result["country"].append(ent.text)

            elif ent.label_ == "LOC":
                result["location"].append(ent.text)

        return result
