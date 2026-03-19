import json
import os
from typing import Any, Dict


def load_level(name: str = "level1") -> Dict[str, Any]:
    """Load a level JSON file from the local levels directory."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    level_path = os.path.join(base_dir, "levels", f"{name}.json")
    with open(level_path, "r", encoding="utf-8") as f:
        return json.load(f)



