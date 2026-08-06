"""EasyOCR adapter with a process-wide, lazily-created reader."""

import logging
from threading import Lock

LOGGER = logging.getLogger(__name__)


class EasyOCRReader:
    """Read package declarations with EasyOCR and a RapidOCR fallback."""

    _reader = None
    _rapid_reader = None
    _reader_lock = Lock()

    def __init__(self, languages: list[str] | None = None, gpu: bool = False):
        self.languages = languages or ["en"]
        self.gpu = gpu
        self.last_engine = ""

    def extract_text(self, image_path: str) -> str:
        """Return joined OCR text; callers receive a per-image error on failure."""
        errors = []
        try:
            results = self._get_reader().readtext(
                image_path, detail=1, paragraph=True, contrast_ths=0.05,
                adjust_contrast=0.7, mag_ratio=1.5,
            )
            self.last_engine = "EasyOCR"
            return "\n".join(str(item[1]).strip() for item in results if len(item) >= 2 and str(item[1]).strip())
        except Exception as error:
            LOGGER.warning("EasyOCR failed for %s: %s", image_path, error)
            errors.append(f"EasyOCR: {error}")

        try:
            result, _ = self._get_rapid_reader()(image_path)
            self.last_engine = "RapidOCR"
            return "\n".join(str(line[1]).strip() for line in (result or []) if len(line) >= 2 and str(line[1]).strip())
        except Exception as error:
            LOGGER.warning("RapidOCR failed for %s: %s", image_path, error)
            errors.append(f"RapidOCR: {error}")
            raise RuntimeError(f"OCR unavailable for this image ({'; '.join(errors)})") from error

    def extract_images(self, image_paths: list[str]) -> list[dict[str, str]]:
        """Read each processed image and return source-path/text records."""
        return [{"image": path, "text": self.extract_text(path)} for path in image_paths]

    def _get_reader(self):
        if self.__class__._reader is None:
            with self.__class__._reader_lock:
                if self.__class__._reader is None:
                    try:
                        import easyocr
                        self.__class__._reader = easyocr.Reader(self.languages, gpu=self.gpu, verbose=False)
                    except ImportError as error:
                        raise RuntimeError("EasyOCR is not installed. Install backend requirements before using OCR.") from error
        return self.__class__._reader

    def _get_rapid_reader(self):
        if self.__class__._rapid_reader is None:
            with self.__class__._reader_lock:
                if self.__class__._rapid_reader is None:
                    try:
                        from rapidocr_onnxruntime import RapidOCR
                        self.__class__._rapid_reader = RapidOCR()
                    except ImportError as error:
                        raise RuntimeError("RapidOCR is not installed.") from error
        return self.__class__._rapid_reader
