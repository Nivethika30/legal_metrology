class DocumentClassifier:

    def __init__(self):

        # Documents we WANT
        self.include_keywords = [

            "packaged commodities",

            "legal metrology act",

            "packaged",

            "commodities",

            "corrigendum",

            "notification",

            "guidelines",

            "advisory",

            "qr code",

            "medical devices",

            "agriculture",

            "farm produce"

        ]

        # Documents we DON'T WANT
        self.exclude_keywords = [

            "general rules",

            "approval of models",

            "government approved test centre",

            "gatc",

            "numeration",

            "national standards",

            "organization",

            "organisation",

            "citizen charter",

            "allocation",

            "committee",

            "contract",

            "tour",

            "judgement",

            "judgements",

            "annual report",

            "office order",

            "tender",

            "vacancy",

            "gas meter",

            "gas meters",

            "thermometer",

            "moisture",

            "breath analyser",

            "radar",

            "sphygmomanometer"
        ]

    def is_relevant(self, pdf):

        """
        Check whether a PDF is relevant for
        Legal Metrology Packaged Commodities.
        """

        text = (
            pdf["title"] +
            " " +
            pdf["url"]
        ).lower()

        # Reject unwanted documents
        for keyword in self.exclude_keywords:

            if keyword in text:

                return False

        # Accept wanted documents
        for keyword in self.include_keywords:

            if keyword in text:

                return True

        return False