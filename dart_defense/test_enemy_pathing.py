from enemy import Enemy, EnemyType


def test_enemy_moves_along_path():
    path = [(0.0, 0.0), (10.0, 0.0)]
    etype = EnemyType(name="test", speed=10.0, max_hp=5)
    enemy = Enemy(enemy_type=etype, path=path, hp=etype.max_hp)

    start_x, _ = enemy.pos
    enemy.update(0.5)
    mid_x, _ = enemy.pos

    assert mid_x > start_x


