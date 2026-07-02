from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple

from bullet import Bullet
from enemy import Enemy


Point = Tuple[float, float]


@dataclass
class Tower:
    pos: Point
    range: float
    fire_rate: float
    damage: float
    tower_type: str = "archer"
    tower_level: int = 1
    active: bool = False
    cooldown: float = 0.0
    attack_anim_timer: float = 0.0
    # Game time when this tower was unlocked (-1 = no spawn intro, e.g. starter tower).
    spawn_anim_start_time: float = -1.0

    def __post_init__(self) -> None:
        """Apply type/level-specific gameplay modifiers once at construction."""
        if self.tower_type == "cannon":
            self.range *= 0.95
            self.fire_rate *= 0.8
            self.damage *= 1.8
        elif self.tower_type == "lightning":
            self.range *= 1.1
            self.fire_rate *= 1.35
            self.damage *= 0.8
        elif self.tower_type == "frost":
            self.range *= 1.1
            self.fire_rate *= 0.9
            self.damage *= 0.7

        if self.tower_level > 1:
            self.range *= 1.1
            self.fire_rate *= 1.15
            self.damage *= 1.25

    def update(self, dt: float, enemies: List[Enemy]) -> List[Bullet]:
        """Update cooldown and, if ready, fire at closest enemy in range."""
        bullets: List[Bullet] = []
        if not self.active:
            return bullets

        self.attack_anim_timer = max(0.0, self.attack_anim_timer - dt)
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
        # Keep bullets visible longer with a type-aware visual speed.
        speed_by_type = {
            "archer": 220.0,
            "frost": 220.0,
            "cannon": 180.0,
            "lightning": 260.0,
        }
        speed = speed_by_type.get(self.tower_type, 220.0)
        travel_time = length / speed
        vx = speed * dx / length
        vy = speed * dy / length
        heading_deg = -math.degrees(math.atan2(vy, vx))
        # Apply damage/effects immediately; bullets are visual feedback only.
        self._apply_attack_effects(target, enemies)
        self.attack_anim_timer = 0.25
        bullets.append(
            Bullet(
                pos=self.pos,
                velocity=(vx, vy),
                damage=self.damage,
                travel_time=travel_time,
                tower_type=self.tower_type,
                tower_level=self.tower_level,
                heading_deg=heading_deg,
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

    def _apply_attack_effects(self, target: Enemy, enemies: List[Enemy]) -> None:
        target.apply_damage(self.damage)

        if self.tower_type == "cannon":
            self._apply_splash_damage(enemies, target.pos, radius=18.0, dmg=self.damage * 0.5)
        elif self.tower_type == "lightning":
            chained = self._find_secondary_target(enemies, target)
            if chained is not None:
                chained.apply_damage(self.damage * 0.7)
        elif self.tower_type == "frost":
            target.apply_slow(multiplier=0.55, duration=1.2)

    def _find_secondary_target(self, enemies: List[Enemy], primary: Enemy) -> Optional[Enemy]:
        best_enemy: Optional[Enemy] = None
        best_dist_sq = self.range * self.range
        tx, ty = self.pos
        for e in enemies:
            if e is primary or e.dead or e.reached_end:
                continue
            ex, ey = e.pos
            dx = ex - tx
            dy = ey - ty
            d2 = dx * dx + dy * dy
            if d2 <= best_dist_sq:
                best_dist_sq = d2
                best_enemy = e
        return best_enemy

    def _apply_splash_damage(self, enemies: List[Enemy], center: Point, radius: float, dmg: float) -> None:
        cx, cy = center
        radius_sq = radius * radius
        for e in enemies:
            if e.dead or e.reached_end:
                continue
            ex, ey = e.pos
            dx = ex - cx
            dy = ey - cy
            if dx * dx + dy * dy <= radius_sq:
                e.apply_damage(dmg)



