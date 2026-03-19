import pygame
import os

DIRNAME = os.path.dirname(os.path.abspath(__file__))

# Game dimensions
WIDTH, HEIGHT = 128, 160
STAGE_HEIGHT = 128

# Game elements
BOSS_START_Y = 64
MARK_SIZE = 32
BULLET_SPEED = 2
BULLET_SIZE = 4

# Level configurations
LEVELS = [
    {
        "boss_descent_speed": 1,  # pixels per second
        "boss_hp": 5,
        "boss_descent_interval": 1000,  # milliseconds
        "image": os.path.join(DIRNAME, "assets/bosses/boss1.png"),
    },
    {
        "boss_descent_speed": 2,
        "boss_hp": 10,
        "boss_descent_interval": 1000,
        "image": os.path.join(DIRNAME, "assets/bosses/boss2.png"),
    },
    {
        "boss_descent_speed": 1,
        "boss_hp": 15,
        "boss_descent_interval": 500,  # Faster interval = faster descent
        "image": os.path.join(DIRNAME, "assets/bosses/boss3.png"),
    },
    {
        "boss_descent_speed": 3,
        "boss_hp": 20,
        "boss_descent_interval": 1000,
        "image": os.path.join(DIRNAME, "assets/bosses/boss4.png"),
    },
    {
        "boss_descent_speed": 2,
        "boss_hp": 30,
        "boss_descent_interval": 500,
        "image": os.path.join(DIRNAME, "assets/bosses/boss5.png"),
    },
    {
        "boss_descent_speed": 3,
        "boss_hp": 35,
        "boss_descent_interval": 800,
        "image": os.path.join(DIRNAME, "assets/bosses/boss6.png"),
    },
    {
        "boss_descent_speed": 2,
        "boss_hp": 40,
        "boss_descent_interval": 400,
        "image": os.path.join(DIRNAME, "assets/bosses/boss7.png"),
    },
    {
        "boss_descent_speed": 4,
        "boss_hp": 45,
        "boss_descent_interval": 900,
        "image": os.path.join(DIRNAME, "assets/bosses/boss8.png"),
    },
    {
        "boss_descent_speed": 3,
        "boss_hp": 50,
        "boss_descent_interval": 350,
        "image": os.path.join(DIRNAME, "assets/bosses/boss9.png"),
    },
    {
        "boss_descent_speed": 4,
        "boss_hp": 60,
        "boss_descent_interval": 700,
        "image": os.path.join(DIRNAME, "assets/bosses/boss10.png"),
    },
    {
        "boss_descent_speed": 3,
        "boss_hp": 70,
        "boss_descent_interval": 300,
        "image": os.path.join(DIRNAME, "assets/bosses/boss11.png"),
    },
    {
        "boss_descent_speed": 5,
        "boss_hp": 100,
        "boss_descent_interval": 250,
        "image": os.path.join(DIRNAME, "assets/bosses/boss12.png"),
    },
]

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)

# Bullet colors
BULLET_COLORS = {"blu": BLUE, "gre": GREEN, "red": RED, "yel": YELLOW}

# Bullet states
BULLET_STATE_HIT = "hit"
BULLET_STATE_MISS = "miss"

# Game states
STATE_OPENING = "opening"
STATE_LEVEL_INTRO = "level_intro"
STATE_PLAYING = "playing"
STATE_BOSS_EXITING = "boss_exiting"
STATE_GAME_OVER = "game_over"

# Animation states
ANIM_OPENING = "opening"
ANIM_LOOPING = "looping"
ANIM_ENTERING = "entering"
ANIM_LEVELSHOW = "levelshow"
ANIM_LEVEL_SPECIFIC = "level_specific"
ANIM_FINISHED = "finished"
