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
    # Extract Text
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

            print(f"❌ Skipping {os.path.basename(filepath)}")
            print(e)

            return None, None

        return self.clean_text(full_text), self.clean_text(first_page)

    # ----------------------------------------------------
    # Extract Document Title
    # ----------------------------------------------------

    def extract_document_title(self, first_page):

        if not first_page:
            return "Unknown Document"

        lines = first_page.split("\n")

        title = []

        for line in lines:

            line = line.strip()

            if len(line) < 3:
                continue

            if "government of india" in line.lower():
                continue

            if "ministry" in line.lower():
                continue

            title.append(line)

            if len(title) == 3:
                break

        return " ".join(title)

    # ----------------------------------------------------
    # Split Rules
    # ----------------------------------------------------

    def split_rules(self, text):

        pattern = r"(?=Rule\s+\d+)"

        sections = re.split(pattern, text)

        rules = []

        for section in sections:

            section = section.strip()

            if len(section) < 20:
                continue

            match = re.search(r"Rule\s+\d+", section)

            if match:
                number = match.group()
            else:
                number = "Unknown"

            first_line = section.split("\n")[0]

            rules.append({

                "rule_number": number,
                "title": first_line,
                "content": section

            })

        return rules

    # ----------------------------------------------------
    # Save JSON
    # ----------------------------------------------------

    def save_json(self, data, title):

        filename = re.sub(r'[<>:"/\\|?*]', "", title)

        filename = "_".join(filename.split())

        output = os.path.join(

            self.output_folder,

            filename + ".json"

        )

        with open(output, "w", encoding="utf-8") as f:

            json.dump(

                data,

                f,

                indent=4,

                ensure_ascii=False

            )

        print(f"✅ Saved : {output}")

    # ----------------------------------------------------
    # Parse PDF
    # ----------------------------------------------------

    def parse_pdf(self, filepath):

        print(f"\n📄 Reading : {os.path.basename(filepath)}")

        text, first_page = self.extract_pdf_text(filepath)

        if text is None:
            return

        title = self.extract_document_title(first_page)

        document_type = self.detector.detect(first_page)

        rules = self.split_rules(text)

        document = {

            "document_name": title,

            "document_type": document_type,

            "source_file": os.path.basename(filepath),

            "total_rules": len(rules),

            "rules": rules

        }

        self.save_json(document, title)