from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


Point = Tuple[float, float]


@dataclass
class AoE:
    """Temporary area-of-effect created by a dart hit."""

    center: Point
    radius: float
    damage: float
    # Keep AoE visible slightly longer so it is easy to notice.
    lifetime: float = 0.5

    def update(self, dt: float) -> None:
        self.lifetime -= dt

    @property
    def alive(self) -> bool:
        return self.lifetime > 0.0


