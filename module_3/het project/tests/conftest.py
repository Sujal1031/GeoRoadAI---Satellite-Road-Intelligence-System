"""
Pytest configuration and shared fixtures for GeoRoadAI.
"""

from pathlib import Path
import pytest

from georoadai.config.schema import PipelineConfig


@pytest.fixture
def default_config() -> PipelineConfig:
    """Fixture providing default pipeline configuration."""
    return PipelineConfig()


@pytest.fixture
def temp_output_dir(tmp_path: Path) -> Path:
    """Fixture providing a clean temporary output directory."""
    out_dir = tmp_path / "georoad_outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir
