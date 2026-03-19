from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from tower import Tower


@dataclass
class UpgradeMilestone:
    kill_points: int
    kind: str
    params: Dict[str, Any]


class UpgradeTrack:
    """Tracks kill points and applies upgrades in a fixed order."""

    def __init__(self, milestones: List[UpgradeMilestone]) -> None:
        self.milestones = sorted(milestones, key=lambda m: m.kill_points)
        self.kill_points: int = 0
        self.next_index: int = 0
        # Global modifiers that affect game systems.
        # Start with a fairly generous AoE so hits feel impactful.
        self.aoe_radius: float = 20.0
        # Base damage is enough to kill a basic enemy in one hit.
        self.aoe_damage: float = 5.0

    def add_kill_points(self, amount: int) -> List[UpgradeMilestone]:
        self.kill_points += amount
        applied: List[UpgradeMilestone] = []
        while self.next_index < len(self.milestones):
            milestone = self.milestones[self.next_index]
            if self.kill_points < milestone.kill_points:
                break
            applied.append(milestone)
            self.next_index += 1
        return applied

    def apply_to_towers(self, towers: List[Tower], milestone: UpgradeMilestone) -> Optional[int]:
        """Apply a single milestone to the provided tower list.

        Returns an index of a tower to activate if a new tower should spawn.
        """
        if milestone.kind == "spawn_tower":
            # Activate the next inactive tower by index order.
            for idx, tower in enumerate(towers):
                if not tower.active:
                    tower.active = True
                    return idx
            return None

        if milestone.kind == "tower_stat":
            dmg_mul = float(milestone.params.get("damage_multiplier", 1.0))
            fr_mul = float(milestone.params.get("fire_rate_multiplier", 1.0))
            for t in towers:
                t.damage *= dmg_mul
                t.fire_rate *= fr_mul
            return None

        if milestone.kind == "aoe":
            self.aoe_radius *= float(milestone.params.get("radius_multiplier", 1.0))
            self.aoe_damage *= float(milestone.params.get("damage_multiplier", 1.0))
            return None

        return None



