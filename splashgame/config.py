"""
Configuration settings for the Splash Game.
"""

# Display settings
DISPLAY_WIDTH = 128
DISPLAY_HEIGHT = 160
PLAYFIELD_HEIGHT = 128  # Top area where splashes occur
SCOREBOARD_HEIGHT = 32  # Bottom overlay area
QUADRANT_SIZE = 64
SPLASH_GRID_SIZE = 30

# Game settings
TARGET_FPS = 30

# Colors (RGB)
COLORS = [
    (255, 0, 0),  # Red
    (255, 216, 0),  # Yellow
    (0, 255, 0),  # Green
    (0, 60, 255),  # Blue
]

# Map dart indices to color indices
# Physical order per group is [blue, red, green, yellow]
# COLORS order: 0: red, 1: yellow, 2: green, 3: blue
# Therefore mapping [blue, red, green, yellow] -> [3, 0, 2, 1]
DART_TO_COLOR_INDEX = [3, 0, 2, 1]

# Control mappings
CONTROLS = {"reset": "1", "start": "2", "pause": "3", "quit": "ESCAPE"}

# Splash grid patterns (simplified for config)
SPLASH_GRID_COUNT = 4

# Special bullet mechanism settings
SPECIAL_BULLET_RADIUS = 8
SPECIAL_BULLET_DURATION = 5.0  # seconds
SPECIAL_BULLET_SPAWN_PROBABILITY = 0.02  # 2% chance per frame (much rarer)
SPECIAL_BULLET_SPLASH_COUNT = 3  # Number of random splashes when hit
SPECIAL_BULLET_SPLASH_DELAY = 0.5  # Delay between each splash appearance (seconds)

# Explosive bullet settings
EXPLOSIVE_BULLET_RADIUS = 10  # Slightly bigger than regular bullet
EXPLOSIVE_BULLET_DURATION = 4.0  # Shorter duration for more urgency
EXPLOSIVE_BULLET_SPAWN_PROBABILITY = 0.01  # 1% chance per frame (very rare)
EXPLOSIVE_BULLET_SPLASH_MULTIPLIER = 2.0  # Makes splash twice as big

# Screen flash effect settings
SCREEN_FLASH_DURATION = 1.0  # Duration of screen flash effect in seconds
SCREEN_FLASH_COLOR = (255, 255, 255)  # White flash for retro effect

# Bomb settings
BOMB_SPAWN_PROBABILITY = 0.01  # 1% chance per frame when no bomb is active
BOMB_DURATION = 5.0  # seconds before disappearing
BOMB_RADIUS_MULTIPLIER = 2.0  # appears 2x bullet radius
BOMB_SPLASH_COUNT = 6  # number of random splashes on correct hit
