"""
SegFormer model adapter under models/segmentation/.
"""

from georoadai.segmentation.model_adapter import DeepLearningRoadSegmenter


class SegFormerRoadSegmenter(DeepLearningRoadSegmenter):
    def __init__(self, checkpoint_path=None, device=None):
        super().__init__(architecture="segformer", checkpoint_path=checkpoint_path, device=device)
