import os
import re
import json
import pdfplumber

from rule_engine.parser.document_type_detector import DocumentTypeDetector


class PDFParser:

    def __init__(self):

        self.download_folder = "rules/downloads"
        self.output_folder = "rules/parsed"

        os.makedirs(self.output_folder, exist_ok=True)

        self.detector = DocumentTypeDetector()

    # ----------------------------------------------------
    # Clean Text
    # ----------------------------------------------------

    def clean_text(self, text):

        if not text:
            return ""

        text = text.replace("\r", "\n")
        text = text.replace("\t", " ")

        text = re.sub(r"\n{2,}", "\n", text)
        text = re.sub(r"[ ]{2,}", " ", text)

        return text.strip()

    # ----------------------------------------------------
    # Extract Text from PDF
    # ----------------------------------------------------

    def extract_pdf_text(self, filepath):

        full_text = ""
        first_page = ""

        try:

            with pdfplumber.open(filepath) as pdf:

                for index, page in enumerate(pdf.pages):

                    page_text = page.extract_text()

                    if page_text:

                        if index == 0:
                            first_page = page_text

                        full_text += page_text + "\n"

        except Exception as e:

            print(f"❌ Skipping Corrupted PDF : {os.path.basename(filepath)}")
            print(e)

            return None, None

        return self.clean_text(full_text), self.clean_text(first_page)

    # ----------------------------------------------------
    # Extract Document Title
    # ----------------------------------------------------

    def extract_document_title(self, first_page):

        if not first_page:
            return "Unknown Document"

        ignore_words = [
            "government of india",
            "ministry",
            "gazette",
            "extraordinary",
            "registered no",
            "regd.",
            "cg-dl",
            "part ii",
            "section 3"
        ]

        title = []

        for line in first_page.split("\n"):

            line = line.strip()

            if len(line) < 5:
                continue

            lower = line.lower()

            if any(word in lower for word in ignore_words):
                continue

            title.append(line)

            if len(title) == 2:
                break

        if title:
            return " ".join(title)

        return "Unknown Document"

    # ----------------------------------------------------
    # Split Rules
    # ----------------------------------------------------

    def split_rules(self, text):

        pattern = r"(?=Rule\s+\d+)"

        sections = re.split(pattern, text)

        rules = []

        for section in sections:

            section = section.strip()

            if len(section) < 30:
                continue

            match = re.search(r"Rule\s+\d+", section)

            if match:
                number = match.group()
            else:
                number = "Unknown"

            first_line = section.split("\n")[0].strip()

            rules.append({

                "rule_number": number,
                "title": first_line,
                "content": section

            })

        return rules

    # ----------------------------------------------------
    # Save JSON
    # ----------------------------------------------------

    def save_json(self, data, pdf_filename):

        filename = os.path.splitext(pdf_filename)[0] + ".json"

        output = os.path.join(
            self.output_folder,
            filename
        )

        with open(output, "w", encoding="utf-8") as file:

            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False
            )

        print(f"✅ Saved : {output}")

    # ----------------------------------------------------
    # Parse PDF
    # ----------------------------------------------------

    def parse_pdf(self, filepath):

        pdf_name = os.path.basename(filepath)

        print(f"\n📄 Reading : {pdf_name}")

        text, first_page = self.extract_pdf_text(filepath)

        if text is None:
            return

        title = self.extract_document_title(first_page)

        document_type = self.detector.detect(first_page)

        rules = self.split_rules(text)

        document = {

            "document_name": title,

            "document_type": document_type,

            "source_file": pdf_name,

            "total_rules": len(rules),

            "rules": rules

        }

        self.save_json(document, pdf_name)