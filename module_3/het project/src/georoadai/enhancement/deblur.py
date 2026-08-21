"""
Deblurring and Edge-Sharpness Restoration Engine for GeoRoadAI.
"""

import cv2
import numpy as np
from georoadai.enhancement.base import BaseEnhancer


class UnsharpMaskDeblurrer(BaseEnhancer):
    """
    Unsharp masking edge restoration for optical satellite imagery.
    """

    def __init__(self, kernel_size: int = 5, sigma: float = 1.0, amount: float = 1.25, threshold: int = 0):
        self.kernel_size = kernel_size
        self.sigma = sigma
        self.amount = amount
        self.threshold = threshold

    def enhance_image(self, rgb_image: np.ndarray) -> np.ndarray:
        if rgb_image.dtype != np.uint8:
            img_u8 = np.clip(rgb_image, 0, 255).astype(np.uint8)
        else:
            img_u8 = rgb_image

        blurred = cv2.GaussianBlur(img_u8, (self.kernel_size, self.kernel_size), self.sigma)
        sharpened = float(self.amount + 1) * img_u8.astype(np.float32) - float(self.amount) * blurred.astype(np.float32)
        sharpened = np.clip(sharpened, 0, 255).astype(np.uint8)

        if self.threshold > 0:
            low_contrast_mask = np.abs(img_u8 - blurred) < self.threshold
            np.copyto(sharpened, img_u8, where=low_contrast_mask)

        return sharpened
