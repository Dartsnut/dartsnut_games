from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple

from bullet import Bullet
from enemy import Enemy


Point = Tuple[float, float]


@dataclass
class Tower:
    pos: Point
    range: float
    fire_rate: float
    damage: float
    active: bool = False
    cooldown: float = 0.0

    def update(self, dt: float, enemies: List[Enemy]) -> List[Bullet]:
        """Update cooldown and, if ready, fire at closest enemy in range."""
        bullets: List[Bullet] = []
        if not self.active:
            return bullets

        self.cooldown -= dt
        if self.cooldown > 0.0:
            return bullets

        target = self._find_closest_enemy_in_range(enemies)
        if target is None:
            return bullets

        # Reset cooldown and spawn a bullet toward the target.
        self.cooldown = 1.0 / max(self.fire_rate, 0.01)
        bx, by = self.pos
        tx, ty = target.pos
        dx = tx - bx
        dy = ty - by
        length_sq = dx * dx + dy * dy
        if length_sq == 0.0:
            return bullets
        length = length_sq ** 0.5
        # Make bullets visually fast but still travel for a short, computed time.
        speed = 400.0
        travel_time = length / speed
        vx = speed * dx / length
        vy = speed * dy / length
        # Apply damage immediately; bullets are purely visual.
        target.apply_damage(self.damage)
        bullets.append(
            Bullet(
                pos=self.pos,
                velocity=(vx, vy),
                damage=self.damage,
                travel_time=travel_time,
            )
        )
        return bullets

    def _find_closest_enemy_in_range(self, enemies: List[Enemy]):
        best_enemy = None
        best_dist_sq = self.range * self.range
        tx, ty = self.pos
        for e in enemies:
            if e.dead or e.reached_end:
                continue
            ex, ey = e.pos
            dx = ex - tx
            dy = ey - ty
            d2 = dx * dx + dy * dy
            if d2 <= best_dist_sq:
                best_dist_sq = d2
                best_enemy = e
        return best_enemy



