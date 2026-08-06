"""Independent, failure-tolerant package-image OCR workflow."""

import logging
import time

from app.extractor.image_entity_extractor import ImageEntityExtractor
from app.extractor.image_spec_extractor import ImageSpecExtractor
from app.extractor.vision_declaration_extractor import VisionDeclarationExtractor
from app.ocr.easyocr_reader import EasyOCRReader
from app.ocr.image_downloader import ImageDownloader
from app.ocr.image_preprocessor import ImagePreprocessor

LOGGER = logging.getLogger(__name__)


class OCRPipeline:
    """Download, preprocess and read every product image without batch failure."""

    # Leave time for page rendering and downloads while keeping the complete
    # synchronous verification safely below the five-minute client limit.
    MAX_PROCESS_SECONDS = 120

    def __init__(self, downloader=None, preprocessor=None, reader=None):
        self.downloader = downloader or ImageDownloader()
        self.preprocessor = preprocessor or ImagePreprocessor()
        self.reader = reader or EasyOCRReader()

    def process(self, images: list) -> list[dict]:
        """Return one OCR result per image, keyed to its original URL."""
        records = images or []
        if records and isinstance(records[0], str):
            records = self.downloader.download_image_records(records)
        if not records:
            return []
        # EasyOCR's model object is not thread-safe during initialisation, so
        # images are processed sequentially. Return usable evidence collected
        # so far if a particularly large gallery reaches the time budget.
        started = time.monotonic()
        results = []
        for record in records:
            if time.monotonic() - started >= self.MAX_PROCESS_SECONDS:
                results.append({
                    "image_url": record.get("url", ""),
                    "download_path": record.get("download_path", ""),
                    "ocr_status": "SKIPPED",
                    "status": "SKIPPED",
                    "reason": "OCR time budget reached; this image was downloaded but not scanned.",
                })
                continue
            results.append(self._process_one(record))
        # Vision requests are intentionally limited to the strongest OCR label
        # image. Calling a remote model for every gallery image was the main
        # source of verification timeouts.
        successful = [item for item in results if item.get("ocr_status") == "SUCCESS"]
        if successful:
            best = max(successful, key=lambda item: len(item.get("extracted_fields") or {}))
            vision_fields = VisionDeclarationExtractor.extract(best.get("download_path", ""))
            if vision_fields:
                if vision_fields.get("net_quantity"):
                    vision_fields["net_quantity"] = ImageEntityExtractor.normalise_net_quantity(
                        vision_fields["net_quantity"]
                    )
                vision_fields = {field: value for field, value in vision_fields.items() if value}
                best["extracted_fields"].update(vision_fields)
        return results

    def _process_one(self, record: dict) -> dict:
        source = record.get("url", "")
        original = record.get("download_path", "")
        response = {
            "image_url": source,
            "download_path": original,
            "processed_image": "",
            "raw_text": "",
            "text": "",
            "extracted_fields": {},
            "ocr_status": "FAILED",
            "status": "FAILED",
            "reason": "",
        }
        try:
            processed = self.preprocessor.preprocess(original) or original
            raw_text, engine = self._extract_best_text(original, processed)
            if not raw_text.strip():
                raise ValueError("No readable text was detected; use a clearer package-label image")
            extracted_fields = ImageEntityExtractor.extract(raw_text)
            is_spec_poster = ImageSpecExtractor.is_spec_poster(raw_text)
            if is_spec_poster:
                extracted_fields.update(ImageSpecExtractor.extract(raw_text))
            image_type = "spec_poster" if is_spec_poster else "package_label" if extracted_fields else "other"
            response.update({"processed_image": processed, "raw_text": raw_text, "text": raw_text, "extracted_fields": extracted_fields, "ocr_engine": engine, "image_type": image_type, "ocr_status": "SUCCESS", "status": "SUCCESS"})
        except Exception as error:
            LOGGER.warning("OCR failed for %s: %s", source, error)
            response["reason"] = str(error)
            response["error"] = str(error)
        return response

    def _extract_best_text(self, original: str, processed: str) -> tuple[str, str]:
        """Use the original image first; enhance only if OCR found no text.

        A second OCR pass for merely sparse text doubles the slowest part of a
        verification, while listing declarations still provide the main check.
        """
        original_error = None
        try:
            text = self.reader.extract_text(original)
            engine = self.reader.last_engine
            if text.strip() or processed == original:
                return text, engine
        except Exception as error:
            original_error = error
            text, engine = "", ""

        try:
            enhanced_text = self.reader.extract_text(processed)
            enhanced_engine = self.reader.last_engine
            if self._text_quality(enhanced_text) >= self._text_quality(text):
                return enhanced_text, enhanced_engine
            return text, engine
        except Exception as error:
            if text:
                return text, engine
            raise RuntimeError("OCR could not read either the original or enhanced image") from (original_error or error)

    @staticmethod
    def _text_quality(text: str) -> int:
        words = len([word for word in (text or "").split() if any(char.isalnum() for char in word)])
        specs = sum(marker in (text or "").lower() for marker in ImageSpecExtractor.POSTER_MARKERS)
        declarations = len(ImageEntityExtractor.extract(text or ""))
        return words + specs * 12 + declarations * 8
