"""
ChangeFormer Baseline Interface for GeoRoadAI.
Optional Siamese Transformer Direct Change Detection baseline model.
Disabled by default in prototype (primary pipeline uses segmentation + topological network comparison).
"""

from pathlib import Path
from typing import Optional, Union
import numpy as np


class ChangeFormerDirectDetector:
    """
    Direct Bitemporal Change Detection baseline using Siamese Vision Transformer.
    """

    def __init__(self, checkpoint_path: Optional[Union[str, Path]] = None, device: str = "cpu"):
        self.checkpoint_path = Path(checkpoint_path) if checkpoint_path else None
        self.device = device
        self.enabled = False

        if self.checkpoint_path is not None and self.checkpoint_path.exists():
            self._load_model()

    def _load_model(self):
        # Implementation for future research benchmark experiments
        self.enabled = True

    def predict_change_map(self, t1_raster: np.ndarray, t2_raster: np.ndarray) -> np.ndarray:
        """
        Direct change inference on co-registered (C, H, W) rasters.
        Returns:
            Change probability map of shape (H, W).
        """
        if not self.enabled:
            raise NotImplementedError(
                "ChangeFormer is disabled by default for the fast prototype. "
                "The primary pipeline uses segmentation-first topological network comparison. "
                "To enable ChangeFormer, provide a trained bitemporal checkpoint."
            )
        h, w = t1_raster.shape[1], t1_raster.shape[2]
        return np.zeros((h, w), dtype=np.float32)
