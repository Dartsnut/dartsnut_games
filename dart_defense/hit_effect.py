from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


Point = Tuple[float, float]


@dataclass
class HitEffect:
    pos: Point
    tower_type: str
    tower_level: int
    duration: float = 0.3
    elapsed: float = 0.0
    alive: bool = True

    def update(self, dt: float) -> None:
        if not self.alive:
            return
        self.elapsed += dt
        if self.elapsed >= self.duration:
            self.alive = False
