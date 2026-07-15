import os
import json

from rule_engine.extractor.rule_change_extractor import RuleChangeExtractor

extractor = RuleChangeExtractor()

folder = "rules/parsed"

for file in os.listdir(folder):

    if not file.endswith(".json"):
        continue

    path = os.path.join(folder, file)

    with open(path, "r", encoding="utf-8") as f:

        document = json.load(f)

    print("=" * 80)
    print(document["document_name"])
    print("=" * 80)

    # Join all extracted rule text
    text = ""

    for rule in document.get("rules", []):

        text += rule["content"] + "\n"

    if not text.strip():

        print("No rule text found.")
        continue

    result = extractor.extract(text)

    print(json.dumps(result, indent=4))