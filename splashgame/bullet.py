"""
Special bullet mechanics for the Splash Game.
"""

import math
from typing import Tuple
from config import (
    SPECIAL_BULLET_RADIUS,
    SPECIAL_BULLET_DURATION,
    EXPLOSIVE_BULLET_RADIUS,
    EXPLOSIVE_BULLET_DURATION,
    BOMB_DURATION,
    BOMB_RADIUS_MULTIPLIER,
)


class SpecialBullet:
    """Manages special bullet mechanics - small circles that appear randomly and create bonus splashes when hit."""

    def __init__(self) -> None:
        self.active = False
        self.x = 0
        self.y = 0
        self.radius = SPECIAL_BULLET_RADIUS
        self.time_remaining = 0.0
        self.color = (255, 255, 255)  # White circle for visibility
        self.bullet_type = "normal"  # "normal" or "explosive"

    def spawn(self, x: int, y: int, bullet_type: str = "normal") -> None:
        """Spawn a new special bullet at the given position."""
        self.active = True
        self.x = x
        self.y = y
        self.bullet_type = bullet_type

        if bullet_type == "explosive":
            self.radius = EXPLOSIVE_BULLET_RADIUS
            self.time_remaining = EXPLOSIVE_BULLET_DURATION
            self.color = (255, 100, 100)  # Red circle for explosive
        else:
            self.radius = SPECIAL_BULLET_RADIUS
            self.time_remaining = SPECIAL_BULLET_DURATION
            self.color = (255, 255, 255)  # White circle for normal

    def update(self, dt: float) -> None:
        """Update bullet timing. Returns True if bullet expired."""
        if self.active:
            self.time_remaining -= dt
            if self.time_remaining <= 0:
                self.active = False
                return True
        return False

    def is_hit(self, dart_x: int, dart_y: int) -> bool:
        """Check if a dart hit this bullet."""
        if not self.active:
            return False

        distance = math.sqrt((dart_x - self.x) ** 2 + (dart_y - self.y) ** 2)
        return distance <= self.radius

    def get_position(self) -> Tuple[int, int]:
        """Get the current position of the bullet."""
        return (self.x, self.y)


class Bomb:
    """Shrinking bomb that belongs to a player color.

    - Appears at 2x the normal special bullet radius
    - Shrinks over BOMB_DURATION until disappearing
    - Has an owner_color_index (0..3) indicating the 'correct' player
    """

    def __init__(self) -> None:
        self.active = False
        self.x = 0
        self.y = 0
        self.owner_color_index = 0
        self.start_radius = int(SPECIAL_BULLET_RADIUS * BOMB_RADIUS_MULTIPLIER)
        self.radius = self.start_radius
        self.time_remaining = 0.0

    def spawn(self, x: int, y: int, owner_color_index: int) -> None:
        self.active = True
        self.x = x
        self.y = y
        self.owner_color_index = owner_color_index
        self.start_radius = int(SPECIAL_BULLET_RADIUS * BOMB_RADIUS_MULTIPLIER)
        self.radius = self.start_radius
        self.time_remaining = BOMB_DURATION

    def update(self, dt: float) -> None:
        if not self.active:
            return
        self.time_remaining -= dt
        if self.time_remaining <= 0:
            self.active = False
            return
        # Shrink radius proportional to remaining time
        progress = max(0.0, min(1.0, self.time_remaining / BOMB_DURATION))
        self.radius = max(2, int(self.start_radius * progress))

    def is_hit(self, dart_x: int, dart_y: int) -> bool:
        if not self.active:
            return False
        distance = math.sqrt((dart_x - self.x) ** 2 + (dart_y - self.y) ** 2)
        return distance <= self.radius
