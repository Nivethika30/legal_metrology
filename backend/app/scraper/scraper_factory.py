import ipaddress
from urllib.parse import urlparse


class ScraperFactory:

    @staticmethod
    def detect_platform(url: str):

        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        hostname = parsed.hostname
        if parsed.scheme not in {"http", "https"} or not hostname:
            return "unknown"
        try:
            address = ipaddress.ip_address(hostname)
            if address.is_private or address.is_loopback or address.is_link_local:
                return "unknown"
        except ValueError:
            pass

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
            return "generic"
