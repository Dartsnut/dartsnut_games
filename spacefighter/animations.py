import os
import pygame
from constants import *
from animation_config import *

DIRNAME = os.path.dirname(os.path.abspath(__file__))


def load_opening_animation():
    """Load the opening animation frames."""
    opening_frames = []
    loop_frames = []
    entering_frames = []

    # Create assets directory if it doesn't exist
    os.makedirs("assets/opening", exist_ok=True)
    os.makedirs("assets/open_loop", exist_ok=True)
    os.makedirs("assets/entering", exist_ok=True)

    # Load opening sequence frames
    for i in range(1, 20):  # op1.png to op19.png
        try:
            frame_path = os.path.join(DIRNAME, f"assets/opening/op{i}.png")
            if os.path.exists(frame_path):
                frame = pygame.image.load(frame_path).convert_alpha()
                opening_frames.append(frame)
            else:
                print(f"Warning: Missing opening frame {frame_path}")
        except pygame.error as e:
            print(f"Error loading opening frame {i}: {e}")

    # Load loop frames
    for i in range(1, 4):  # start1.png to start3.png
        try:
            frame_path = os.path.join(DIRNAME, f"assets/open_loop/start{i}.png")
            if os.path.exists(frame_path):
                frame = pygame.image.load(frame_path).convert_alpha()
                loop_frames.append(frame)
            else:
                print(f"Warning: Missing loop frame {frame_path}")
        except pygame.error as e:
            print(f"Error loading loop frame {i}: {e}")

    # Load entering frames
    for i in range(3, 14):  # start3.png to start13.png
        try:
            frame_path = os.path.join(DIRNAME, f"assets/entering/start{i}.png")
            if os.path.exists(frame_path):
                frame = pygame.image.load(frame_path).convert_alpha()
                entering_frames.append(frame)
            else:
                print(f"Warning: Missing entering frame {frame_path}")
        except pygame.error as e:
            print(f"Error loading entering frame {i}: {e}")

    return opening_frames, loop_frames, entering_frames


def load_level_animation(level):
    """Load the level-specific animation frames."""
    levelshow_frames = []
    level_frames = []

    # Create level assets directories if they don't exist
    os.makedirs("assets/level", exist_ok=True)

    # Load levelshow frames (common for all levels)
    for i in range(1, 4):  # levelshow1.png to levelshow3.png
        try:
            frame_path = os.path.join(DIRNAME, f"assets/level/levelshow{i}.png")
            if os.path.exists(frame_path):
                frame = pygame.image.load(frame_path).convert_alpha()
                levelshow_frames.append(frame)
            else:
                print(f"Warning: Missing levelshow frame {frame_path}")
        except pygame.error as e:
            print(f"Error loading levelshow frame {i}: {e}")

    # Load level-specific frames (level{level}a.png to level{level}b.png)
    for suffix in ["a", "b"]:
        try:
            frame_path = os.path.join(
                DIRNAME, f"assets/level/level{level}{suffix}.png"
            )  # +1 because levels are 0-indexed in code
            if os.path.exists(frame_path):
                frame = pygame.image.load(frame_path).convert_alpha()
                level_frames.append(frame)
            else:
                print(f"Warning: Missing level frame {frame_path}")
        except pygame.error as e:
            print(f"Error loading level frame {level}{suffix}: {e}")

    return levelshow_frames, level_frames
