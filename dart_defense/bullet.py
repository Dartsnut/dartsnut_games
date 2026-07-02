from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional, Tuple

if TYPE_CHECKING:
    from enemy import Enemy


Point = Tuple[float, float]


@dataclass
class Bullet:
    pos: Point
    velocity: Point
    damage: float
    # Visual lifetime is derived from travel time to the original target point.
    travel_time: float
    tower_type: str = "archer"
    tower_level: int = 1
    heading_deg: float = 0.0
    alive: bool = True
    elapsed: float = 0.0
    impact_pos: Optional[Point] = None
    just_expired: bool = False

    def update(self, dt: float) -> None:
        if not self.alive:
            self.just_expired = False
            return
        self.just_expired = False
        x, y = self.pos
        vx, vy = self.velocity
        self.pos = x + vx * dt, y + vy * dt
        self.elapsed += dt
        if self.elapsed >= self.travel_time:
            # Disappear as soon as we would reach the target point.
            self.alive = False
            self.impact_pos = self.pos
            self.just_expired = True

    def check_collision(self, enemy: "Enemy", radius: float = 3.0) -> bool:
        if not self.alive or enemy.dead:
            return False
        ex, ey = enemy.pos
        bx, by = self.pos
        dx = ex - bx
        dy = ey - by
        if dx * dx + dy * dy <= radius * radius:
            self.alive = False
            enemy.apply_damage(self.damage)
            return True
        return False



