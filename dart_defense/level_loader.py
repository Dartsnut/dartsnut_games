import json
import os
import re
from typing import Any, Dict, List


def natural_level_sort_key(stem: str) -> tuple:
    """Sort key so e.g. level2 orders before level10."""
    m = re.match(r"^(.+?)(\d+)$", stem)
    if m:
        return (m.group(1).lower(), int(m.group(2)))
    return (stem.lower(), -1)


def list_level_names() -> List[str]:
    """Return level ids (JSON stems) under levels/, ordered numerically by trailing digits."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    levels_dir = os.path.join(base_dir, "levels")
    if not os.path.isdir(levels_dir):
        return []
    names: List[str] = []
    for entry in os.listdir(levels_dir):
        if entry.lower().endswith(".json"):
            names.append(os.path.splitext(entry)[0])
    names.sort(key=natural_level_sort_key)
    return names


def load_level(name: str = "level1") -> Dict[str, Any]:
    """Load a level JSON file from the local levels directory."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    level_path = os.path.join(base_dir, "levels", f"{name}.json")
    with open(level_path, "r", encoding="utf-8") as f:
        return json.load(f)



