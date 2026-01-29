from dataclasses import dataclass, field
from pathlib import Path
import importlib.util

@dataclass
class CardConfig:
    width: int = 744
    height: int = 1039
    cols: int = 4
    dpi:  int = 300
    filters: dict = field(default_factory=dict)

def load_template_config(template_path: Path) -> CardConfig:
    config_path = template_path / "config.py"

    if not config_path.exists():
        return CardConfig()

    spec = importlib.util.spec_from_file_location("template_config", config_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return CardConfig(
        width=getattr(module, "width", 744),
        height=getattr(module, "height", 1029),
        cols=getattr(module, "cols", 4),
        dpi=getattr(module, "dpi", 300),
        filters=getattr(module, "filters", {}),
    )