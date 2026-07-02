from enemy import Enemy, EnemyType
from tower import Tower


def _enemy_at(distance: float) -> Enemy:
    path = [(0.0, 0.0), (80.0, 0.0)]
    etype = EnemyType(name="test", speed=10.0, max_hp=20)
    enemy = Enemy(enemy_type=etype, path=path, hp=etype.max_hp)
    enemy.distance = distance
    return enemy


def test_cannon_applies_splash_damage():
    tower = Tower(
        pos=(0.0, 0.0),
        range=80.0,
        fire_rate=1.0,
        damage=4.0,
        tower_type="cannon",
        tower_level=1,
        active=True,
    )
    primary = _enemy_at(10.0)
    secondary = _enemy_at(20.0)  # within cannon splash radius from primary impact

    tower.update(1.0, [primary, secondary])

    assert primary.hp < primary.enemy_type.max_hp
    assert secondary.hp < secondary.enemy_type.max_hp


def test_frost_applies_temporary_slow():
    tower = Tower(
        pos=(0.0, 0.0),
        range=80.0,
        fire_rate=1.0,
        damage=2.0,
        tower_type="frost",
        tower_level=1,
        active=True,
    )
    target = _enemy_at(10.0)

    tower.update(1.0, [target])

    assert target.slow_timer > 0.0
    assert target.slow_multiplier < 1.0
