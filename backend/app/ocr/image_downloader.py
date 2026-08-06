"""Safe, reusable downloading of product package images."""

import logging
import mimetypes
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse

import requests

LOGGER = logging.getLogger(__name__)


class ImageDownloader:
    """Downloads remote product images to the backend uploads directory."""

    ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp", "image/bmp", "image/tiff"}
    MAX_IMAGE_BYTES = 15 * 1024 * 1024
    # Back-of-pack labels are frequently the final Amazon gallery slides and
    # contain the legal declarations. Download the full practical gallery so
    # those views always reach OCR.
    # A compact set covers the main pack and label views without making one
    # synchronous verification wait on an entire retail gallery.
    MAX_EVIDENCE_IMAGES = 6

    def __init__(self, save_folder: str | Path | None = None, timeout: int = 10):
        backend_root = Path(__file__).resolve().parents[2]
        self.save_folder = Path(save_folder) if save_folder else backend_root / "uploads" / "images"
        self.save_folder.mkdir(parents=True, exist_ok=True)
        self.timeout = timeout

    def download_images(self, image_urls: list[str]) -> list[str]:
        """Download unique HTTP(S) image URLs and return their local paths."""
        paths: list[str] = []
        seen: set[str] = set()
        for url in image_urls or []:
            if not isinstance(url, str) or url in seen or not self._is_http_url(url):
                continue
            seen.add(url)
            try:
                path = self._download(url)
                if path:
                    paths.append(str(path))
            except requests.RequestException as error:
                LOGGER.warning("Unable to download product image %s: %s", url, error)
            except OSError as error:
                LOGGER.warning("Unable to store product image %s: %s", url, error)
        return paths

    def download_image_records(self, image_urls: list[str]) -> list[dict[str, str]]:
        """Download each unique source concurrently and retain its source identity."""
        unique_urls = list(dict.fromkeys(url for url in image_urls or [] if isinstance(url, str) and self._is_http_url(url)))[:self.MAX_EVIDENCE_IMAGES]
        records = []
        fingerprints = []
        # Image requests are independent.  Fetching the small evidence set in
        # parallel avoids adding a full network timeout for every gallery item.
        downloaded = {}
        with ThreadPoolExecutor(max_workers=min(len(unique_urls), 6) or 1) as executor:
            futures = {executor.submit(self._download, url): url for url in unique_urls}
            for future in as_completed(futures):
                url = futures[future]
                try:
                    downloaded[url] = future.result()
                except (requests.RequestException, OSError) as error:
                    LOGGER.warning("Unable to download product image %s: %s", url, error)
        # Preserve relevance ordering after concurrent downloads complete.
        for url in unique_urls:
            try:
                path = downloaded.get(url)
                if not path:
                    continue
                fingerprint = self._fingerprint(path)
                if fingerprint and any(self._similar(fingerprint, existing) for existing in fingerprints):
                    path.unlink(missing_ok=True)
                    continue
                if fingerprint:
                    fingerprints.append(fingerprint)
                records.append({"url": url, "download_path": str(path), "resolution": self._resolution(path)})
            except OSError as error:
                LOGGER.warning("Unable to download product image %s: %s", url, error)
        return records

    @staticmethod
    def _fingerprint(path: Path) -> int | None:
        """Return a small perceptual hash so visually identical CDN copies are skipped."""
        try:
            import cv2
            image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
            if image is None:
                return None
            image = cv2.resize(image, (9, 8), interpolation=cv2.INTER_AREA)
            differences = image[:, 1:] > image[:, :-1]
            return int("".join("1" if value else "0" for value in differences.flatten()), 2)
        except Exception:
            return None

    @staticmethod
    def _similar(first: int, second: int) -> bool:
        return (first ^ second).bit_count() <= 5

    @staticmethod
    def _resolution(path: Path) -> str:
        try:
            import cv2
            image = cv2.imread(str(path))
            if image is not None:
                height, width = image.shape[:2]
                return f"{width}x{height}"
        except Exception:
            pass
        return ""

    def _download(self, url: str) -> Path | None:
        headers = {"User-Agent": "LegalMetrologyChecker/1.0"}
        with requests.get(url, stream=True, timeout=self.timeout, headers=headers) as response:
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "").split(";", 1)[0].lower()
            if content_type and content_type not in self.ALLOWED_CONTENT_TYPES:
                LOGGER.info("Skipping non-image URL %s (%s)", url, content_type)
                return None
            extension = mimetypes.guess_extension(content_type) or Path(urlparse(url).path).suffix or ".jpg"
            if extension == ".jpe":
                extension = ".jpg"
            destination = self.save_folder / f"{uuid.uuid4().hex}{extension.lower()}"
            total = 0
            with destination.open("wb") as image_file:
                for chunk in response.iter_content(chunk_size=64 * 1024):
                    total += len(chunk)
                    if total > self.MAX_IMAGE_BYTES:
                        image_file.close()
                        destination.unlink(missing_ok=True)
                        LOGGER.warning("Skipping oversized product image %s", url)
                        return None
                    image_file.write(chunk)
            return destination

    @staticmethod
    def _is_http_url(url: str) -> bool:
        return urlparse(url).scheme in {"http", "https"}
