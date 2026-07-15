import os

from rule_engine.parser.pdf_parser import PDFParser

parser = PDFParser()

folder = "rules/downloads"

for file in os.listdir(folder):

    if file.lower().endswith(".pdf"):

        parser.parse_pdf(

            os.path.join(folder, file)

        )