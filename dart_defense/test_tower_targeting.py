from enemy import Enemy, EnemyType
from tower import Tower


def test_tower_fires_at_closest_enemy():
    path = [(0.0, 0.0), (10.0, 0.0)]
    etype = EnemyType(name="test", speed=0.0, max_hp=5)
    enemy_near = Enemy(enemy_type=etype, path=path, hp=etype.max_hp)
    enemy_far = Enemy(enemy_type=etype, path=path, hp=etype.max_hp)
    enemy_near.t = 0.1
    enemy_far.t = 0.9

    tower = Tower(pos=(5.0, 0.0), range=20.0, fire_rate=1.0, damage=1.0, active=True)
    bullets = tower.update(1.0, [enemy_near, enemy_far])

    assert len(bullets) == 1


