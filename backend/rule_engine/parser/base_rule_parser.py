import os
import re
import json
import pdfplumber


class BaseRuleParser:

    def __init__(self):

        self.pdf_path = "rules/base/base_rules_2011.pdf"

        self.output_path = "rules/parsed/base_rules.json"

        os.makedirs("rules/parsed", exist_ok=True)

    # ----------------------------------------------------
    # Extract PDF Text
    # ----------------------------------------------------

    def extract_text(self):

        text = ""

        with pdfplumber.open(self.pdf_path) as pdf:

            for page in pdf.pages:

                page_text = page.extract_text()

                if page_text:

                    text += page_text + "\n"

        return text

    # ----------------------------------------------------
    # Clean Text
    # ----------------------------------------------------

    def clean_text(self, text):

        text = text.replace("\r", "\n")
        text = text.replace("\t", " ")

        text = re.sub(r"\n{2,}", "\n", text)
        text = re.sub(r"[ ]{2,}", " ", text)

        return text.strip()

    # ----------------------------------------------------
    # Split Rules
    # ----------------------------------------------------

    def split_rules(self, text):

        pattern = r"(?=\n\d+\.\s)"

        sections = re.split(pattern, text)

        rules = []

        for section in sections:

            section = section.strip()

            if len(section) < 50:
                continue

            first_line = section.split("\n")[0]

            match = re.match(r"(\d+)\.\s*(.*)", first_line)

            if not match:
                continue

            rule_number = f"Rule {match.group(1)}"

            title = match.group(2).strip()

            rules.append({

                "rule_number": rule_number,

                "title": title,

                "content": section

            })

        return rules

    # ----------------------------------------------------
    # Save JSON
    # ----------------------------------------------------

    def save_json(self, rules):

        data = {

            "document_type": "BASE_RULE",

            "document_name": "Legal Metrology (Packaged Commodities) Rules, 2011",

            "total_rules": len(rules),

            "rules": rules

        }

        with open(

            self.output_path,

            "w",

            encoding="utf-8"

        ) as file:

            json.dump(

                data,

                file,

                indent=4,

                ensure_ascii=False

            )

        print(f"\n✅ Saved : {self.output_path}")

    # ----------------------------------------------------
    # Execute
    # ----------------------------------------------------

    def execute(self):

        text = self.extract_text()

        text = self.clean_text(text)

        rules = self.split_rules(text)

        print(f"\nTotal Rules Found : {len(rules)}")

        self.save_json(rules)