from bs4 import BeautifulSoup

from app.scraper.base_scraper import BaseScraper
from app.scraper.scraper_factory import ScraperFactory
from app.normalizer.product_normalizer import ProductNormalizer


class UniversalScraper:

    def __init__(self):

        self.base_scraper = BaseScraper()

        self.selectors = {

            "amazon": {

                "title": "#productTitle",

                "price": ".a-price-whole",

                "brand": "#bylineInfo",

                "description": "#feature-bullets"

            },

            "flipkart": {

                "title": ".VU-ZEz",

                "price": ".Nx9bqj",

                "brand": ".mEh187",

                "description": ".yN+eNk"

            }

        }

    def get_text(self, soup, selector):

        try:

            element = soup.select_one(selector)

            if element:

                return element.get_text(
                    separator=" ",
                    strip=True
                )

        except Exception:

            pass

        return ""

    def scrape(self, url):

        # Detect platform
        platform = ScraperFactory.detect_platform(url)

        if platform == "unknown":

            return {

                "success": False,

                "message": "Website not supported"

            }

        # Load webpage using Playwright
        html = self.base_scraper.get_page_source(url)

        if not html:

            return {

                "success": False,

                "message": "Unable to load webpage"

            }

        # Parse HTML
        soup = BeautifulSoup(html, "lxml")

        selector = self.selectors.get(platform)

        if selector is None:

            return {

                "success": False,

                "message": "Selectors not available"

            }

        # Extract fields
        product = {

            "platform": platform,

            "title": self.get_text(
                soup,
                selector["title"]
            ),

            "brand": self.get_text(
                soup,
                selector["brand"]
            ),

            "price": self.get_text(
                soup,
                selector["price"]
            ),

            "description": self.get_text(
                soup,
                selector["description"]
            )

        }

        # Normalize
        normalized_product = ProductNormalizer.normalize(product)

        normalized_product["success"] = True

        return normalized_product