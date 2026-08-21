"""
Configuration loader and validator for GeoRoadAI.
"""

from pathlib import Path
from typing import Any, Dict, Optional, Union
import yaml

from georoadai.config.schema import PipelineConfig


def load_config(config_path: Optional[Union[str, Path]] = None, overrides: Optional[Dict[str, Any]] = None) -> PipelineConfig:
    """
    Load pipeline configuration from a YAML file, apply optional dictionary overrides,
    and validate via Pydantic schema.
    """
    data: Dict[str, Any] = {}
    if config_path is not None:
        path = Path(config_path)
        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {path}")
        with open(path, "r", encoding="utf-8") as f:
            yaml_data = yaml.safe_load(f)
            if yaml_data:
                data.update(yaml_data)

    if overrides:
        for key, value in overrides.items():
            if isinstance(value, dict) and key in data and isinstance(data[key], dict):
                data[key].update(value)
            else:
                data[key] = value

    return PipelineConfig(**data)


def save_config(config: PipelineConfig, output_path: Union[str, Path]) -> None:
    """Save a PipelineConfig object to a YAML file."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.dump(config.model_dump(mode="json"), f, default_flow_style=False, sort_keys=False)
