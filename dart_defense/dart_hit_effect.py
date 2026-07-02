from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


Point = Tuple[float, float]


@dataclass
class DartHitEffect:
    """One-shot animation at a dart impact; bottom-center of sprite aligns to anchor.

    Splash damage is applied by the game around **mid-animation**; the effect is pruned after
    ``_duration`` so the strip can finish playing out.
    """

    anchor: Point
    element: str
    frame_count: int
    radius: float
    damage: float
    elapsed: float = 0.0
    animation_fps: float = 10.0
    damage_applied: bool = False
    prune: bool = False

    def __post_init__(self) -> None:
        self._duration = self.frame_count / max(self.animation_fps, 0.01) if self.frame_count > 0 else 0.0

    def update(self, dt: float) -> None:
        self.elapsed += dt

    def frame_index(self) -> int:
        if self.frame_count <= 0:
            return 0
        idx = int(self.elapsed * self.animation_fps)
        return min(idx, self.frame_count - 1)
