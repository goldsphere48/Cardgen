from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass
class CardConfig:
    width: float = 63.0   # mm
    height: float = 88.0  # mm
    dpi: int = 300


def load_template_config(template_path: Path) -> CardConfig:
    config_file = template_path / "config.yaml"

    if not config_file.exists():
        return CardConfig()

    data = yaml.safe_load(config_file.read_text(encoding="utf-8")) or {}

    return CardConfig(**{k: v for k, v in data.items() if k in CardConfig.__dataclass_fields__})
