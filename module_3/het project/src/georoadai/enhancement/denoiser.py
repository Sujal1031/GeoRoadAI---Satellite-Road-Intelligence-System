"""
Edge-Preserving Denoising Engine for GeoRoadAI.
Implements bilateral filtering, fast non-local means (NLM), and restorative filtering
to reduce sensor noise while strictly maintaining crisp road boundaries.
"""

from typing import Optional
import cv2
import numpy as np

from georoadai.enhancement.base import BaseEnhancer


class BilateralRoadDenoiser(BaseEnhancer):
    """
    Edge-preserving bilateral filter.
    Smooths flat background noise while maintaining sharp road shoulder gradients.
    """

    def __init__(self, d: int = 9, sigma_color: float = 75.0, sigma_space: float = 75.0):
        self.d = d
        self.sigma_color = sigma_color
        self.sigma_space = sigma_space

    def enhance_image(self, rgb_image: np.ndarray) -> np.ndarray:
        if rgb_image.dtype != np.uint8:
            p2, p98 = np.percentile(rgb_image, (1, 99))
            if p98 > p2:
                img_u8 = np.clip((rgb_image - p2) / (p98 - p2) * 255.0, 0, 255).astype(np.uint8)
            else:
                img_u8 = np.clip(rgb_image, 0, 255).astype(np.uint8)
        else:
            img_u8 = rgb_image

        if img_u8.ndim == 3 and img_u8.shape[2] >= 3:
            denoised = cv2.bilateralFilter(img_u8[:, :, :3], self.d, self.sigma_color, self.sigma_space)
        else:
            denoised = cv2.bilateralFilter(img_u8, self.d, self.sigma_color, self.sigma_space)

        return denoised


class NonLocalMeansDenoiser(BaseEnhancer):
    """
    Fast Non-Local Means (NLM) color denoiser for satellite imagery.
    """

    def __init__(self, h: float = 10.0, template_window_size: int = 7, search_window_size: int = 21):
        self.h = h
        self.template_window_size = template_window_size
        self.search_window_size = search_window_size

    def enhance_image(self, rgb_image: np.ndarray) -> np.ndarray:
        if rgb_image.dtype != np.uint8:
            img_u8 = np.clip(rgb_image, 0, 255).astype(np.uint8)
        else:
            img_u8 = rgb_image

        if img_u8.ndim == 3 and img_u8.shape[2] >= 3:
            return cv2.fastNlMeansDenoisingColored(
                img_u8[:, :, :3], None, self.h, self.h, self.template_window_size, self.search_window_size
            )
        else:
            return cv2.fastNlMeansDenoising(
                img_u8, None, self.h, self.template_window_size, self.search_window_size
            )
