from pathlib import Path
from cardgen.config import load_template_config

config = load_template_config(Path("templates/example"))
print(config)