"""Map physical dart slot index to elemental VFX key (mirrors mathdarts/dart_colors layout)."""

# Same as mathdarts: slots cycle [blue, red, green, yellow] per group of four darts.
# COLOR_NAMES index: 0 red, 1 yellow, 2 green, 3 blue
DART_TO_COLOR_INDEX = [3, 0, 2, 1]

COLOR_NAMES = ["red", "yellow", "green", "blue"]

# Dart board color -> hit effect element / sheet
COLOR_TO_ELEMENT = {
    "red": "arrow",
    "yellow": "fire",
    "green": "poison",
    "blue": "frost",
}


def element_key_for_dart_index(dart_index: int) -> str:
    """Return element id for VFX: arrow | fire | poison | frost."""
    color_index = DART_TO_COLOR_INDEX[dart_index % 4]
    name = COLOR_NAMES[color_index]
    return COLOR_TO_ELEMENT[name]
