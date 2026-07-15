import re


class DocumentTypeDetector:

    def __init__(self):

        self.patterns = {

            "LEGAL_METROLOGY_ACT": [

                r"legal metrology act"

            ],

            "PACKAGED_COMMODITIES_RULES": [

                r"packaged commodities"

            ],

            "AMENDMENT": [

                r"amendment"

            ],

            "CORRIGENDUM": [

                r"corrigendum"

            ],

            "NOTIFICATION": [

                r"notification"

            ],

            "GUIDELINE": [

                r"guideline",

                r"guidelines"

            ],

            "SOP": [

                r"standard operating procedure"

            ]

        }

    def detect(self, text):

        if not text:
            return "UNKNOWN"

        text = text.lower()

        for doc_type, patterns in self.patterns.items():

            for pattern in patterns:

                if re.search(pattern, text):

                    return doc_type

        return "UNKNOWN"