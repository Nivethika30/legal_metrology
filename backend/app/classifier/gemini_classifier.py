import os
import json

import google.generativeai as genai

from dotenv import load_dotenv

load_dotenv()

genai.configure(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = genai.GenerativeModel("gemini-2.5-flash")


class GeminiClassifier:

    @staticmethod
    def classify(product):

        prompt = f"""

You are an expert product classifier.

Classify the following product into ONE category.

Available Categories:

- Electronics
- Cosmetics
- Food
- Medicine
- Textile
- Toys
- Household
- Grocery

Product Title:
{product.get("title")}

Brand:
{product.get("brand")}

Description:
{product.get("description")}

Return ONLY JSON.

Example:

{{
"category":"Cosmetics",
"subcategory":"Sunscreen",
"confidence":"High"
}}

"""

        response = model.generate_content(prompt)

        try:

            result = json.loads(
                response.text
            )

        except:

            result = {

                "category":"Unknown",

                "subcategory":"Unknown",

                "confidence":"Low"

            }

        return result