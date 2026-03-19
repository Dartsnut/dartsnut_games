from level_loader import load_level


def test_load_level_has_required_keys():
    level = load_level("level1")
    assert "path" in level
    assert "enemy_types" in level
    assert "waves" in level
    assert "tower_spawns" in level
    assert "upgrade_milestones" in level


