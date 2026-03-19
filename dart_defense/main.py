import sys
import json
import os

import numpy as np
import pygame
from pydartsnut import Dartsnut

from game import DartDefenseGame


def load_window_config():
    """Load basic window configuration from a local JSON file if present."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    settings_path = os.path.join(base_dir, "settings.json")
    if os.path.exists(settings_path):
        with open(settings_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("window", {"width": 128, "height": 160})
    # Fallback to a small default window matching other games.
    return {"width": 128, "height": 160}


def main():
    engine = Dartsnut()

    pygame.init()
    pygame.font.init()

    window_cfg = load_window_config()
    width = window_cfg["width"]
    height = window_cfg["height"]

    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("Dart Defense")

    clock = pygame.time.Clock()
    FPS = 60

    # For now we only need window size; more tunables can be added later.
    config = {"window": window_cfg}

    game = DartDefenseGame(screen, config)

    running = True
    while running:
        dt_ms = clock.tick(FPS)
        dt = dt_ms / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        dart_hits = engine.get_dart_hits()
        button_releases = engine.get_button_events()

        game.update(dt, dart_hits, button_releases)
        game.render()

        pygame.display.flip()
        engine.update_frame_buffer(
            np.transpose(pygame.surfarray.array3d(screen), (1, 0, 2))
        )

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()


