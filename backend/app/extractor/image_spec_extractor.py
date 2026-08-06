"""Extract structured technical specifications from OCR poster text."""

import re


class ImageSpecExtractor:
    """Conservative regex extraction for electronics specification posters."""

    POSTER_MARKERS = (
        "ram", "storage", "processor", "display", "battery", "operating system",
        "windows", "dimensions", "weight", "ports", "ssd", "intel", "amd",
    )

    PATTERNS = {
        "ram": r"\b(?:ram\s*[:\-]?\s*)?(\d{1,3}\s*(?:gb|tb)\s*(?:ddr\d)?\s*ram)\b",
        "storage": r"\b(?:(?:storage|ssd|hdd)\s*[:\-]?\s*)?(\d{1,3}\s*(?:gb|tb)\s*(?:ssd|hdd|storage))\b",
        "processor": r"\b((?:intel\s+)?(?:core\s+)?i[3-9][\w\- ]*|amd\s+ryzen\s*[\w\- ]+|apple\s+m[1-9][\w\- ]*)\b",
        "display_size": r"\b(\d{1,2}(?:\.\d)?\s*(?:inch|inches|\"))\s*(?:display|screen|fhd|hd|oled|ips)?\b",
        "operating_system": r"\b(windows\s*(?:10|11)(?:\s+(?:home|pro))?|macos(?:\s+[\w.]+)?|chrome\s*os|android\s*\d*(?:\.\d+)?)\b",
        "weight": r"\b(?:weight\s*[:\-]?\s*)?(\d+(?:\.\d+)?\s*(?:kg|g|grams?|lb|lbs))\b",
        "dimensions": r"\b(?:dimensions?|size)\s*[:\-]?\s*(\d+(?:\.\d+)?\s*(?:mm|cm|in|inch)\s*[x×]\s*\d+(?:\.\d+)?\s*(?:mm|cm|in|inch)(?:\s*[x×]\s*\d+(?:\.\d+)?\s*(?:mm|cm|in|inch))?)",
        "battery": r"\b(?:battery\s*[:\-]?\s*)?(\d{2,3}\s*(?:wh|mah)|up\s+to\s+\d+(?:\.\d+)?\s*(?:hours?|hrs?))\b",
        "ports": r"\b((?:usb(?:\s*[- ]?[ac]|\s*\d(?:\.\d)?)?|hdmi|thunderbolt|type\s*[- ]?c)(?:\s*(?:,|/|and)\s*(?:usb(?:\s*[- ]?[ac]|\s*\d(?:\.\d)?)?|hdmi|thunderbolt|type\s*[- ]?c))*)\b",
    }

    @classmethod
    def is_spec_poster(cls, text: str) -> bool:
        words = set(re.findall(r"[a-z]+", (text or "").lower()))
        return sum(marker in " ".join(words) for marker in cls.POSTER_MARKERS) >= 2

    @classmethod
    def extract(cls, text: str) -> dict[str, str]:
        clean_text = re.sub(r"\s+", " ", text or "")
        extracted = {}
        for field, pattern in cls.PATTERNS.items():
            match = re.search(pattern, clean_text, re.IGNORECASE)
            if match:
                extracted[field] = match.group(1).strip()
        return extracted
