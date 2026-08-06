"""Extract package declarations directly from an image with Groq vision."""

import base64
import json
import mimetypes
import os
from pathlib import Path


class VisionDeclarationExtractor:
    """Optional image-first declaration extraction with a safe empty fallback."""

    FIELDS = (
        "manufacturer", "packer", "importer", "country_of_origin", "generic_name",
        "net_quantity", "mrp", "manufacturing_date", "expiry_date", "best_before",
        "batch_number", "license_number", "customer_care", "email", "phone",
    )

    @classmethod
    def extract(cls, image_path: str) -> dict[str, str]:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key or not image_path or not Path(image_path).is_file():
            return {}
        try:
            from groq import Groq

            image = Path(image_path)
            mime_type = mimetypes.guess_type(image.name)[0] or "image/jpeg"
            encoded = base64.b64encode(image.read_bytes()).decode("ascii")
            response = Groq(api_key=api_key, timeout=15.0, max_retries=0).chat.completions.create(
                model=os.getenv("GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct"),
                temperature=0,
                response_format={"type": "json_object"},
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": cls._prompt()},
                        {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{encoded}"}},
                    ],
                }],
            )
            values = json.loads(response.choices[0].message.content or "{}")
            return {
                field: str(values.get(field, "")).strip()
                for field in cls.FIELDS
                if values.get(field) not in (None, "", "null", "N/A", "not visible")
            }
        except Exception:
            # OCR remains available when the image is unsupported, the model is
            # unavailable, or the optional vision configuration is missing.
            return {}

    @classmethod
    def _prompt(cls) -> str:
        return """Read this product package image and return ONLY a JSON object.
Extract only text that is visibly printed on the package; never infer a value.
Use these keys: manufacturer, packer, importer, country_of_origin, generic_name,
net_quantity, mrp, manufacturing_date, expiry_date, best_before, batch_number,
license_number, customer_care, email, phone. Use an empty string for absent values.
For net_quantity return only the declared package amount and unit (for example
'950 g' or '500 ml'), never nutrition values such as '40 g per serving'."""
