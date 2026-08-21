"""
Symmetric Enhancement Policy Manager for GeoRoadAI.
Enforces the critical scientific rule that enhancement must be applied symmetrically
to both BEFORE and AFTER images with identical parameters, preventing artificial change bias.
"""

from typing import Optional, Tuple
import numpy as np

from georoadai.core.types import EnhancementMethod
from georoadai.enhancement.base import BaseEnhancer
from georoadai.enhancement.denoiser import BilateralRoadDenoiser, NonLocalMeansDenoiser
from georoadai.enhancement.deblur import UnsharpMaskDeblurrer


class SymmetricEnhancementManager:
    """
    Manages and applies symmetric restorative processing across bitemporal pairs.
    """

    def __init__(self, method: EnhancementMethod = EnhancementMethod.RAW):
        self.method = method
        self.enhancer: Optional[BaseEnhancer] = self._build_enhancer(method)

    def _build_enhancer(self, method: EnhancementMethod) -> Optional[BaseEnhancer]:
        if method == EnhancementMethod.DENOISED:
            return BilateralRoadDenoiser()
        elif method == EnhancementMethod.DEBLURRED:
            return UnsharpMaskDeblurrer()
        elif method == EnhancementMethod.ENHANCED_AND_DENOISED:
            return BilateralRoadDenoiser()
        else:
            return None

    def process_bitemporal_pair(
        self, img_before: np.ndarray, img_after: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Symmetrically process Before and After images.
        """
        if self.enhancer is None or self.method == EnhancementMethod.RAW:
            return img_before, img_after

        enhanced_b = self.enhancer.enhance_image(img_before)
        enhanced_a = self.enhancer.enhance_image(img_after)
        return enhanced_b, enhanced_a
