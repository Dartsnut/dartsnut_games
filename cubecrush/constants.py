import os

# Game Constants
SCREEN_WIDTH = 128
SCREEN_HEIGHT = 160
CUBE_SIZE = 31
BOARD_HEIGHT = CUBE_SIZE * 4
BOARD_WIDTH = CUBE_SIZE * 4
NUM_COLUMNS = 4
FPS = 60

# Cube Constants
DISAPPEAR_DURATION = 600  # Disappear animation duration (4 frames × 150ms)

# Animation Constants
APPEAR_HIDDEN_DURATION = 1000  # 1 second of hiding
APPEAR_STAGE_DURATION = 150  # 150ms for each visible stage
FLASH_STAGE_DURATION = 100  # 100ms for each flash stage
BOOM_STAGE_DURATION = 150  # 150ms for each boom stage

# Column Constants
CUBE_SPAWN_INTERVAL = 5000  # Normal spawn interval: 5 seconds
FULL_BOARD_TIMEOUT = 30000  # Full board timeout: 30 seconds

# Visual Constants
COLORS = ["red", "pur", "blu", "gre", "yel"]  # Color string identifiers

# Player colors
PLAYER_COLORS = [
    (0, 0, 255),  # Blue (Player 1)
    (255, 255, 0),  # Yellow (Player 2)
    (255, 0, 0),  # Red (Player 3)
    (0, 255, 0),  # Green (Player 4)
]

DIR_PATH = os.path.dirname(__file__)

# Sound paths
START_LOOP_MUSIC = os.path.join(DIR_PATH, "sounds", "bgm-startloop.mp3")
GAME_LOOP_MUSIC = os.path.join(DIR_PATH, "sounds", "bgm-gamingloop.mp3")
CLICK_SOUND = os.path.join(DIR_PATH, "sounds", "clickstart.mp3")
BUBBLE_APPEAR_SOUND = os.path.join(DIR_PATH, "sounds", "Bubbleappear.mp3")
SINGLE_BUBBLE_EXPLODE_SOUND = os.path.join(DIR_PATH, "sounds", "singlebubexp.mp3")
MULTI_BUBBLE_EXPLODE_SOUND = os.path.join(DIR_PATH, "sounds", "multibubexp.mp3")

# Asset paths
OPENING_IMAGES_DIR = os.path.join(DIR_PATH, "assets", "op")
WAITING_IMAGES_DIR = os.path.join(DIR_PATH, "assets", "op_waiting")
ENTERING_IMAGES_DIR = os.path.join(DIR_PATH, "assets", "entering")
BOX_IMAGES_DIR = os.path.join(DIR_PATH, "assets", "box")
