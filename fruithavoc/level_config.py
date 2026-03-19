"""Level configuration management."""

import json
import os


# Default level configurations
DEFAULT_CONFIGS = {
    1: {
        "bomb_probability": 0.03,
        "fruit_drop_speed": 0.3,
        "total_fruits": 15,
        "fruit_spawn_interval": 1.2,
        "fruit_scale": 2.0,
    },
    2: {
        "bomb_probability": 0.05,
        "fruit_drop_speed": 0.4,
        "total_fruits": 18,
        "fruit_spawn_interval": 1.0,
        "fruit_scale": 1.875,
    },
    3: {
        "bomb_probability": 0.07,
        "fruit_drop_speed": 0.5,
        "total_fruits": 20,
        "fruit_spawn_interval": 0.9,
        "fruit_scale": 1.75,
    },
    4: {
        "bomb_probability": 0.1,
        "fruit_drop_speed": 0.6,
        "total_fruits": 22,
        "fruit_spawn_interval": 0.8,
        "fruit_scale": 1.625,
    },
    5: {
        "bomb_probability": 0.12,
        "fruit_drop_speed": 0.7,
        "total_fruits": 25,
        "fruit_spawn_interval": 0.7,
        "fruit_scale": 1.5,
    },
    6: {
        "bomb_probability": 0.15,
        "fruit_drop_speed": 0.8,
        "total_fruits": 28,
        "fruit_spawn_interval": 0.6,
        "fruit_scale": 1.375,
    },
    7: {
        "bomb_probability": 0.18,
        "fruit_drop_speed": 0.9,
        "total_fruits": 30,
        "fruit_spawn_interval": 0.5,
        "fruit_scale": 1.25,
    },
    8: {
        "bomb_probability": 0.2,
        "fruit_drop_speed": 1.0,
        "total_fruits": 32,
        "fruit_spawn_interval": 0.5,
        "fruit_scale": 1.125,
    },
    9: {
        "bomb_probability": 0.25,
        "fruit_drop_speed": 1.1,
        "total_fruits": 35,
        "fruit_spawn_interval": 0.4,
        "fruit_scale": 1.0,
    },
}


def get_level_config(level_number, base_dir=None):
    """Get configuration for a specific level.
    
    Args:
        level_number: Level number (1-9)
        base_dir: Base directory of the game (optional, for loading JSON files)
        
    Returns:
        dict: Level configuration dictionary
    """
    # Try to load from JSON file if base_dir is provided
    if base_dir:
        levels_dir = os.path.join(base_dir, "levels")
        json_path = os.path.join(levels_dir, f"{level_number}.json")
        if os.path.exists(json_path):
            try:
                with open(json_path, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass  # Fall back to defaults
    
    # Return default config
    return DEFAULT_CONFIGS.get(level_number, DEFAULT_CONFIGS[1]).copy()
