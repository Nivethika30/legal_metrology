import json
import os

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

class LLMClassifier:

    CATEGORIES = (
        "Cosmetics / Personal Care", "Food", "Electrical Products", "Electronics", "Medical Devices",
        "Household Cleaning Products", "Toys", "Footwear", "Unknown",
    )

    @staticmethod
    def classify(product):

        prompt = f"""
You are an expert in Indian E-commerce and Legal Metrology.

Classify the following product into exactly one of these categories:
{", ".join(LLMClassifier.CATEGORIES)}.

Prioritise the product title and brand. Use the description and OCR text only as
supporting evidence because they may include unrelated marketplace content.
Do not classify a household cleaner as Food merely because its description names
food stains such as tea, oil, gravy, or coffee.

Product Title:
{product.get('title', '')}

Brand:
{product.get('brand', '')}

Description:
{product.get('description', '')}

Return ONLY valid JSON.

{{
    "category": "",
    "subcategory": "",
    "confidence": "",
    "reason": ""
}}
"""

        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is not configured")

        client = Groq(api_key=api_key)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0
        )

        answer = response.choices[0].message.content.strip()

        # Remove markdown code fences if present
        if answer.startswith("```"):
            answer = answer.replace("```json", "").replace("```", "").strip()

        try:
            result = json.loads(answer)
            category = str(result.get("category", "")).strip()
            if category.lower() not in {item.lower() for item in LLMClassifier.CATEGORIES}:
                raise ValueError("Groq returned a category outside the supported catalog")
            result["category"] = next(item for item in LLMClassifier.CATEGORIES if item.lower() == category.lower())
            return result
        except json.JSONDecodeError:
            return {
                "category": "Unknown",
                "subcategory": "Unknown",
                "confidence": "Low",
                "reason": answer
            }
