import json
import os

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


class LLMClassifier:

    @staticmethod
    def classify(product):

        prompt = f"""
You are an expert in Indian E-commerce and Legal Metrology.

Classify the following product.

Product Title:
{product['title']}

Brand:
{product['brand']}

Description:
{product['description']}

Return ONLY valid JSON.

{{
    "category": "",
    "subcategory": "",
    "confidence": "",
    "reason": ""
}}
"""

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
            return json.loads(answer)
        except json.JSONDecodeError:
            return {
                "category": "Unknown",
                "subcategory": "Unknown",
                "confidence": "Low",
                "reason": answer
            }