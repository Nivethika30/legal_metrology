"""OpenCV transformations that improve text recognition on package images."""

import logging
from pathlib import Path

LOGGER = logging.getLogger(__name__)


class ImagePreprocessor:
    """Prepare a product image for OCR without modifying the downloaded original."""

    def __init__(self, max_width: int = 1800, minimum_long_side: int = 1000):
        self.max_width = max_width
        self.minimum_long_side = minimum_long_side

    def preprocess(self, image_path: str | Path) -> str | None:
        """Resize, denoise, threshold and sharpen an image; return its PNG path."""
        path = Path(image_path)
        try:
            import cv2
        except ImportError:
            LOGGER.warning("OpenCV is not installed; sending the original image to OCR")
            return str(path) if path.is_file() else None
        image = cv2.imread(str(path))
        if image is None:
            LOGGER.warning("OpenCV could not read image %s", path)
            return None
        try:
            image = self._resize(image)
            grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            denoised = cv2.fastNlMeansDenoising(grayscale, None, 10, 7, 21)
            thresholded = cv2.adaptiveThreshold(
                denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 8
            )
            sharpened = cv2.filter2D(thresholded, -1, self._sharpen_kernel())
            output_path = path.with_name(f"{path.stem}_processed.png")
            if not cv2.imwrite(str(output_path), sharpened):
                LOGGER.error("OpenCV could not write processed image %s", output_path)
                return None
            return str(output_path)
        except cv2.error as error:
            LOGGER.warning("Unable to preprocess image %s: %s", path, error)
            return None

    def _resize(self, image):
        height, width = image.shape[:2]
        longest = max(width, height)
        if longest >= self.minimum_long_side:
            return image
        scale = self.minimum_long_side / longest
        return cv2.resize(image, (int(width * scale), int(height * scale)), interpolation=cv2.INTER_CUBIC)

    @staticmethod
    def _sharpen_kernel():
        import numpy as np
        return np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
