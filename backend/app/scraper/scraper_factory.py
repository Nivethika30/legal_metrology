from urllib.parse import urlparse


class ScraperFactory:

    @staticmethod
    def detect_platform(url: str):

        domain = urlparse(url).netloc.lower()

        if "amazon" in domain:
            return "amazon"

        elif "flipkart" in domain:
            return "flipkart"

        elif "myntra" in domain:
            return "myntra"

        elif "ajio" in domain:
            return "ajio"

        elif "meesho" in domain:
            return "meesho"

        elif "nykaa" in domain:
            return "nykaa"

        elif "croma" in domain:
            return "croma"

        elif "reliancedigital" in domain:
            return "reliance"

        else:
            return "unknown"