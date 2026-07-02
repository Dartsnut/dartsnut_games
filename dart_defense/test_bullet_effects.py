import pytest

from bullet import Bullet
from enemy import Enemy, EnemyType
from tower import Tower


def _enemy_at(distance: float) -> Enemy:
    path = [(0.0, 0.0), (80.0, 0.0)]
    etype = EnemyType(name="test", speed=0.0, max_hp=20)
    enemy = Enemy(enemy_type=etype, path=path, hp=etype.max_hp)
    enemy.distance = distance
    return enemy


def test_tower_spawns_bullet_with_type_level_metadata():
    tower = Tower(
        pos=(0.0, 0.0),
        range=80.0,
        fire_rate=1.0,
        damage=2.0,
        tower_type="lightning",
        tower_level=2,
        active=True,
    )
    enemy = _enemy_at(10.0)

    bullets = tower.update(1.0, [enemy])

    assert bullets
    assert bullets[0].tower_type == "lightning"
    assert bullets[0].tower_level == 2
    assert isinstance(bullets[0].heading_deg, float)


def test_bullet_expiry_emits_impact_position():
    bullet = Bullet(
        pos=(0.0, 0.0),
        velocity=(10.0, 0.0),
        damage=1.0,
        travel_time=0.1,
        tower_type="archer",
        tower_level=1,
    )
    bullet.update(0.2)

    assert not bullet.alive
    assert bullet.just_expired
    assert bullet.impact_pos is not None


def test_bullet_frame_fallback_to_level_one():
    pytest.importorskip("pygame")
    from game import DartDefenseGame

    game = DartDefenseGame.__new__(DartDefenseGame)
    game.bullet_sprite_cache = {
        ("frost", 1, "fly"): ["l1_fly"],
    }

    frames = game._get_bullet_frames("frost", 2, "fly")
    assert frames == ["l1_fly"]
