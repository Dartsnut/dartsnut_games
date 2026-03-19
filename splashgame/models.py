"""
Game model classes for the Splash Game.
"""

import numpy as np
import random
from typing import List
from config import PLAYFIELD_HEIGHT, QUADRANT_SIZE, SPLASH_GRID_SIZE


class SplashModel:
    """Pure game state: ownership map for playfield and running scores.

    - owners[y, x] stores the player index (0..3) owning that pixel
    - scores[i] stores the number of pixels owned by player i
    """

    def __init__(self) -> None:
        self.owners = np.zeros((PLAYFIELD_HEIGHT, PLAYFIELD_HEIGHT), dtype=np.uint8)
        self.scores = [0, 0, 0, 0]

    def reset(self) -> None:
        # Initialize four quadrants with equal areas
        self.owners[:QUADRANT_SIZE, :QUADRANT_SIZE] = 0  # top-left
        self.owners[:QUADRANT_SIZE, QUADRANT_SIZE:PLAYFIELD_HEIGHT] = 1  # top-right
        self.owners[QUADRANT_SIZE:PLAYFIELD_HEIGHT, :QUADRANT_SIZE] = 2  # bottom-left
        self.owners[QUADRANT_SIZE:PLAYFIELD_HEIGHT, QUADRANT_SIZE:PLAYFIELD_HEIGHT] = 3  # bottom-right
        self.scores = [4096, 4096, 4096, 4096]

    def apply_splash(self, x: int, y: int, color_index: int, splash_grids: List[List[int]]) -> None:
        grid_index = random.randint(0, len(splash_grids) - 1)
        grid = splash_grids[grid_index]
        
        # Pre-calculate bounds to avoid repeated calculations
        max_x = min(x + SPLASH_GRID_SIZE, PLAYFIELD_HEIGHT)
        max_y = min(y + SPLASH_GRID_SIZE, PLAYFIELD_HEIGHT)
        start_x = max(0, x)
        start_y = max(0, y)
        
        for j in range(start_y - y, max_y - y):
            for i in range(start_x - x, max_x - x):
                if grid[j * SPLASH_GRID_SIZE + i]:
                    xi = x + i
                    yj = y + j
                    old_owner = int(self.owners[yj, xi])
                    if old_owner != color_index:
                        self.scores[color_index] += 1
                        self.scores[old_owner] -= 1
                        self.owners[yj, xi] = color_index
