"""
Base Image Enhancement interface for GeoRoadAI.
Ensures all restorative image filters are applied symmetrically across multi-temporal pairs.
"""

from abc import ABC, abstractmethod
from typing import Optional, Tuple
import numpy as np


class BaseEnhancer(ABC):
    """Abstract base class for restorative image enhancement."""

    @abstractmethod
    def enhance_image(self, rgb_image: np.ndarray) -> np.ndarray:
        """
        Enhance a single image array (H, W, C) in uint8 or float32.
        Returns:
            Restored array of shape (H, W, C).
        """
        pass
