import pygame
import os
from enum import Enum

# Screen configuration
SCREEN_WIDTH = 128
SCREEN_HEIGHT = 160

FPS = 60

# Game timing
COUNTDOWN_SECONDS = 3


# Game states
class GameState(Enum):
    WAITING_FOR_START = "waiting_for_start"
    COUNTDOWN = "countdown"
    PLAYER_TURN = "player_turn"
    TURN_END = "turn_end"
    TURN_END_ANIMATING = "turn_end_animating"
    STAGE_COMPLETE = "stage_complete"
    STAGE_TRANSITION = "stage_transition"
    GAME_COMPLETE = "game_complete"
    SETTINGS = "settings"


# Color palette for rectangles and effects
COLORS = [
    pygame.color.Color("red"),
    pygame.color.Color("green"),
    pygame.color.Color("blue"),
    pygame.color.Color("yellow"),
    pygame.color.Color("purple"),
    pygame.color.Color("orange"),
    pygame.color.Color("brown"),
    pygame.color.Color("pink"),
    pygame.color.Color("cyan"),
]

# Font utilities
FONT_PATH = os.path.join(os.path.dirname(__file__), "Micro5.ttf")
_FONT_CACHE = {}

def get_font(size: int) -> pygame.font.Font:
    """Return Micro5 font at requested size with caching.

    Loads from ./Micro5.ttf relative to this file. Falls back to default font if missing.
    """
    if size in _FONT_CACHE:
        return _FONT_CACHE[size]
    try:
        font_obj = pygame.font.Font(FONT_PATH, size)
    except Exception:
        font_obj = pygame.font.Font(None, size)
    _FONT_CACHE[size] = font_obj
    return font_obj
