from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple


Point = Tuple[float, float]


@dataclass
class EnemyType:
    name: str
    speed: float
    max_hp: int


@dataclass
class Enemy:
    enemy_type: EnemyType
    path: List[Point]
    hp: int
    sprite_id: int = 1  # Sprite ID (1-12) for enemy appearance
    distance: float = 0.0  # Distance traveled along path in pixels
    reached_end: bool = False
    dead: bool = False
    counted_kill: bool = False
    destroy_anim_start_time: float = -1.0  # Time when destroy animation started (-1 means not started)
    slow_multiplier: float = 1.0
    slow_timer: float = 0.0
    _segment_distances: List[float] = field(default_factory=list)  # Cached segment distances

    def __post_init__(self) -> None:
        self.hp = self.enemy_type.max_hp
        # Pre-calculate segment distances for consistent speed
        self._segment_distances = []
        for i in range(len(self.path) - 1):
            x1, y1 = self.path[i]
            x2, y2 = self.path[i + 1]
            dx = x2 - x1
            dy = y2 - y1
            dist = (dx * dx + dy * dy) ** 0.5
            self._segment_distances.append(dist)

    @property
    def pos(self) -> Point:
        if not self.path:
            return 0.0, 0.0
        if len(self.path) == 1:
            return self.path[0]
        
        # Find which segment we're on based on distance
        remaining_dist = self.distance
        for i, seg_dist in enumerate(self._segment_distances):
            if remaining_dist <= seg_dist:
                # We're on this segment
                x1, y1 = self.path[i]
                x2, y2 = self.path[i + 1]
                if seg_dist > 0:
                    frac = remaining_dist / seg_dist
                else:
                    frac = 0.0
                return x1 + (x2 - x1) * frac, y1 + (y2 - y1) * frac
            remaining_dist -= seg_dist
        
        # Past the end
        return self.path[-1]

    def update(self, dt: float) -> None:
        if self.dead or self.reached_end:
            return
        if self.slow_timer > 0.0:
            self.slow_timer = max(0.0, self.slow_timer - dt)
            if self.slow_timer == 0.0:
                self.slow_multiplier = 1.0
        # Advance by distance (pixels per second)
        # speed is in pixels per second
        self.distance += self.enemy_type.speed * self.slow_multiplier * dt
        
        # Check if we've reached the end
        total_path_length = sum(self._segment_distances)
        if self.distance >= total_path_length:
            self.reached_end = True
            self.distance = total_path_length

    def apply_damage(self, dmg: float, current_time: float = -1.0) -> bool:
        """Apply damage to enemy.
        
        Args:
            dmg: Damage amount
            current_time: Current game time (used to start destroy animation)
            
        Returns:
            True if enemy died, False otherwise
        """
        if self.dead:
            return False
        self.hp -= int(dmg)
        if self.hp <= 0:
            self.dead = True
            if current_time >= 0:
                self.destroy_anim_start_time = current_time
            return True
        return False

    def apply_slow(self, multiplier: float, duration: float) -> None:
        """Apply a temporary movement slow. Stronger/longer effects win."""
        self.slow_multiplier = min(self.slow_multiplier, max(0.1, float(multiplier)))
        self.slow_timer = max(self.slow_timer, float(duration))



