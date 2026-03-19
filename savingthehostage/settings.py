# Pygame settings and configuration

import os

# Base paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "Game Art")

# Display
SCREEN_WIDTH = 128
SCREEN_HEIGHT = 160
FPS = 30

# Sprite
SPRITE_TILE = 48

# Gameplay
NUM_BAD_GUYS = 6
BAD_GUY_VARIANTS = 12

# Asset paths
TITLE_IMAGE = os.path.join(ASSETS_DIR, "Hostage Rescue - Game Title.png")
BACKGROUND_IMAGE = os.path.join(ASSETS_DIR, "stage", "1.png")
SCOREBOARD_IMAGE = os.path.join(ASSETS_DIR, "Score", "Scoreboard.png")
HOSTAGE_IMAGE = os.path.join(ASSETS_DIR, "Hostage.png")
HELP_IMAGE = os.path.join(ASSETS_DIR, "Help.png")

SCORE_DIGIT_IMAGES = [os.path.join(ASSETS_DIR, "Score", f"{i}.png") for i in range(10)]
# Boss assets use enemy variant 5
BOSS_DEAD_IMAGE = os.path.join(ASSETS_DIR, "5", "Death.png")
BOSS_ALIVE_IMAGE = os.path.join(ASSETS_DIR, "5", "Idle.png")

# Enemy pool excludes variant 5 (reserved for Boss)
BAD_GUY_IMAGES = [
    (
        os.path.join(ASSETS_DIR, str(i), "Death.png"),
        os.path.join(ASSETS_DIR, str(i), "Idle.png"),
    )
    for i in range(BAD_GUY_VARIANTS)
    if i != 5
]
