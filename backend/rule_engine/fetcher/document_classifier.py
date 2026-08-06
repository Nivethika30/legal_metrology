class DocumentClassifier:

    def __init__(self):

        # Highest Priority
        self.base_rule_keywords = [

            "legal metrology (packaged commodities) rules",

            "packaged commodities rules",

            "lmpc rules",

            "principal rules"

        ]

        # Second Priority
        self.act_keywords = [

            "legal metrology act"

        ]

        # Third Priority
        self.amendment_keywords = [

            "amendment",

            "notification",

            "g.s.r",

            "corrigendum"

        ]

        # Fourth Priority
        self.guideline_keywords = [

            "guidelines",

            "advisory",

            "qr code",

            "medical devices",

            "agriculture",

            "farm produce"

        ]

        # Ignore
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

    def classify(self, pdf):

        text = (
            pdf["title"] +
            " " +
            pdf["url"]
        ).lower()

        # Ignore unwanted documents
        for keyword in self.exclude_keywords:

            if keyword in text:
                return "IGNORE"

        # Highest Priority
        for keyword in self.base_rule_keywords:

            if keyword in text:
                return "BASE_RULE"

        # Second Priority
        for keyword in self.act_keywords:

            if keyword in text:
                return "ACT"

        # Third Priority
        for keyword in self.amendment_keywords:

            if keyword in text:
                return "AMENDMENT"

        # Fourth Priority
        for keyword in self.guideline_keywords:

            if keyword in text:
                return "GUIDELINE"

        return "UNKNOWN"