import os
import json


class DocumentMerger:

    def __init__(self):

        self.parsed_folder = "rules/parsed"

    def load_documents(self):

        documents = []

        for file in os.listdir(self.parsed_folder):

            if not file.endswith(".json"):
                continue

            path = os.path.join(

                self.parsed_folder,

                file

            )

            with open(

                path,

                "r",

                encoding="utf-8"

            ) as f:

                documents.append(

                    json.load(f)

                )

        return documents

    def sort_documents(self, documents):

        priority = {

            "LEGAL_METROLOGY_ACT": 1,

            "PACKAGED_COMMODITIES_RULES": 2,

            "AMENDMENT": 3,

            "CORRIGENDUM": 4,

            "NOTIFICATION": 5,

            "GUIDELINE": 6,

            "SOP": 7,

            "UNKNOWN": 100

        }

        return sorted(

            documents,

            key=lambda x: priority.get(

                x["document_type"],

                100

            )

        )

    def merge(self):

        docs = self.load_documents()

        docs = self.sort_documents(docs)

        merged = {

            "documents": docs

        }

        return merged