import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()


class RuleChangeExtractor:

    def __init__(self):

        self.client = Groq(
            api_key=os.getenv("GROQ_API_KEY")
        )

    def extract(self, text):

        prompt = f"""
You are an expert in Indian Legal Metrology.

Analyze the legal text and return ONLY valid JSON.

Extract:

1. document_type
2. document_name
3. effective_date
4. amendment_operations

Each amendment operation must contain

operation
rule
clause
new_text

If there is no amendment, return an empty list.

Legal Text:

{text[:12000]}
"""

        response = self.client.chat.completions.create(

            model="llama-3.3-70b-versatile",

            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            temperature=0

        )

        answer = response.choices[0].message.content

        answer = answer.replace("```json", "")
        answer = answer.replace("```", "")

        return json.loads(answer)