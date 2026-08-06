import json
import re
from urllib.parse import urlparse, urlunparse

from bs4 import BeautifulSoup

from app.normalizer.product_normalizer import ProductNormalizer
from app.scraper.base_scraper import BaseScraper
from app.scraper.scraper_factory import ScraperFactory


class UniversalScraper:
    """Extract product facts from rendered HTML, not just the initially served DOM."""

    def __init__(self):
        self.base_scraper = BaseScraper()

    SELECTORS = {
        "amazon": {
            "title": ("#productTitle", "h1"),
            "price": ("#corePriceDisplay_desktop_feature_div .a-offscreen", ".a-price .a-offscreen", ".a-price-whole"),
            "brand": ("#bylineInfo", "#productOverview_feature_div th"),
            "description": ("#feature-bullets", "#productDescription", "#productDetails_detailBullets_sections1", "#detailBullets_feature_div", "#productFactsDesktopExpander", "#productFactsDesktop"),
        },
        "flipkart": {
            "title": (".VU-ZEz", ".B_NuCI", "h1"),
            "price": (".Nx9bqj", ".CEmiEU .hl05eU", "div[class*='Nx9bqj']"),
            "brand": (".mEh187", "a[href*='/search?q=']"),
            "description": (".yN+eNk", "._1mXcCf", "._2418kt", "section"),
        },
    }
    GENERIC = {
        "title": ("h1", "meta[property='og:title']", "meta[name='twitter:title']", "title"),
        "price": ("[itemprop='price']", "meta[itemprop='price']", "meta[property='product:price:amount']"),
        "brand": ("[itemprop='brand']", "meta[name='brand']"),
        "description": ("[itemprop='description']", "meta[name='description']", "meta[property='og:description']"),
    }
    # A declaration label is commonly a later image in an Amazon gallery (the
    # first images are usually product/lifestyle shots). Keep the complete,
    # ranked gallery here; the downloader performs the final capped selection.
    # Amazon commonly places the back-of-pack label near the end of a gallery.
    # Retain the complete practical gallery rather than stopping before it.
    MAX_EVIDENCE_IMAGES = 6
    REJECTED_IMAGE_TOKENS = ("banner", "promo", "promotion", "advert", "ad-", "carousel", "thumbnail", "thumb", "lifestyle", "recommend", "related", "accessory", "sprite", "logo", "icon")
    PACKAGE_IMAGE_TOKENS = ("package", "pack", "label", "back", "front", "declaration", "ingredient", "nutrition", "detail", "zoom", "main")

    @staticmethod
    def _unescape_image_url(url: str) -> str:
        """Normalise URLs embedded in Amazon's JavaScript data blocks."""
        return (url.replace("\\\\u0026", "&").replace("\\u0026", "&")
                   .replace("\\\\/", "/").replace("\\/", "/"))

    @classmethod
    def _amazon_gallery_images(cls, soup):
        """Read every image from Amazon's colour/gallery JSON, including zooms."""
        images = []
        for script in soup.select("script"):
            text = script.string or script.get_text() or ""
            if "colorImages" not in text and "ImageBlockATF" not in text:
                continue
            # The JSON-like state can vary between desktop/mobile Amazon pages.
            # Image URLs are stable in all variants, so retain them directly.
            matches = re.findall(r'https?:(?:\\/|/){2}[^"\'\s]+?\.(?:jpe?g|png|webp)(?:[^"\'\s]*)', text, re.I)
            images.extend(cls._unescape_image_url(match) for match in matches)
        return images

    @staticmethod
    def _text(soup, selectors, join_all=False):
        values = []
        for selector in selectors:
            try:
                nodes = soup.select(selector)
            except Exception:
                continue
            for node in nodes if join_all else nodes[:1]:
                value = node.get("content") or node.get("value") or node.get_text(" ", strip=True)
                if value and value not in values:
                    values.append(value)
            if values and not join_all:
                break
        return " ".join(values)

    @staticmethod
    def _json_ld_product(soup):
        """Return the first Product object advertised by schema.org JSON-LD."""
        def walk(value):
            if isinstance(value, dict):
                type_value = value.get("@type", "")
                if type_value == "Product" or (isinstance(type_value, list) and "Product" in type_value):
                    return value
                for child in value.values():
                    found = walk(child)
                    if found:
                        return found
            elif isinstance(value, list):
                for child in value:
                    found = walk(child)
                    if found:
                        return found
            return {}

        for script in soup.select("script[type='application/ld+json']"):
            try:
                found = walk(json.loads(script.string or script.get_text()))
                if found:
                    return found
            except (TypeError, ValueError):
                continue
        return {}

    @staticmethod
    def _schema_value(product, key):
        value = product.get(key, "")
        if isinstance(value, dict):
            return value.get("name", "")
        if isinstance(value, list):
            return " ".join(str(item) for item in value)
        return str(value) if value is not None else ""

    @staticmethod
    def _image_identity(url: str) -> str:
        """Return a site-agnostic identity after removing common CDN resize tokens."""
        path = urlparse(url).path
        # Amazon's image identifier is stable before its resize/edit suffixes.
        path = re.sub(r"\._(?:S[XL]\d+|SS\d+|AC_[A-Z0-9_,.-]+|UL\d+|UX\d+|SY\d+|CR\d+[^.]*)_\.", ".", path, flags=re.I)
        path = re.sub(r"(?:[-_](?:\d{2,5}x\d{2,5}|w\d{2,5}|h\d{2,5}|thumb|thumbnail|small|medium|large))+(?=\.[a-z0-9]+$)", "", path, flags=re.I)
        return path.lower()

    @staticmethod
    def _image_size_score(url: str) -> int:
        numbers = [int(number) for number in re.findall(r"(?:SX|SL|SS|UL|UX|SY|w|h)(\d{2,5})", url, re.I)]
        return max(numbers, default=0)

    @classmethod
    def _deduplicate_images(cls, urls):
        """Keep one highest-resolution URL for each canonical image identity."""
        selected = {}
        for url in urls:
            if not isinstance(url, str) or not url.startswith(("http://", "https://")):
                continue
            identity = cls._image_identity(url)
            if identity not in selected or cls._image_size_score(url) > cls._image_size_score(selected[identity]):
                selected[identity] = url
        return list(selected.values())

    @classmethod
    def _is_candidate_image(cls, url: str) -> bool:
        lowered = url.lower()
        return not any(token in lowered for token in cls.REJECTED_IMAGE_TOKENS)

    @classmethod
    def _image_relevance_score(cls, url: str, primary_image: str) -> tuple[int, int]:
        lowered = url.lower()
        package_signals = sum(token in lowered for token in cls.PACKAGE_IMAGE_TOKENS)
        primary_bonus = 100 if url == primary_image else 0
        return primary_bonus + package_signals * 10 + cls._image_size_score(url), cls._image_size_score(url)

    @classmethod
    def _product_images(cls, soup, schema, primary_image=""):
        """Collect embedded gallery sources and deduplicate resized CDN variants."""
        images = []
        schema_images = schema.get("image", []) if isinstance(schema, dict) else []
        if isinstance(schema_images, (str, dict)):
            schema_images = [schema_images]
        for image in schema_images if isinstance(schema_images, list) else []:
            if isinstance(image, dict):
                image = image.get("url", "")
            if isinstance(image, str) and image.startswith(("http://", "https://")):
                images.append(image)
        for image in soup.select("img[data-a-dynamic-image]"):
            try:
                images.extend(source for source in json.loads(image["data-a-dynamic-image"]).keys() if source.startswith(("http://", "https://")))
            except (KeyError, TypeError, ValueError):
                continue
        images.extend(cls._amazon_gallery_images(soup))
        if primary_image:
            images.insert(0, primary_image)
        candidates = [url for url in cls._deduplicate_images(images) if cls._is_candidate_image(url)]
        candidates.sort(key=lambda url: cls._image_relevance_score(url, primary_image), reverse=True)
        return candidates[:cls.MAX_EVIDENCE_IMAGES]

    @staticmethod
    def _labelled_details(soup):
        """Convert retailer detail tables/bullets into stable `Label: value` text."""
        details = []
        for row in soup.select("#productDetails tr, [id^='productDetails_'] tr, #productFactsDesktop tr, #productFactsMobile tr"):
            cells = row.select("th, td")
            if len(cells) >= 2:
                label = cells[0].get_text(" ", strip=True)
                value = cells[1].get_text(" ", strip=True)
                if label and value:
                    details.append(f"{label}: {value}")

        for item in soup.select("#detailBullets_feature_div li, #detailBullets_feature_div .a-list-item"):
            label_node = item.select_one(".a-text-bold")
            if not label_node:
                continue
            label = label_node.get_text(" ", strip=True).rstrip(":")
            value = item.get_text(" ", strip=True)
            if label and value:
                value = value[len(label):].lstrip(" :") if value.startswith(label) else value
                if value:
                    details.append(f"{label}: {value}")

        # The separator survives text normalisation and provides a hard boundary
        # between adjacent table fields for the regex declaration extractor.
        return " | ".join(dict.fromkeys(details))

    def scrape(self, url):
        url = self._canonical_product_url(url)
        platform = ScraperFactory.detect_platform(url)
        if platform == "unknown":
            return {"success": False, "message": "Website not supported"}

        page_data = self.base_scraper.get_page_source(url)
        if not page_data or not page_data.get("html"):
            return {"success": False, "message": "Unable to load webpage"}

        soup = BeautifulSoup(page_data["html"], "lxml")
        schema = self._json_ld_product(soup)
        selectors = self.SELECTORS.get(platform, self.GENERIC)

        def value(field, schema_key=None):
            return (self._text(soup, selectors.get(field, ()), join_all=field == "description")
                    or self._text(soup, self.GENERIC[field], join_all=field == "description")
                    or self._schema_value(schema, schema_key or field))

        offers = schema.get("offers", {}) if isinstance(schema, dict) else {}
        if isinstance(offers, list):
            offers = offers[0] if offers else {}
        price_from_schema = str(offers.get("price", "")) if isinstance(offers, dict) else ""
        rendered_text = page_data.get("visible_text", "")
        labelled_details = self._labelled_details(soup)
        primary_image = page_data.get("image", "") or self._schema_value(schema, "image")
        product = {
            "platform": platform,
            "url": page_data.get("url", url),
            "image": primary_image,
            "images": self._product_images(soup, schema, primary_image),
            "title": value("title", "name"),
            "brand": value("brand"),
            "price": value("price") or price_from_schema,
            "description": value("description"),
            # This is the extraction source for legal declarations: it includes
            # sections made visible by the browser interaction above.
            "listing_text": " | ".join(filter(None, (labelled_details, rendered_text))),
        }
        normalized = ProductNormalizer.normalize(product)
        normalized.update({"url": product["url"], "image": product["image"], "images": product["images"], "success": True})
        return normalized

    @staticmethod
    def _canonical_product_url(url: str) -> str:
        """Remove tracking query strings that frequently trigger retailer bot checks."""
        parsed = urlparse(url)
        if "amazon." not in parsed.netloc.lower():
            return url
        asin = re.search(r"/(?:dp|gp/product)/([A-Z0-9]{10})(?:[/?]|$)", parsed.path, re.IGNORECASE)
        if not asin:
            return url
        return urlunparse((parsed.scheme, parsed.netloc, f"/dp/{asin.group(1)}", "", "", ""))
