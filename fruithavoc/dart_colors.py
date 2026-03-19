"""Dart color mapping utilities for fruithavoc game."""

# Colors (RGB) - matching splashgame pattern
COLORS = [
    (255, 0, 0),      # Red
    (255, 216, 0),    # Yellow
    (0, 255, 0),      # Green
    (0, 60, 255),     # Blue
]

# Color names matching COLORS order
COLOR_NAMES = ["red", "yellow", "green", "blue"]

# Map dart indices to color indices
# Physical order per group is [blue, red, green, yellow]
# COLORS order: 0: red, 1: yellow, 2: green, 3: blue
# Therefore mapping [blue, red, green, yellow] -> [3, 0, 2, 1]
DART_TO_COLOR_INDEX = [3, 0, 2, 1]

# Dictionary mapping color names to RGB tuples (for reverse lookup)
COLOR_RGB = {
    "red": COLORS[0],   # (255, 0, 0)
    "yellow": COLORS[1],   # (255, 216, 0) - yellow
    "green": COLORS[2],   # (0, 255, 0) - green
    "blue": COLORS[3],   # (0, 60, 255) - blue
}


def get_dart_color(dart_index):
    """Get the color name and RGB value for a given dart index.
    
    Args:
        dart_index: The dart index (0-11)
        
    Returns:
        tuple: (color_name, rgb) where color_name is a string and rgb is a tuple of (r, g, b)
    """
    color_index = DART_TO_COLOR_INDEX[dart_index % 4]
    return COLOR_NAMES[color_index], COLORS[color_index]
